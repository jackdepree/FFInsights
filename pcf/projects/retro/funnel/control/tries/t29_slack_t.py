"""Targets slack: typical total of listed players' target shares minus this week's; absorbed pro rata by shipped targets."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ts=(c("t_sh_r8").fill_null(0)).sum().over(T))
    t0 = q["ts"].mean() if q.height else 0.75
    r = now.with_columns(listed=(c("t_sh_r8").fill_null(0)).sum().over(T))
    return r.select("gsis_id", "game_id", t_left=(t0 - c("listed")) * c("shipped_targets").fill_null(0))
