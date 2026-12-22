"""Rank on the team: his rank among teammates (same position) by last-8 target share; the top of a room is worth more than a line through shares says."""

import polars as pl

c = pl.col
R = ("team", "game_id", "pos")


def forecast(past, now):
    r = now.with_columns(rk=c("t_sh_r8").fill_null(0).rank("ordinal", descending=True).over(R))
    top = (c("rk") == 1).cast(pl.Float64)
    sec = (c("rk") == 2).cast(pl.Float64)
    return r.select("gsis_id", "game_id", t_top=top * c("team_targets_fc"), t_sec=sec * c("team_targets_fc"))
