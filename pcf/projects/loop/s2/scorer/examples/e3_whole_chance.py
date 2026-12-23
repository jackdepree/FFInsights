"""Plumbing example: a whole chance of over, from a logistic curve of how far his last-8 mean sits above the line."""

import numpy as np
import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    r8 = (
        pl.when(c("stat") == "passing_yards").then(c("passing_yards_r8"))
        .when(c("stat") == "rushing_yards").then(c("rushing_yards_r8"))
        .when(c("stat") == "receiving_yards").then(c("receiving_yards_r8"))
        .otherwise(c("receptions_r8"))
    )  # fmt: skip
    z = now.select(z=((r8 - c("close")) / c("close").clip(1))).to_series().to_numpy()
    p = 1 / (1 + np.exp(-3 * np.nan_to_num(z)))
    return now.select("gsis_id", "game_id", "stat").with_columns(p_over=pl.Series(p))
