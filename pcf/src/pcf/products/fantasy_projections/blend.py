"""I992: the ECR bar moved k of the way towards ours, k per position chosen each week by the range
score on the earlier weeks (the bar itself, k = 0, until there are enough of them)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.products.fantasy_projections import ranges

c = pl.col
# the fitted rung the shipped blend moves the bar towards: the net (the CEO, 2026-12-26;
# decision 0110, call 1). The ECR-free ladder is separate: there the net only ties the lasso.
BASE = "net"
KEYS = ["gsis_id", "game_id"]
GRID = tuple(np.round(np.linspace(0, 1, 21), 2).tolist())


def blend(
    bar: pl.DataFrame,
    ours: pl.DataFrame,
    frame: pl.DataFrame,
    seasons: Sequence[int],
    grid: Sequence[float] = GRID,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """(keys, mean) of the blend on the rows both forecast, and the k used per position-week."""
    both = bar.select(*KEYS, "mean").join(ours.select(*KEYS, ours="mean"), on=KEYS)
    both = both.join(frame.select(*KEYS, "position", "week_id"), on=KEYS)
    scores = []
    for k in grid:
        pred = both.select(*KEYS, mean=c("mean") + k * (c("ours") - c("mean")))
        d = ranges.scored(ranges.tier_ranges(ranges.prepared(pred, frame), seasons))
        d = (
            d.drop_nulls("loss")
            .group_by("position", "week_id")
            .agg(total=c("loss").sum(), n=pl.len())
        )
        scores.append(d.with_columns(k=pl.lit(k)))
    s = pl.concat(scores).sort("position", "k", "week_id")
    s = s.with_columns(
        past=c("total").cum_sum().shift(1).over("position", "k"),
        rows=c("n").cum_sum().shift(1).over("position", "k"),
    ).filter(c("rows") >= ranges.MIN_PAST)
    best = (
        s.sort("past", "k")
        .group_by("position", "week_id")
        .first()
        .select("position", "week_id", "k")
    )
    out = both.join(best, on=["position", "week_id"], how="left")
    out = out.with_columns(c("k").fill_null(0.0))
    mean = c("mean") + c("k") * (c("ours") - c("mean"))
    return out.select(*KEYS, mean=mean), out.select("position", "week_id", "k").unique()
