# ruff: noqa: E501
"""Player values (decision 0072): plus-minus (the unit term), credited job values, and the
offensive line's values. Every value for season s uses plays up to season s only.

All job values are `shrunk over expected a chance`: (credited events - the group's rate x his
chances) / (chances + k), in the outcome's units; `to_points` rescales a job into expected points
(points per event, fit on earlier seasons: an OLS of EPA on the event).
"""

from __future__ import annotations

import math

import numpy as np
import polars as pl
import scipy.sparse as sp
from scipy.sparse.linalg import lsqr

from pcf.experts.voe import data as D

c = pl.col
ALPHA = 10000.0  # the first look's plus-minus ridge, chosen on earlier seasons there
HALF_PRIOR = 0.5
W3 = {0: 1.0, 1: 0.5, 2: 0.25}
K = {"qb": 200.0, "back": 100.0, "receiver": 60.0, "rush": 300.0, "cover": 300.0, "run_d": 300.0}
K_OL = 150.0  # weighted plays: a lineman's credit is allocated shares of plays
# chances a season needs for its rate to count (repeat tests, and next season's ranges)
FLOOR = {"qb": 200, "back": 100, "receiver": 50, "rush": 300, "cover": 300, "run_d": 300,
         "tgt_share": 150, "tgt_depth": 150, "tgt_zone": 150}  # fmt: skip


# ---------------------------------------------------------------- on the field
def on_with_plays(p: pl.DataFrame, on: pl.DataFrame, col: str = "sresid") -> pl.DataFrame:
    """The on-field map joined to each play's outcome; `y` is signed for the side."""
    keep = p.select("game_id", "play_id", "season", "week", "posteam", "defteam", "resid",
                    "sresid", "play_type", "pass")  # fmt: skip
    x = on.join(keep, on=["game_id", "play_id"]).filter(c("group").is_not_null())
    return x.with_columns(
        team=pl.when(c("side") == "offense").then(c("posteam")).otherwise(c("defteam"))
    )


def player_info(on: pl.DataFrame) -> pl.DataFrame:
    return on.group_by("gsis_id", "season").agg(
        group=c("group").mode().sort().first(), side=c("side").mode().sort().first(), n=pl.len())  # fmt: skip


# ---------------------------------------------------------------- plus-minus (the unit term)
def pm_fit(rows: pl.DataFrame, prior: dict, col: str = "sresid") -> dict:
    """Weighted ridge plus-minus toward a prior. rows: game_id, play_id, gsis_id, side, `col`, w."""
    keys = (
        rows.select("game_id", "play_id", col, "w")
        .unique(["game_id", "play_id"])
        .with_row_index("r")
    )
    r = rows.join(keys.select("game_id", "play_id", "r"), on=["game_id", "play_id"])
    ids = r["gsis_id"].unique().sort().to_list()
    col_of = {g: i for i, g in enumerate(ids)}
    sw = np.sqrt(keys["w"].to_numpy())
    ri = r["r"].to_numpy()
    sign = np.where(r["side"].to_numpy() == "offense", 1.0, -1.0) * sw[ri]
    cols = np.array([col_of[g] for g in r["gsis_id"].to_list()])
    X = sp.csr_matrix((sign, (ri, cols)), shape=(keys.height, len(ids)))
    y = keys[col].to_numpy()
    y = (y - np.average(y, weights=keys["w"].to_numpy())) * sw
    b0 = np.array([prior.get(g, 0.0) for g in ids])
    b = lsqr(X, y - X @ b0, damp=math.sqrt(ALPHA), atol=1e-8, btol=1e-8, iter_lim=3000)[0] + b0
    return dict(zip(ids, b, strict=True))


def plus_minus(on: pl.DataFrame, col: str = "sresid", pooled: bool = False) -> pl.DataFrame:
    """Season by season: gsis_id, season, pm, n. Each season's fit starts from half of last
    season's values (the prior); `pooled` adds the two seasons before at weights 0.5 and 0.25."""
    base = on.select("game_id", "play_id", "gsis_id", "side", col, "season")
    out, prev = [], None
    for s in sorted(on["season"].unique().to_list()):
        back = W3 if pooled else {0: 1.0}
        rows = base.filter(c("season").is_in([s - k for k in back])).with_columns(
            w=(s - c("season")).replace_strict(back, return_dtype=pl.Float64)
        )
        prior = {k: HALF_PRIOR * v for k, v in prev.items()} if prev else {}
        v = pm_fit(rows, prior, col)
        prev = v
        n = on.filter(c("season") == s).group_by("gsis_id").len().rename({"len": "n"})
        out.append(pl.DataFrame({"gsis_id": list(v), "pm": list(v.values())})
                   .with_columns(season=pl.lit(s)).join(n, on="gsis_id"))  # fmt: skip
    return pl.concat(out)


# ---------------------------------------------------------------- credited jobs
def epa_xn(p: pl.DataFrame, idcol: str, val: str) -> pl.DataFrame:
    return (
        p.drop_nulls(idcol)
        .group_by(gsis_id=c(idcol), season=c("season"))
        .agg(x=c(val).sum(), n=pl.len())
    )


def credit(p: pl.DataFrame, cols: list[str], w: list[float]) -> pl.DataFrame:
    parts = [
        p.select("season", gsis_id=c(k), cr=pl.lit(float(x))) for k, x in zip(cols, w, strict=True)
    ]
    return (
        pl.concat(parts).drop_nulls("gsis_id").group_by("gsis_id", "season").agg(cr=c("cr").sum())
    )


def rate_xn(
    on: pl.DataFrame, info: pl.DataFrame, cr: pl.DataFrame, play_type: str, by_group: bool
) -> pl.DataFrame:
    """A defender's credited events less the league's (or his position group's) rate x his snaps."""
    snaps = (
        on.filter((c("side") == "defense") & (c("play_type") == play_type))
        .group_by("gsis_id", "season")
        .agg(n=pl.len())
    )
    x = snaps.join(cr, on=["gsis_id", "season"], how="left").with_columns(c("cr").fill_null(0.0))
    x = x.join(info.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left")
    keys = ["season", "group"] if by_group else ["season"]
    lg = x.group_by(keys).agg(lr=c("cr").sum() / c("n").sum())
    return x.join(lg, on=keys).select(
        "gsis_id", "season", x=c("cr") - c("lr") * c("n"), n=c("n").cast(pl.Float64)
    )


def run_d_credit(p: pl.DataFrame, all_plays: bool = False) -> pl.DataFrame:
    """Run defense's credit: tackles for loss on run plays. The play-by-play names a tackle for loss
    on most sacks, and the chances are run snaps only (F1129). `all_plays` counts every one, sacks
    included: only to reproduce the run-defense value as published before the fix."""
    return credit(p if all_plays else p.filter(c("play_type") == "run"), D.RUND_IDS, [1, 1])


def value(
    t: pl.DataFrame, k: float, pooled: bool = False, floor: float | None = None
) -> pl.DataFrame:
    """Shrunk value per chance. `pooled` adds the two seasons before at weights 0.5 and 0.25.
    `floor`: a quantile in (0, 1); a player with no value last season is set to that quantile of
    his group's values (replacement level, I458) when summed, by `with_replacement`."""
    if pooled:
        t = pl.concat(
            [
                t.with_columns(season=c("season") + b, x=c("x") * w, n=c("n") * w)
                for b, w in W3.items()
            ]
        )
        t = t.group_by("gsis_id", "season").agg(c("x").sum(), c("n").sum())
    return t.select("gsis_id", "season", v=c("x") / (c("n") + k), n="n")


def job_tables(p: pl.DataFrame, on: pl.DataFrame, info: pl.DataFrame, *, near: bool, by_group: bool,
               out_col: str = "sresid", run_d_all_plays: bool = False) -> dict[str, pl.DataFrame]:  # fmt: skip
    """Raw (x, n) per player-season for each job. `near`: offense's jobs on the nearest outcome
    (QB: completion over expected; receivers: yards after the catch over expected; backs: yards
    over the league's mean for the down, distance band and field band), else on smoothed EPA.
    `run_d_all_plays`: see `run_d_credit`."""
    pa, ru = p.filter(c("pass") == 1), p.filter(c("pass") == 0)
    if near:
        ru = ru.with_columns(
            db=c("ydstogo").clip(1, 15) // 3, fb=c("yardline_100") // 20
        ).with_columns(
            yoe=c("yards_gained") - c("yards_gained").mean().over("season", "down", "db", "fb")
        )
        t = {"qb": epa_xn(pa, "passer_player_id", "cpoe"), "back": epa_xn(ru, "rusher_player_id", "yoe"),
             "receiver": epa_xn(pa, "receiver_player_id", "yacoe")}  # fmt: skip
    else:
        t = {"qb": epa_xn(pa, "passer_player_id", out_col), "back": epa_xn(ru, "rusher_player_id", out_col),
             "receiver": epa_xn(pa, "receiver_player_id", out_col)}  # fmt: skip
    t["rush"] = rate_xn(on, info, credit(p, D.RUSH_IDS, D.RUSH_W), "pass", by_group)
    t["cover"] = rate_xn(on, info, credit(p, D.COVER_IDS, [1, 1, 1]), "pass", by_group)
    t["run_d"] = rate_xn(on, info, run_d_credit(p, run_d_all_plays), "run", by_group)
    return t


def points_per_unit(p: pl.DataFrame) -> dict[str, pl.DataFrame]:
    """Expected points per unit of each job outcome, by season, from earlier seasons only (an OLS
    of the play's EPA on the outcome, over the six seasons before): a season's row for season s.
    `rush`, `cover` and `run_d` are points *saved* per event (the offense's loss, signed)."""
    pa, ru = p.filter(c("pass") == 1), p.filter(c("pass") == 0)
    ru = ru.with_columns(db=c("ydstogo").clip(1, 15) // 3, fb=c("yardline_100") // 20).with_columns(
        yoe=c("yards_gained") - c("yards_gained").mean().over("season", "down", "db", "fb")
    )

    def any_id(cols: list[str]) -> pl.Expr:
        return pl.any_horizontal([c(k).is_not_null() for k in cols]).cast(pl.Float64)

    ev = {
        "qb": (pa, "cpoe"), "receiver": (pa, "yacoe"), "back": (ru, "yoe"),
        "rush": (pa.with_columns(e=sum(w * c(k).is_not_null().cast(pl.Float64) for k, w in zip(D.RUSH_IDS, D.RUSH_W, strict=True))), "e"),
        "cover": (pa.with_columns(e=any_id(D.COVER_IDS)), "e"),
        "run_d": (ru.with_columns(e=any_id(D.RUND_IDS)), "e"),
    }  # fmt: skip
    out = {}
    for job, (q, col) in ev.items():
        rows = []
        for s in sorted(q["season"].unique().to_list()):
            tr = (
                q.filter(c("season").is_between(s - 6, s - 1))
                if s > 2016
                else q.filter(c("season") == s)
            )
            x, y = tr[col].to_numpy(), tr["epa"].to_numpy()
            xm = x - x.mean()
            rows.append((s, float(np.sum(xm * (y - y.mean())) / max(np.sum(xm * xm), 1e-12))))
        out[job] = pl.DataFrame({"season": [r[0] for r in rows], "pts": [r[1] for r in rows]})
    return out
