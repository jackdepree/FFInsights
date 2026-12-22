"""Reliability of history: a player with a full 8 games of history deserves more weight on his own average than one with thin history."""

import polars as pl

c = pl.col


def forecast(past, now):
    h = (c("hist").fill_null(0).cast(pl.Float64) / 8)
    rb = (c("pos") == "RB").cast(pl.Float64)
    return now.select("gsis_id", "game_id", t_hist=h * c("shipped_targets").fill_null(0), c_hist=h * c("shipped_carries").fill_null(0) * rb)
