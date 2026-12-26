"""D14, the review's check of I1076 (written after its result): does a mover's new pay still help beside
our own early forecast? The forecast is player-opportunity's Week 1 targets (history v3), or
fantasy-projections' first PPR projection of the season (Weeks 1-2; it uses the expert rankings, and
Week 2 already knows Week 1, so it is a hard comparison).

    PYTHONPATH=src uv run python projects/retro/batches/d14_pay_review.py
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import polars as pl
from d14_common import groups_of, ols
from d14_pay import sample

OUT = Path(os.environ["PCF_DATA_DIR"]) / "outputs"
FORECASTS = {
    "Week 1 targets": ("player-opportunity/4acff84698fc42cfa32b43f521be9534", "targets", 1),
    "first fantasy projection": ("fantasy-projections/**/8a6c54ee*", "fantasy_points_ppr", 2),
}


def forecast(folder: str, quantity: str, last_week: int) -> pl.DataFrame:
    path = next(OUT.glob(f"{folder}/history.parquet"))
    d = pl.read_parquet(path).filter(pl.col("quantity") == quantity)
    d = d.with_columns(season=pl.col("game_id").str.slice(0, 4).cast(pl.Int32), week=pl.col("game_id").str.slice(5, 2).cast(pl.Int32))
    return d.filter(pl.col("week") <= last_week).group_by("gsis_id", "season").agg(fc=pl.col("mean").mean())


def main() -> None:
    movers = sample()[0]
    for label, spec in FORECASTS.items():
        x = movers.join(forecast(*spec), on=["gsis_id", "season"]).drop_nulls(["fc", "new_share"]).sort("gsis_id", "season")
        y, season = x["new_share"].to_numpy(), x["season"].to_numpy()
        base = np.column_stack([np.ones(x.height), x["share"], x["fc"]])
        tests = [s for s in np.unique(season) if s >= season.min() + 2]
        for name in ("left", "lpay"):
            z = ((x[name] - x[name].mean()) / x[name].std()).to_numpy()
            full, rng, g = np.column_stack([base, z]), np.random.default_rng(14), groups_of(x["gsis_id"].to_numpy())
            draws = [np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))]) for _ in range(1000)]
            lo, hi = np.percentile([ols(full[i], y[i])[-1] for i in draws], [5, 95])
            err = [sum(((y[season == s] - M[season == s] @ ols(M[season < s], y[season < s])) ** 2).sum() for s in tests) for M in (base, full)]
            print(f"{label}, {x.height} movers from {season.min()}: {name} {100 * ols(full, y)[-1]:+.2f} points of share a sd ({100 * lo:+.2f} to {100 * hi:+.2f}); walk-forward squared error {100 * (err[1] / err[0] - 1):+.1f}%")


if __name__ == "__main__":
    main()
