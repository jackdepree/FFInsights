"""Carries rank among backs: lead back and second back by last-8 carry share, times the team's forecast carries."""

import polars as pl

c = pl.col
R = ("team", "game_id")


def forecast(past, now):
    s = c("c_sh_r8").fill_null(0) * (c("pos") == "RB").cast(pl.Float64)
    r = now.with_columns(rk=s.rank("ordinal", descending=True).over(R))
    f = c("team_carries_fc") * (c("pos") == "RB").cast(pl.Float64)
    return r.select("gsis_id", "game_id", c_top=(c("rk") == 1).cast(pl.Float64) * f, c_sec=(c("rk") == 2).cast(pl.Float64) * f)
