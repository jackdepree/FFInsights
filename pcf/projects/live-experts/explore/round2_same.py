"""live-experts round 2, "Same as the backtest": each adapter run at a 2024 moment, against its
pipeline's saved walk-forward history for the same games. participation's forecasts for those games
come from its saved histories, as the builds read them.

Run from pcf/: PYTHONPATH=src .venv/Scripts/python.exe projects/live-experts/explore/round2_same.py [week ...]
"""

# ruff: noqa: E501
from __future__ import annotations

import sys

import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import ros as R
from pcf.config import get_config
from pcf.core.seal import seal
from pcf.data.gateway import Gateway
from pcf.data.timeline.moments import game_moments
from pcf.validation import live
from pcf.validation.adapters import environment_total as ENV
from pcf.validation.adapters import player_opportunity as PO
from pcf.validation.adapters import qb_talent as QB
from pcf.validation.adapters.truth import PIPELINES

c = pl.col
SEASON = 2024


def history(path: str, quantity: str) -> pl.DataFrame:
    return pl.read_parquet(get_config().zone("outputs") / path).filter(c("quantity") == quantity)


def compare(out: live.Output, path: str, quantity: str, games: pl.Series, keys: list[str]) -> None:
    h = history(path, quantity).filter(c("game_id").is_in(games.implode()))
    j = out.rows.join(h.select(*keys, hm="mean", h10="q10", h90="q90"), on=keys, how="inner")
    gap = (j["mean"] - j["hm"]).abs()
    print(
        f"  {out.model:32s} rows {out.rows.height:5d}  in both {j.height:5d}  history {h.height:5d}"
        f"  mean gap: median {gap.median():.5f}, 99% {gap.quantile(0.99):.5f}, max {gap.max():.5f}"
        f"  | q10 max {(j['q10'] - j['h10']).abs().max():.3f}  q90 max {(j['q90'] - j['h90']).abs().max():.3f}"
        f"  | corr {pl.corr(j['mean'], j['hm'], eager=True).item() if j.height > 2 else float('nan'):.4f}"
    )


def saved_participation(variant_rows: pl.DataFrame, moment, games: pl.Series) -> pl.DataFrame:
    return variant_rows.filter(c("game_id").is_in(games.implode())).with_columns(as_of=pl.lit(moment))


def main(weeks: list[int]) -> None:
    seal()
    gateway = Gateway()
    outputs = get_config().zone("outputs") / "participation"
    trees = pl.read_parquet(outputs / "trees_week" / B.PART_RUNS["trees_week"] / "history.parquet")
    rest = pl.read_parquet(outputs / "lasso_rest" / R.REST_RUN / "history.parquet")
    every = game_moments(gateway.calendar, "saturday")
    for week in weeks:
        games = every.filter((c("season") == SEASON) & (c("week") == week))
        # the week's main moment (Saturday noon): Sunday and Monday games
        (moment, _), *_ = games.group_by("moment").len().sort("len", descending=True).rows()
        due = games.filter(c("moment") == moment).select("game_id", "season", "week", "kickoff", "moment")
        ids = due["game_id"]
        print(f"{SEASON} week {week}: {due.height} games at {moment}")
        for kind, job, rows in (("next", PO.NEXT_JOB, trees), ("ros", PO.ROS_JOB, rest)):
            part = saved_participation(rows.sort("as_of").unique(B.KEYS, keep="last"), moment, ids)
            needs = {job: [live.Output(job, part, B.KEYS)]}
            for out in PO.build(kind, gateway, moment, due, needs, "same"):
                p = PIPELINES[out.model]
                compare(out, p.history, p.quantity, ids, p.keys)
        for out in ENV.build(gateway, moment, due, {}, "same"):
            p = PIPELINES[out.model]
            compare(out, p.history, p.quantity, ids, p.keys)
        for out in QB.build(gateway, moment, due, {}, "same"):
            if out.model == QB.NEXT:
                p = PIPELINES[out.model]
                compare(out, p.history, p.quantity, ids, p.keys)
            else:
                compare(out, "qb-talent/value/cfa68589a8f64f238f565524d81c34f5/history.parquet", "value_points_game", ids, out.keys)


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]] or [10])
