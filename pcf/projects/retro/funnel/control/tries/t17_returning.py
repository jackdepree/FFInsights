"""Returning from absence: games he missed among the team's last 3 (rostered but did not play) ramp-up."""

import polars as pl

c = pl.col


def forecast(past, now):
    m = past.sort("gw").group_by("gsis_id").agg(
        miss=(~c("played")).tail(3).sum().cast(pl.Float64), n=c("played").tail(3).len()
    )
    r = now.join(m, on="gsis_id", how="left", maintain_order="left")
    rb = (c("pos") == "RB").cast(pl.Float64)
    return r.select(
        "gsis_id", "game_id",
        t_ret=c("miss").fill_null(0) * c("shipped_targets").fill_null(0),
        c_ret=c("miss").fill_null(0) * c("shipped_carries").fill_null(0) * rb,
    )
