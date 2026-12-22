# ruff: noqa: E501
"""player-opportunity's second round: the saved walk-forward histories (rule e; decision 0077).

    python -m pcf.composites.player_opportunity.save2 [--no-log]

`ros` (keys gsis_id, game_id; per rostered player-game, 2018-2024): targets, carries and opportunities per team game over the rest of
the regular season, unconditional, mean and q10-q90, from rung 2 (the Saturday form: participation's rest-of-season snap forecast ×
his pulled share per snap × the team's Saturday volume). Beside, not shipped: `*_rung1` and `*_reconciled` (I149's MinT scaling),
means only. as_of: participation's Saturday run.
`next_season` (keys gsis_id, season = the target season; with `input_season`): the same per team game for the next season, from N1
(his last two seasons and, since N27, his three-season efficiency (I962), linear), mean and q10-q90; `*_n0` (last season's rate) beside. as_of 1 March of the target season.
Run after build2/ros.py, ros2.py and nextseason.py (they fill the caches; `next_season` reads
only its N0 from nextseason's, and makes N1 here).
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime

import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.composites.player_opportunity import ros as R
from pcf.composites.player_opportunity import season as S
from pcf.config import get_config
from pcf.core.contract import check_output

c = pl.col
PROJECT = "player-opportunity"
SIDES = ("targets", "carries", "opps")
VERSION = 2


def _walk_all(d, level, picks, team):
    return pl.concat([R.rung(d, level, picks, [2016], 2014, team=team), R.rung(d, level, picks, list(range(2017, 2025)), 2016, team=team)])


def ros_history(run_id: str) -> pl.DataFrame:
    d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
    picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
    r2 = _walk_all(d, 2, picks, "_sat")
    r1 = _walk_all(d, 1, picks, "_r")
    g4 = c("game_id").str.slice(0, 4).cast(pl.Int32)
    rec = pl.concat([R.reconcile_walk(d, r2.filter(g4 == 2016), [2016], "_sat", "mint", train_from=2014),
                     R.reconcile_walk(d, r2.filter(g4 >= 2017), list(range(2017, 2025)), "_sat", "mint")])  # fmt: skip
    test = list(range(2018, 2025))
    info = d.select(*B.KEYS, "season", "kickoff", "part_as_of", "rest_as_of")
    out = []
    for side in SIDES:
        rg = R.range_walk(d, r2, f"{side}_pred", f"ros_{side}", test)
        rg = rg.join(info, on=B.KEYS)
        out.append(rg.select(*B.KEYS, "season", "kickoff", "rest_as_of", quantity=pl.lit(f"ros_{side}"), mean=c("m"), q10=c("q10"), q50=c("q50"), q90=c("q90")))
        for tag, frame in (("rung1", r1.rename({f"{side}_pred": "x"})), ("reconciled", rec.rename({f"{side}_rec": "x"}) if side != "opps" else rec.rename({"opps_rec": "x"}))):
            x = frame.select(*B.KEYS, "x").join(info, on=B.KEYS).filter(c("season").is_in(test))
            out.append(x.select(*B.KEYS, "season", "kickoff", "rest_as_of", quantity=pl.lit(f"ros_{side}_{tag}"), mean=c("x"), q10=c("x"), q50=c("x"), q90=c("x")))
    h = pl.concat(out, how="diagonal_relaxed")
    h = h.with_columns(as_of=c("rest_as_of").fill_null(c("kickoff") - pl.duration(days=1))).with_columns(
        train_end=pl.datetime(c("season"), 3, 1, time_zone="UTC"), model=pl.lit(f"{PROJECT}/ros"), model_version=pl.lit("rung2_saturday"),
        run_id=pl.lit(run_id), cadence=pl.lit("in_season"),
    )
    h = h.drop("season", "kickoff", "rest_as_of").with_columns(c("as_of").dt.convert_time_zone("UTC").dt.cast_time_unit("us"), c("train_end").dt.cast_time_unit("us"))
    return h


def next_history(run_id: str) -> pl.DataFrame:
    d = pl.read_parquet(F.cache_dir() / "rows_ros.parquet")
    n1 = S.n1(S.with_efficiency(S.frame(d), S.efficiency(S.plays())), d)
    n0 = pl.read_parquet(F.cache_dir() / "next_n0.parquet")
    test = list(range(2019, 2025))
    out = []
    for side in SIDES:
        col = "pred" if side == "opps" else f"{side}_pred"
        truth = "y_opps" if side == "opps" else f"y_{side}"
        rg = S.range_walk(n1.with_columns(pred=c(col)) if side != "opps" else n1, truth, test)
        out.append(rg.select("gsis_id", "season", quantity=pl.lit(f"next_{side}"), mean=c("m"), q10=c("q10"), q50=c("q50"), q90=c("q90")))
        z = n0.filter(c("season").is_in(test)).select("gsis_id", "season", quantity=pl.lit(f"next_{side}_n0"), mean=c(col))
        out.append(z.with_columns(q10=c("mean"), q50=c("mean"), q90=c("mean")))
    h = pl.concat(out, how="diagonal_relaxed")
    h = h.with_columns(
        input_season=c("season") - 1, as_of=pl.datetime(c("season"), 3, 1, time_zone="UTC"), train_end=pl.datetime(c("season"), 1, 31, time_zone="UTC"),
        model=pl.lit(f"{PROJECT}/next_season"), model_version=pl.lit("n1_efficiency"), run_id=pl.lit(run_id), cadence=pl.lit("retrospective"),
    ).with_columns(c("as_of").dt.cast_time_unit("us"), c("train_end").dt.cast_time_unit("us"))
    return h


def build(run_id: str) -> tuple[pl.DataFrame, pl.DataFrame]:
    a, b = ros_history(run_id), next_history(run_id)
    check_output(a, ["gsis_id", "game_id"], "amount")
    check_output(b, ["gsis_id", "season"], "amount")
    return a, b


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-log", action="store_true")
    args = ap.parse_args()
    if args.no_log:
        a, b = build("no-log")
        print(f"ros {a.height:,} rows, next_season {b.height:,} rows (no MLflow)")
        return
    from pcf.core import tracking

    with tracking.attempt(PROJECT, train_end=datetime(2024, 3, 1, tzinfo=UTC), name="player-opportunity round 2",
                          params={"horizons": "rest of season, next season", "ships": "ros rung2_saturday; next_season n1_efficiency", "test": "2019-2024"}) as run:  # fmt: skip
        rid = run.info.run_id
        a, b = build(rid)
        base = get_config().zone("outputs") / PROJECT
        for name, h in (("ros", a), ("next_season", b)):
            f = base / name / rid
            f.mkdir(parents=True, exist_ok=True)
            h.write_parquet(f / "history.parquet")
        tracking.log_metrics({"ros_rows": float(a.height), "next_season_rows": float(b.height)})
        print(f"histories saved under {base} (run {rid}): ros {a.height:,} rows, next_season {b.height:,} rows")


if __name__ == "__main__":
    main()
