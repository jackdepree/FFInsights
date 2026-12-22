"""The simplest slack: carries only, backs only, one column (typical room total minus the available shares, times his share and the team's carries)."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T))
    k0 = q["ks"].mean() if q.height else 0.9
    r = now.with_columns(ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T))
    rb = (c("pos") == "RB").cast(pl.Float64)
    return r.select("gsis_id", "game_id", c_slack=(k0 - c("ks")) * c("c_sh_r8").fill_null(0) * c("team_carries_fc") * rb)
