"""Aging: backs past 27 lose carries and receivers past 31 lose targets faster than their last-8 averages say."""

import polars as pl

c = pl.col


def forecast(past, now):
    rb = (c("pos") == "RB").cast(pl.Float64)
    a = (c("age").fill_null(26) - 27).clip(0, 8)
    b = (c("age").fill_null(26) - 31).clip(0, 8)
    return now.select(
        "gsis_id", "game_id",
        t_age=b * c("shipped_targets").fill_null(0),
        c_age=a * c("shipped_carries").fill_null(0) * rb,
    )
