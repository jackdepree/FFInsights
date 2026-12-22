"""The left-roster slack, first four weeks only: is it roster turnover or something that persists all season?"""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ks=(c("c_sh_r8").fill_null(0)).sum().over(T))
    k0 = q["ks"].mean() if q.height else 0.9
    r = now.with_columns(listed=(c("c_sh_r8").fill_null(0)).sum().over(T))
    rb = (c("pos") == "RB").cast(pl.Float64)
    return r.select("gsis_id", "game_id", c_left=((c("week") <= 4).cast(pl.Float64)) * (k0 - c("listed")) * c("shipped_carries").fill_null(0) * rb)
