"""Plumbing example: the line's own move from open to close, as a share of the line."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    return now.select("gsis_id", "game_id", "stat", move=(c("close") - c("open")) / c("close").clip(1))
