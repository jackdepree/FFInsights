"""Room rank 1, 2 and 3 by last-8 share times chance of playing (adds the third man to t50)."""

import polars as pl

c = pl.col
R = ("team", "game_id", "pos")


def forecast(past, now):
    r = now.with_columns(rk=(c("t_sh_r8").fill_null(0) * c("p_active").fill_null(1.0)).rank("ordinal", descending=True).over(R))
    f = c("team_targets_fc")
    return r.select("gsis_id", "game_id", t_r1=(c("rk") == 1).cast(pl.Float64) * f, t_r2=(c("rk") == 2).cast(pl.Float64) * f, t_r3=(c("rk") == 3).cast(pl.Float64) * f)
