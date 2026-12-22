"""Trend: each player's least-squares slope of target share and carry share over his last 8 games, as two numbers."""

import numpy as np
import polars as pl

c = pl.col
N = 8


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played")).with_columns(
        t_sh=(c("targets") / c("team_targets").clip(1)).fill_null(0),
        c_sh=(c("carries") / c("team_carries").clip(1)).fill_null(0),
    )
    g = p.group_by("gsis_id", maintain_order=True).agg(
        pl.col("t_sh").tail(N), pl.col("c_sh").tail(N))
    g = g.filter(c("t_sh").list.len() == N)
    x = np.arange(N, dtype=float)
    xc = x - x.mean()
    t = np.array(g["t_sh"].to_list(), float)
    cs = np.array(g["c_sh"].to_list(), float)
    slopes = g.select("gsis_id").with_columns(
        t_slope=pl.Series(t @ xc / (xc @ xc)),
        c_slope=pl.Series(cs @ xc / (xc @ xc)),
    )
    r = now.join(slopes, on="gsis_id", how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", "t_slope", "c_slope")
