"""player-opportunity's build data: every rostered row with its state, participation's forecast,
the team's volume, and each rung's walk-forward forecast (decision 0066).

`rows()` builds the one frame every rung reads; `team_walk()` forecasts the team's volume;
`rung_preds()` runs a rung's walk. The build's runner (`run.py`) scores and saves them.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.config import get_config

c = pl.col
KEYS = ["gsis_id", "game_id"]
TEST = list(range(2019, 2025))
WALK = list(range(2017, 2025))  # the seasons the walk forecasts (alpha is picked on earlier ones)
EARLIER = [2014, 2015]  # W14: snap counts start in 2013
PART_RUNS = {"trees_week": "2abc96bcab5047f5b7d505416f538b0f", "active": "1a5406548afa4be181c2e88b9fa3b987"}
TEAM_BASE = {
    "team_targets": ["team_targets_r", "team_carries_r", "o_a_targets_r", "o_a_carries_r"],
    "team_carries": ["team_targets_r", "team_carries_r", "o_a_targets_r", "o_a_carries_r"],
}
LINE = ["spread", "total_line"]


def participation() -> pl.DataFrame:
    """Participation's saved walk-forward histories (rule e): trees_week (snap share given a snap,
    the chance of a snap) and active, 2016-2024 (the vault's rows dropped)."""
    o = get_config().zone("outputs") / "participation"
    tw = pl.read_parquet(o / "trees_week" / PART_RUNS["trees_week"] / "history.parquet")
    ac = pl.read_parquet(o / "active" / PART_RUNS["active"] / "history.parquet")
    keep = c("game_id").str.slice(0, 4).cast(pl.Int32) <= F.LAST
    tw = tw.filter(keep).sort("as_of").unique(KEYS, keep="last")
    ac = ac.filter(keep).sort("as_of").unique(KEYS, keep="last")
    return tw.select(
        *KEYS, part_as_of="as_of", part_train_end="train_end", snap_hat="if_nonzero_mean",
        p_snap="p_nonzero", share_hat="mean",
    ).join(ac.select(*KEYS, p_active="mean"), on=KEYS, how="left")  # fmt: skip


def team_walk(t: pl.DataFrame, y: str, feats: Sequence[str], test: Sequence[int],
              train_from: int = F.FIRST) -> pl.DataFrame:  # fmt: skip
    """The team's volume next game: walk-forward least squares by season on team-games."""
    out = []
    t = t.drop_nulls([*feats, y])
    for s in test:
        tr = t.filter(c("season").is_between(train_from, s - 1))
        te = t.filter(c("season") == s)
        b = M.ols(tr.select(feats).to_numpy().astype(float), tr[y].to_numpy().astype(float))
        out.append(te.select("game_id", "team", pl.Series(f"{y}_hat", M.predict(b, te.select(feats).to_numpy().astype(float)))))
    return pl.concat(out)


def rows(refresh: bool = False) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Every rostered row 2013-2024 with its state, the stand-ins, participation, the team's
    own last 8 and the opponent's; and the team-games."""
    path = F.cache_dir() / "rows.parquet"
    pg, tg = F.player_games()
    t = F.team_games(tg)
    if path.exists() and not refresh:
        return pl.read_parquet(path), t
    d = assemble(pg, t, participation())
    d.write_parquet(path)
    return d, t


def assemble(pg: pl.DataFrame, t: pl.DataFrame, part: pl.DataFrame) -> pl.DataFrame:
    """The rows of `rows` for any set of games, with participation's forecasts in `part` (the
    saved histories here; a live run adds its own)."""
    st = F.states(pg)
    d = pg.join(st, on=KEYS, how="left")
    # the stand-ins (the earlier seasons, before participation's history): his share of his last 8
    # rostered games that he played, and his last-8 snap share
    d = d.sort("gsis_id", "gw").with_columns(
        p_si=c("played").cast(pl.Float64).shift(1).rolling_mean(8, min_samples=1).over("gsis_id"),
    ).with_columns(p_si=c("p_si").fill_null(0.5))
    d = d.join(part, on=KEYS, how="left")
    d = d.join(
        t.select("game_id", "team", "opponent", "team_targets_r", "team_carries_r",
                 "o_a_targets_r", "o_a_carries_r", "spread", "total_line", "rest", "home", "kickoff"),
        on=["game_id", "team"], how="left",
    )  # fmt: skip
    d = d.with_columns(
        opps=c("targets") + c("carries"),
        nohist=c("hist").is_null().cast(pl.Float64),
        targets_r8=c("targets_r8").fill_null(0.0),
        carries_r8=c("carries_r8").fill_null(0.0),
        snap_r8=c("snap_r8").fill_null(0.0),
        team_season=c("team") + c("season").cast(pl.String),
        t_sh=pl.when(c("team_targets") > 0).then(c("targets") / c("team_targets")).otherwise(0.0),
        c_sh=pl.when(c("team_carries") > 0).then(c("carries") / c("team_carries")).otherwise(0.0),
    )
    for x in ("team_targets_r", "team_carries_r", "o_a_targets_r", "o_a_carries_r"):
        d = d.with_columns(c(x).fill_null(c(x).mean().over("season")))
    return d


def with_team_hat(d: pl.DataFrame, t: pl.DataFrame, test: Sequence[int], extra: Sequence[str] = (),
                  line: bool = True, suffix: str = "_hat") -> pl.DataFrame:  # fmt: skip
    """Rung 2's team volume (targets and carries) joined to the rows, from `team_walk`."""
    for y in ("team_targets", "team_carries"):
        f = [*TEAM_BASE[y], *(LINE if line else []), *extra]
        w = team_walk(t, y, f, test).rename({f"{y}_hat": f"{y}{suffix}"})
        d = d.join(w, on=["game_id", "team"], how="left").with_columns(
            c(f"{y}{suffix}").fill_null(c(f"{y}_r"))
        )
    return d


def prep_pull(alpha: float, standin: bool = False, shuffle_seed: int | None = None):
    """A walk's `prepare`: the pulled opportunities per snap for one recency weight, with the pull
    fit on the training seasons only; `shuffle_seed` moves it among same-position players of the
    same week (the copies)."""
    a = f"{alpha:g}"

    def prepare(part: pl.DataFrame, s: int) -> pl.DataFrame:
        train = [x for x in part["season"].unique().to_list() if x < s]
        out = part
        for share, name in (("t_sh", "tps"), ("c_sh", "cps")):
            params = M.pull_params(part, share, train)
            out = M.pulled(out, f"{share}_w{a}", f"snap_share_w{a}", params, name)
        if shuffle_seed is not None:
            out = M.shuffle_within(out, ["tps", "cps"], ["gw", "pos"], shuffle_seed)
        snap = c("snap_r8") if standin else c("snap_hat").fill_null(c("snap_r8"))
        return out.with_columns(snap_in=snap)

    return prepare


def per_snap(d: pl.DataFrame, picks: dict, seasons: Sequence[int], train_from: int = 2016) -> pl.DataFrame:
    """Rung 1's pulled opportunities per snap (`tps`, `cps`) for every row of `seasons`, the pull
    fit on the earlier seasons from `train_from`, each target with its season's recency weight
    (`picks[str(season)]["targets" | "carries"]`)."""
    out = []
    for s in seasons:
        part = d.filter(c("season").is_between(train_from, s))
        a = prep_pull(picks[str(s)]["targets"])(part, s).filter(c("season") == s)
        b = prep_pull(picks[str(s)]["carries"])(part, s).filter(c("season") == s)
        out.append(a.select(*KEYS, "tps").join(b.select(*KEYS, "cps"), on=KEYS))
    return pl.concat(out)


def rung_raw(rung: int, team: str = "_r") -> dict[str, pl.Expr]:
    """The raw product each rung calibrates: targets and carries."""
    if rung == 0:
        return {"targets": c("targets_r8"), "carries": c("carries_r8")}
    tt = "team_targets_r" if team == "_r" else f"team_targets{team}"
    tc = "team_carries_r" if team == "_r" else f"team_carries{team}"
    return {"targets": c("snap_in") * c("tps") * c(tt), "carries": c("snap_in") * c("cps") * c(tc)}


def rung_preds(d: pl.DataFrame, rung: int, alpha: float, test: Sequence[int], train_from: int,
               standin: bool = False, team: str = "_r", shuffle_seed: int | None = None,
               extra: Sequence[str] = ()) -> pl.DataFrame:  # fmt: skip
    """One rung's walk-forward forecasts (given he plays) of targets and carries, every row of
    the test seasons."""
    prep = prep_pull(alpha, standin, shuffle_seed)
    raw = rung_raw(rung, team)
    out = None
    for y in ("targets", "carries"):

        def prepare(part, s, y=y):
            p = prep(part, s) if rung > 0 else part.with_columns(snap_in=c("snap_r8"))
            return p.with_columns(raw.get(y).alias("raw"))

        w = M.walk(d, y, ["raw", "nohist", *extra], test, train_from, prepare=prepare)
        w = w.select(*KEYS, pl.col("pred").alias(f"{y}_pred"))
        out = w if out is None else out.join(w, on=KEYS)
    return out.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))


def pick_alpha(d: pl.DataFrame, rung: int, alphas: Sequence[float] = F.ALPHAS,
               team: str = "_r", walk: Sequence[int] = WALK,
               test: Sequence[int] = TEST) -> tuple[pl.DataFrame, dict[int, dict[str, float]]]:  # fmt: skip
    """Runs the rung for every alpha over `walk` (from 2016), and for each `test` season picks, per
    target, the alpha with the lowest squared error on the walk's earlier seasons (played rows).
    Returns the chosen forecasts for `test` and the choices."""
    runs = {a: rung_preds(d, rung, a, walk, 2016, team=team) for a in alphas}
    y = d.select(*KEYS, "season", "played", "targets", "carries")
    chosen, picks = [], {}
    for s in test:
        picks[s] = {}
        cols = []
        for tgt in ("targets", "carries"):
            best, best_se = None, np.inf
            for a, p in runs.items():
                j = p.join(y, on=KEYS).filter(c("played") & (c("season") < s))
                se = float(((j[f"{tgt}_pred"] - j[tgt]) ** 2).sum())
                if se < best_se:
                    best, best_se = a, se
            picks[s][tgt] = best
            cols.append(runs[best].select(*KEYS, f"{tgt}_pred"))
        part = cols[0].join(cols[1], on=KEYS)
        part = part.join(y.filter(c("season") == s).select(KEYS), on=KEYS, how="semi")
        chosen.append(part)
    out = pl.concat(chosen).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
    return out, picks


__all__ = [
    "EARLIER", "KEYS", "TEST", "WALK", "participation", "pick_alpha", "prep_pull", "rows",
    "rung_preds", "rung_raw", "team_walk", "with_team_hat",
]  # fmt: skip
