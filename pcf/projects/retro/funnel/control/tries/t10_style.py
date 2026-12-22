"""Style raw: depth (air yards per target), yards per target, red-zone and goal-line shares over his last 12 games, no compression."""

import polars as pl

c = pl.col


def forecast(past, now):
    p = past.filter(c("played") & (c("offense_snaps") > 0)).sort("gw")
    f = p.group_by("gsis_id").agg(
        depth=(c("air_yards").tail(12).sum() / c("targets").tail(12).sum().clip(1)),
        ypt=(c("rec_yards").tail(12).sum() / c("targets").tail(12).sum().clip(1)),
        ypc=(c("rush_yards").tail(12).sum() / c("carries").tail(12).sum().clip(1)),
        rzt=(c("rz_targets").tail(12).sum() / c("team_targets").tail(12).sum().clip(1)),
        glc=(c("gl_carries").tail(12).sum() / c("team_carries").tail(12).sum().clip(1)),
    )
    r = now.join(f, on="gsis_id", how="left", maintain_order="left")
    rb = (c("pos") == "RB").cast(pl.Float64)
    st = c("shipped_targets").fill_null(0)
    sc = c("shipped_carries").fill_null(0)
    return r.select(
        "gsis_id", "game_id",
        t_depth=c("depth").fill_null(0) * st, t_ypt=c("ypt").fill_null(0) * st, t_rz=c("rzt").fill_null(0) * c("team_targets_fc"),
        c_ypc=c("ypc").fill_null(0) * sc * rb, c_gl=c("glc").fill_null(0) * c("team_carries_fc") * rb,
    )
