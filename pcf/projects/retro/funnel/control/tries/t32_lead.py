"""The slack (pro rata by shipped carries) for each team's lead back only."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T))
    k0 = q["ks"].mean() if q.height else 0.9
    r = now.with_columns(ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T))
    rb = ((c("pos") == "RB") & (c("shipped_carries") == c("shipped_carries").max().over(T))).cast(pl.Float64)
    return r.select("gsis_id", "game_id", c_slack=(k0 - c("ks")) * c("shipped_carries").fill_null(0) * rb)
