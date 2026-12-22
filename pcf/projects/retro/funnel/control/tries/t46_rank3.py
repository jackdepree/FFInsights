"""Rank among all the team's pass catchers (RB, WR, TE together), top 1, 2, 3 indicators."""

import polars as pl

c = pl.col
R = ("team", "game_id")


def forecast(past, now):
    r = now.with_columns(rk=c("t_sh_r8").fill_null(0).rank("ordinal", descending=True).over(R))
    f = c("team_targets_fc")
    return r.select("gsis_id", "game_id", t_r1=(c("rk") == 1).cast(pl.Float64) * f, t_r2=(c("rk") == 2).cast(pl.Float64) * f, t_r3=(c("rk") == 3).cast(pl.Float64) * f)
