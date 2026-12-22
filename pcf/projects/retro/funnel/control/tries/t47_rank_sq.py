"""Rank in his position room together with the square of his share: does rank add beyond convexity?"""

import polars as pl

c = pl.col
R = ("team", "game_id", "pos")


def forecast(past, now):
    s = c("t_sh_r8").fill_null(0)
    r = now.with_columns(rk=s.rank("ordinal", descending=True).over(R))
    f = c("team_targets_fc")
    return r.select("gsis_id", "game_id", t_sq=s * s * f, t_top=(c("rk") == 1).cast(pl.Float64) * f, t_sec=(c("rk") == 2).cast(pl.Float64) * f)
