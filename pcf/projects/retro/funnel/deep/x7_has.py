"""Explanation test: a flag for "the shipped forecast exists" (empty in 2016, the first training season), and the flag times the team's forecast totals."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    h = c("shipped_targets").is_not_null().cast(pl.Float64)
    return now.select(
        "gsis_id",
        "game_id",
        t_has=h,
        c_has=h,
        t_hasfc=h * c("team_targets_fc").fill_null(0.0),
        c_hasfc=h * c("team_carries_fc").fill_null(0.0),
    )
