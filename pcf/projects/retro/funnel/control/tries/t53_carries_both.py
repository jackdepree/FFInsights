"""Carries two ways: the room's unclaimed slack and the lead/second back's rank, together."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T))
    k0 = q["ks"].mean() if q.height else 0.9
    isrb = (c("pos") == "RB").cast(pl.Float64)
    r = now.with_columns(ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T), rk=(c("c_sh_r8").fill_null(0) * isrb).rank("ordinal", descending=True).over(T))
    f = c("team_carries_fc") * isrb
    return r.select(
        "gsis_id", "game_id",
        c_slack=(k0 - c("ks")) * c("shipped_carries").fill_null(0) * isrb,
        c_top=(c("rk") == 1).cast(pl.Float64) * f, c_sec=(c("rk") == 2).cast(pl.Float64) * f,
    )
