"""Explanation test: the shipped forecast itself as one more column (the scorer's own line uses its raw product), and its product with the chance of a snap again, to compare."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    return now.select(
        "gsis_id",
        "game_id",
        t_ship=c("shipped_targets"),
        c_ship=c("shipped_carries"),
        t_ship1=c("shipped_targets").fill_null(0.0),
        c_ship1=c("shipped_carries").fill_null(0.0),
    )
