"""Rank by the shipped forecast (which already weighs injuries and snaps) instead of last-8 share."""

import polars as pl

c = pl.col
R = ("team", "game_id", "pos")


def forecast(past, now):
    r = now.with_columns(rk=c("shipped_targets").fill_null(0).rank("ordinal", descending=True).over(R))
    top = (c("rk") == 1).cast(pl.Float64)
    sec = (c("rk") == 2).cast(pl.Float64)
    return r.select("gsis_id", "game_id", t_top=top * c("team_targets_fc"), t_sec=sec * c("team_targets_fc"))
