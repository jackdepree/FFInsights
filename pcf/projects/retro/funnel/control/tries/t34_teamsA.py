"""The slack for teams whose abbreviation sorts before M only (about half the teams): is it spread over teams?"""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T))
    k0 = q["ks"].mean() if q.height else 0.9
    r = now.with_columns(ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T))
    rb = ((c("pos") == "RB") & (c("team") < "M")).cast(pl.Float64)
    return r.select("gsis_id", "game_id", c_slack=(k0 - c("ks")) * c("shipped_carries").fill_null(0) * rb)
