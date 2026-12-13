"""The coach card: aggressiveness, readability and decision value per coach-season, each with an
80% range, its repeat against signal-free copies, and the walk-forward forecast of it.

The gate (I752) failed, so the card is **descriptive** and the forecast is read from the team's
own earlier seasons (`key_kind` "team"); the coach-keyed forecast is kept beside it as a reading."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import polars as pl

from pcf.experts.coaching_choices import situation as S

c = pl.col
Z80 = 1.2816
COPIES = 19
MEASURES = (
    "go_rate",
    "goe",
    "proe",
    "readability",
    "fourth_readability",
    "dv",
    "dv_left",
    "dv_own",
)
# measure -> which signal-free copy tests its repeat
COPY_OF = {"goe": "league", "proe": "league", "go_rate": "league", "dv": "league",
           "readability": "own", "fourth_readability": "own"}  # fmt: skip
MIN_PR, MIN_F4 = 200, 30


def stint(d: pl.DataFrame) -> pl.DataFrame:
    """`d` with `unit`: the team and the head coach (a mid-season change splits the season)."""
    return d.with_columns(unit=c("team") + "|" + c("hc"))


def _dv_table(f4: pl.DataFrame, unit: str, dv: str) -> pl.DataFrame:
    """Per unit-season: `dv` summed per game, and its standard error from the games' spread."""
    g = (
        f4.filter(c(unit).is_not_null())
        .group_by(unit, "season", "game_id")
        .agg(v=c(dv).sum())
        .group_by(unit, "season")
        .agg(value=c("v").mean(), se=c("v").std() / pl.len().sqrt())
    )
    return g.rename({unit: "unit"})


def table(pr, f4, unit: str, y_pr=None, y_f4=None, mins=(MIN_PR, MIN_F4)) -> pl.DataFrame:
    """One row per (unit, season): each measure and `<measure>_se`, with call counts."""
    a = S.profile(pr, unit, y_pr).select(
        "unit", "season", n_pr="n", proe="oe", proe_se="oe_se", readability="surprise",
        readability_se="surprise_se",
    )  # fmt: skip
    b = S.profile(f4, unit, y_f4).select(
        "unit", "season", n_f4="n", goe="oe", goe_se="oe_se", fourth_readability="surprise",
        fourth_readability_se="surprise_se",
    )  # fmt: skip
    out = a.join(b, on=["unit", "season"]).filter((c("n_pr") >= mins[0]) & (c("n_f4") >= mins[1]))
    yv = f4["y"] if y_f4 is None else pl.Series(y_f4)
    go = (
        f4.with_columns(_y=yv)
        .filter(c(unit).is_not_null())
        .group_by(unit, "season")
        .agg(go_rate=c("_y").mean(), go_rate_se=(c("_y").var() / pl.len()).sqrt(),
             games=c("game_id").n_unique())
        .rename({unit: "unit"})
    )  # fmt: skip
    out = out.join(go, on=["unit", "season"])
    for m in ("dv", "dv_left", "dv_own"):
        col = {"dv": "dv", "dv_left": "left", "dv_own": "dv_own"}[m]
        out = out.join(
            _dv_table(f4, unit, col).rename({"value": m, "se": f"{m}_se"}), on=["unit", "season"]
        )
    return out.sort("unit", "season")


def copy_dv(f4: pl.DataFrame, y: np.ndarray, rng) -> np.ndarray:
    """A copy's decision value: its drawn go calls priced as the go option, its kicks as a kick
    picked at the league's share."""
    d = f4.select("v_fg", "v_punt", "usual", "dv_go", "share_fg")
    fg = rng.random(d.height) < d["share_fg"].fill_null(0).to_numpy()
    kick = np.where(fg, d["v_fg"].to_numpy(), d["v_punt"].to_numpy()) - d["usual"].to_numpy()
    return np.where(y > 0.5, d["dv_go"].to_numpy(), np.nan_to_num(kick))


def shrink(t: pl.DataFrame, upto: int | None = None) -> pl.DataFrame:
    """Each measure pulled toward the league by its noise: `<m>_q10/_q50/_q90` (80% range). The
    spread between coaches is read from seasons up to the row's own."""
    seasons = sorted(t["season"].unique().to_list())
    out = []
    for s in seasons:
        past = t.filter(c("season") <= s)
        d = t.filter(c("season") == s)
        cols = []
        for m in MEASURES:
            x = past[m].drop_nulls().to_numpy()
            se2 = np.nan_to_num(past[f"{m}_se"].to_numpy()) ** 2
            mu = float(np.nanmean(x))
            tau = max(float(np.nanvar(x) - se2.mean()), float(np.nanvar(x)) * 0.02)
            w = tau / (tau + np.nan_to_num(d[f"{m}_se"].to_numpy()) ** 2)
            mean = mu + w * (d[m].to_numpy() - mu)
            sd = np.sqrt(w * np.nan_to_num(d[f"{m}_se"].to_numpy()) ** 2)
            cols += [
                pl.Series(f"{m}_q10", mean - Z80 * sd),
                pl.Series(f"{m}_q50", mean),
                pl.Series(f"{m}_q90", mean + Z80 * sd),
            ]
        out.append(d.with_columns(cols))
    return pl.concat(out)


def _r(a, b) -> float:
    ok = ~(np.isnan(a) | np.isnan(b))
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def pairs(t: pl.DataFrame, m: str) -> tuple[np.ndarray, np.ndarray]:
    """(this season, next season) for units present in both."""
    j = t.join(t.with_columns(season=c("season") - 1), on=["unit", "season"], suffix="_n")
    return j[m].to_numpy().astype(float), j[f"{m}_n"].to_numpy().astype(float)


def repeats(pr, f4, unit: str, seed: int = 750, draws: int = 2000) -> dict[str, dict]:
    """Each measure's season-to-season r with its 90% interval (pairs resampled), the odd-even
    weeks r, and the best of 19 signal-free copies."""
    rng = np.random.default_rng(seed)
    t = table(pr, f4, unit)
    out = {}
    for m in MEASURES:
        a, b = pairs(t, m)
        i = rng.integers(0, len(a), (draws, len(a)))
        lo, hi = np.percentile([_r(a[k], b[k]) for k in i], [5, 95])
        out[m] = {"r": _r(a, b), "lo": float(lo), "hi": float(hi), "pairs": len(a)}
    half = (MIN_PR // 2, MIN_F4 // 2)
    odd, even = (
        table(pr.filter(c("week") % 2 == k), f4.filter(c("week") % 2 == k), unit, mins=half)
        for k in (1, 0)
    )
    j = odd.join(even, on=["unit", "season"], suffix="_e")
    for m in MEASURES:
        r = _r(j[m].to_numpy().astype(float), j[f"{m}_e"].to_numpy().astype(float))
        out[m]["split_half"] = r
    copies: dict[str, list] = {m: [] for m in COPY_OF}
    for _ in range(COPIES):
        for kind in ("league", "own"):
            y_pr = S.draw(pr, unit if kind == "own" else None, rng)
            y_f4 = S.draw(f4, unit if kind == "own" else None, rng)
            d4 = f4.with_columns(dv=pl.Series(copy_dv(f4, y_f4, rng)))
            tc = table(pr, d4, unit, y_pr, y_f4)
            for m, k in COPY_OF.items():
                if k == kind:
                    copies[m].append(_r(*pairs(tc, m)))
    for m in COPY_OF:
        out[m]["copies_max"] = max(copies[m])
        out[m]["beats"] = out[m]["lo"] > 0 and out[m]["r"] > out[m]["copies_max"]
    return out


def history(
    cards: pl.DataFrame, keys: pl.DataFrame, key_kind: str, window: int = 3
) -> pl.DataFrame:
    """The walk-forward forecast of each measure for season s from the key's earlier seasons.

    `cards`: (unit, season, measures) keyed as `key_kind` (a team or a coach); `keys`: (season,
    team, hc, unit), the rows to forecast. The pull toward the league (a slope) and the 80% range
    (past forecast errors) are both learned on seasons before s."""
    past = keys.join(cards.select("unit", "season", *MEASURES), on="unit", suffix="_past")
    past = past.filter(
        (c("season_past") < c("season")) & (c("season_past") >= c("season") - 3)
    ).with_columns(w=0.5 ** (c("season") - 1 - c("season_past")))
    raw = past.group_by("season", "team", "hc", "unit").agg(
        [((c(m) * c("w")).sum() / c("w").sum()).alias(m) for m in MEASURES]
    )
    base = keys.join(raw, on=["season", "team", "hc", "unit"], how="left")
    actual = cards.select("unit", "season", *MEASURES)
    rows = []
    errs: dict[str, list] = {m: [] for m in MEASURES}
    fitted: dict[str, list] = {m: [] for m in MEASURES}  # (raw - mu, actual - mu) of past seasons
    for s in sorted(keys["season"].unique().to_list()):
        d = base.filter(c("season") == s)
        league = cards.filter((c("season") < s) & (c("season") >= s - window))
        if league.height == 0:
            continue
        got = d.select("unit", "season").with_row_index("_i").join(
            actual, on=["unit", "season"], how="left"
        ).sort("_i")  # fmt: skip
        for m in MEASURES:
            mu = float(league[m].drop_nulls().mean())
            x = d[m].to_numpy().astype(float) - mu
            if fitted[m]:
                fx, fy = (
                    np.concatenate([f[0] for f in fitted[m]]),
                    np.concatenate([f[1] for f in fitted[m]]),
                )
                slope = float(np.clip(fx @ fy / max(fx @ fx, 1e-12), 0, 1))
            else:
                slope = 0.5
            mean = mu + slope * np.nan_to_num(x)
            if errs[m]:
                e = np.concatenate(errs[m])
                lo, mid, hi = np.quantile(e, [0.1, 0.5, 0.9])
            else:
                lo = mid = hi = np.nan
            truth = got[m].to_numpy().astype(float)
            rows.append(
                d.select("season", "team", "hc", "unit").with_columns(
                    measure=pl.lit(m),
                    mean=pl.Series(mean),
                    q10=pl.Series(mean + lo).fill_nan(None),
                    q50=pl.Series(mean + mid).fill_nan(None),
                    q90=pl.Series(mean + hi).fill_nan(None),
                    actual=pl.Series(truth).fill_nan(None),
                    league=pl.lit(mu),
                    seen=pl.Series(~np.isnan(x)),
                )
            )
            ok = ~np.isnan(truth)
            if ok.any():
                errs[m].append(truth[ok] - mean[ok])
                seen = ok & ~np.isnan(x)
                fitted[m].append((x[seen], truth[seen] - mu))
    out = pl.concat(rows)
    return out.with_columns(
        key_kind=pl.lit(key_kind),
        as_of=c("season").map_elements(
            lambda s: datetime(s, 9, 1, tzinfo=UTC), return_dtype=pl.Datetime("us", "UTC")
        ),
        train_end=c("season").map_elements(
            lambda s: datetime(s, 3, 1, tzinfo=UTC), return_dtype=pl.Datetime("us", "UTC")
        ),
        cadence=pl.lit("retrospective"),
    )
