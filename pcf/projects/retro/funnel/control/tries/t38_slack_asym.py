"""The carries slack split by sign: unclaimed carries (positive slack) and over-claimed room (negative) may move the backs differently."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ks=(c("c_sh_r8").fill_null(0)).sum().over(T))
    k0 = q["ks"].mean() if q.height else 0.9
    r = now.with_columns(sl=k0 - (c("c_sh_r8").fill_null(0)).sum().over(T))
    rb = (c("pos") == "RB").cast(pl.Float64)
    w = c("shipped_carries").fill_null(0) * rb
    return r.select("gsis_id", "game_id", c_pos=c("sl").clip(lower_bound=0) * w, c_neg=c("sl").clip(upper_bound=0) * w)
