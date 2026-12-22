"""Only listed backs likely to be out (their last-8 share times chance of not playing), absorbed pro rata by shipped carries."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    r = now.with_columns(gone=(c("c_sh_r8").fill_null(0) * (1 - a) * (c("pos") == "RB").cast(pl.Float64)).sum().over(T))
    rb = (c("pos") == "RB").cast(pl.Float64)
    return r.select("gsis_id", "game_id", c_out=(c("gone") - c("c_sh_r8").fill_null(0) * (1 - a) * rb) * c("shipped_carries").fill_null(0) * rb)
