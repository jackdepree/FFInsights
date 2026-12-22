"""Targets slack, same recipe as carries: listed players' typical target-share total minus this week's available total, pro rata by shipped targets."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ts=(c("t_sh_r8").fill_null(0) * a).sum().over(T))
    k0 = q["ts"].mean() if q.height else 0.75
    r = now.with_columns(ts=(c("t_sh_r8").fill_null(0) * a).sum().over(T))
    rb = pl.lit(1.0)
    return r.select("gsis_id", "game_id", t_slack=(k0 - c("ts")) * c("shipped_targets").fill_null(0) * rb)
