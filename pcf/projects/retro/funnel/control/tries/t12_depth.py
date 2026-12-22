"""Depth: air yards per target over his last 12 games; deep roles may earn fewer targets."""

import polars as pl

c = pl.col


def forecast(past, now):
    p = past.filter(c("played") & (c("offense_snaps") > 0)).sort("gw")
    f = p.group_by("gsis_id").agg(v=(c("air_yards").tail(12).sum() / c("targets").tail(12).sum().clip(1)))
    r = now.join(f, on="gsis_id", how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", t_v=c("v").fill_null(0) * c("shipped_targets").fill_null(0))
