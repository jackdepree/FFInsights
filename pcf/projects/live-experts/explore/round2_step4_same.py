"""live-experts round 2, step 4, "Same as the backtest": each new adapter run at a 2024 moment,
against its pipeline's saved walk-forward history for the same games. Where an adapter reads another
model's rows (availability, line-play, Elo), they come from that model's saved history, as the
builds read them.

Run from pcf/: PYTHONPATH=src .venv/Scripts/python.exe projects/live-experts/explore/round2_step4_same.py [lines|vacated|game ...] [--week N]
"""

# ruff: noqa: E501
from __future__ import annotations

import argparse
import time

import polars as pl

from pcf.config import get_config
from pcf.core import jobs
from pcf.core.seal import seal
from pcf.data.gateway import Gateway, stored_outputs
from pcf.data.timeline.moments import game_moments
from pcf.experts.game_replay import ladder as GRL
from pcf.validation import live
from pcf.validation.adapters import dline_play as DP
from pcf.validation.adapters import game_replay as GR
from pcf.validation.adapters import line_play as LP
from pcf.validation.adapters import vacated_live as VL
from pcf.validation.adapters.truth import PIPELINES

c = pl.col
SEASON = 2024


def compare(outs: list, history: pl.DataFrame, ids: pl.Series, keys: list[str]) -> None:
    for o in outs:
        q = o.model.split("/")[1]
        h = history.filter(c("quantity") == q, c("game_id").is_in(ids.implode()))
        j = o.rows.join(h.select(*keys, hm="mean", h10="q10", h90="q90"), on=keys, how="inner")
        gap = (j["mean"] - j["hm"]).abs()
        width = ((j["q90"] - j["q10"]) / (j["h90"] - j["h10"])).filter((j["h90"] - j["h10"]) > 0)
        print(
            f"  {o.model:44s} rows {o.rows.height:5d} history {h.height:5d} both {j.height:5d}"
            f"  mean gap: median {gap.median():.6f}, 99% {gap.quantile(0.99):.6f}, max {gap.max():.6f}"
            f"  range width ratio: median {width.median():.4f}, {width.min():.3f}-{width.max():.3f}"
        )


def timed(name: str, function):
    t = time.perf_counter()
    out = function()
    print(
        f"{name}: {time.perf_counter() - t:.0f}s, peak {jobs.peak_memory():.2f} GB so far",
        flush=True,
    )
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("which", nargs="*", default=["lines", "vacated", "game"])
    p.add_argument("--week", type=int, default=10)
    a = p.parse_args()
    seal()
    gateway = Gateway()
    games = game_moments(gateway.calendar, "saturday").filter(
        (c("season") == SEASON) & (c("week") == a.week)
    )
    (moment, _), *_ = games.group_by("moment").len().sort("len", descending=True).rows()
    due = games.filter(c("moment") == moment).select(
        "game_id", "season", "week", "kickoff", "moment"
    )
    ids = due["game_id"]
    print(f"{SEASON} week {a.week}: {due.height} games at {moment}")
    here = c("game_id").is_in(ids.implode())

    def saved(model: str, rows: pl.DataFrame) -> dict:
        return {
            model: [live.Output(model, rows.filter(here).with_columns(as_of=pl.lit(moment)), [])]
        }

    if "game" in a.which:
        elo = stored_outputs("elo/margin", 1)
        out = timed(
            "game-replay", lambda: GR.build(gateway, moment, due, saved(GR.NEEDS_JOB, elo), "same")
        )
        compare(out, stored_outputs("game-replay/in_season", 1), ids, ["game_id"])
        # the history's mean is of 1,000 draws; the build's own centres are the exact comparison
        centres = GRL.frame().select("game_id", home_margin="c0_margin", total_points="c0_total")
        centres = centres.unpivot(index="game_id", variable_name="quantity", value_name="centre")
        got = pl.concat([o.rows for o in out]).join(centres, on=["game_id", "quantity"])
        print(
            f"  against the build's centres: {got.height} rows, largest gap {(got['mean'] - got['centre']).abs().max():.9f}"
        )
    if "lines" in a.which:
        line = timed("line-play", lambda: LP.build(gateway, moment, due, {}, "same"))
        compare(line, stored_outputs("line-play/in_season", 2), ids, ["game_id", "team"])
        needs = {DP.LINE_JOB: [o for o in line if o.model == DP.LINE_JOB]}
        out = timed("dline-play", lambda: DP.build(gateway, moment, due, needs, "same"))
        compare(out, stored_outputs("dline-play/in_season", 2), ids, ["game_id", "team"])
    if "vacated" in a.which:
        avail = stored_outputs("availability/next_logit", 1)
        out = timed(
            "vacated-live",
            lambda: VL.build(gateway, moment, due, saved(VL.NEEDS_JOB, avail), "same"),
        )
        history = pl.read_parquet(
            get_config().zone("outputs") / PIPELINES["vacated-live/snap_share"].history
        )
        compare(out, history.filter(here), ids, ["gsis_id", "game_id"])


if __name__ == "__main__":
    main()
