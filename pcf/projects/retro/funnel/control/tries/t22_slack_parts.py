"""Two parts of the carries slack: shares of backs who left the roster (no longer listed) vs shares of listed backs who are likely out."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ks=(c("c_sh_r8").fill_null(0)).sum().over(T))
    k0 = q["ks"].mean() if q.height else 0.9
    r = now.with_columns(
        listed=(c("c_sh_r8").fill_null(0)).sum().over(T),
        gone=(c("c_sh_r8").fill_null(0) * (1 - a)).sum().over(T),
    )
    rb = (c("pos") == "RB").cast(pl.Float64)
    w = c("c_sh_r8").fill_null(0) * c("team_carries_fc") * rb
    return r.select(
        "gsis_id", "game_id",
        c_left=(k0 - c("listed")) * w,
        c_out=c("gone") * w,
    )
