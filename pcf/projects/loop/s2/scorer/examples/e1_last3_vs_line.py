"""Plumbing example: how far his last three games' yards sit from the line (stat-free z-score)."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    # rows of `now` carry the player's own r3 and r8 for the stat as columns named <stat>_r3 / <stat>_r8
    stat_r3 = (
        pl.when(c("stat") == "passing_yards").then(c("passing_yards_r3"))
        .when(c("stat") == "rushing_yards").then(c("rushing_yards_r3"))
        .when(c("stat") == "receiving_yards").then(c("receiving_yards_r3"))
        .otherwise(c("receptions_r3"))
    )  # fmt: skip
    return now.select("gsis_id", "game_id", "stat", gap_r3=(stat_r3 - c("close")) / c("close").clip(1))
