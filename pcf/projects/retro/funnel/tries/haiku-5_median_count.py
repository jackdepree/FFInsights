"""Counts, not averages: the median of his last-8 played games' targets and carries, a count that one big game can't pull."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    med = (
        past.filter(c("played"))
        .group_by("gsis_id")
        .agg(
            t_med=c("targets").tail(8).median(),
            c_med=c("carries").tail(8).median(),
        )
    )
    r = now.join(med, on="gsis_id", how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", t_med=c("t_med"), c_med=c("c_med"))
