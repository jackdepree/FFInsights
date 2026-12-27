"""Save the shipped ranges' walk-forward history in the standard schema, one folder per base
forecast: `data/outputs/outcome-distributions/<forecast>/<run_id>/history.parquet`. Smooth q10,
q50, q90; q95 and q99 from the fitted tail; the dud and boom chances. Half-PPR, 2020-2024.

    uv run python projects/outcome-distributions/build/publish.py
"""

from __future__ import annotations

import uuid

import common as C
import polars as pl

from pcf.composites.outcome_distributions import ranges, tail

c = pl.col
SEASONS = [2020, 2021, 2022, 2023, 2024]
HALF = "fantasy_points_half"

frame = C.frame()
view = C.gateway().view(C.END_OF_TIME, "in_season", C.INPUTS)
for name in ("lasso", "ecr_blend"):
    base = view.output(f"fantasy-projections/{name}").filter(c("quantity") == HALF)
    p = C.prep(frame, name)
    got = ranges.smooth_ranges(p, SEASONS).select(*C.KEYS, "q10", "q50", "q90")
    far = tail.tail_ranges(p, SEASONS).select(*C.KEYS, "q95", "q99", "p_dud", "p_boom")
    run_id = uuid.uuid4().hex
    out = (
        base.select(*C.KEYS, "as_of", "quantity", "mean", "train_end", "cadence")
        .join(got, on=C.KEYS, how="inner")
        .join(far, on=C.KEYS, how="left")
    )
    out = out.with_columns(
        model=pl.lit(f"smooth-{name}"), model_version=pl.lit("1"), run_id=pl.lit(run_id)
    )
    out = out.select(
        "gsis_id",
        "game_id",
        "as_of",
        "quantity",
        "mean",
        "q10",
        "q50",
        "q90",
        "q95",
        "q99",
        "p_dud",
        "p_boom",
        "model",
        "model_version",
        "run_id",
        "train_end",
        "cadence",
    ).sort("game_id", "gsis_id")
    assert not out.select(C.KEYS).is_duplicated().any()
    assert out.filter((c("q10") > c("q50")) | (c("q50") > c("q90"))).height == 0
    assert out.filter(c("train_end") > c("as_of")).height == 0
    path = C.OUT / name / run_id / "history.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.write_parquet(path)
    print(name, run_id, out.height, path)
