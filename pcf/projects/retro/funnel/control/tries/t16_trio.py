"""Depth, yards per target and red-zone share together (the style trio), targets only, each in raw units not times shipped."""

import polars as pl

c = pl.col


def forecast(past, now):
    p = past.filter(c("played") & (c("offense_snaps") > 0)).sort("gw")
    f = p.group_by("gsis_id").agg(
        d=(c("air_yards").tail(12).sum() / c("targets").tail(12).sum().clip(1)),
        y=(c("rec_yards").tail(12).sum() / c("targets").tail(12).sum().clip(1)),
        z=(c("rz_targets").tail(12).sum() / c("team_targets").tail(12).sum().clip(1)),
    )
    r = now.join(f, on="gsis_id", how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", t_d=c("d").fill_null(0), t_y=c("y").fill_null(0), t_z=c("z").fill_null(0))
