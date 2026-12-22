"""Control: the shipped forecast times his chance of a snap, nothing about the team."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    return now.select("gsis_id", "game_id", t_pd=c("shipped_targets") * p, c_pd=c("shipped_carries") * p)
