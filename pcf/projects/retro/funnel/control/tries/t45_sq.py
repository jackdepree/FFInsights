"""The obvious input beside rank: his last-8 target share squared (convexity: the top targets earn more than a straight line says)."""

import polars as pl

c = pl.col


def forecast(past, now):
    s = c("t_sh_r8").fill_null(0)
    return now.select("gsis_id", "game_id", t_sq=s * s * c("team_targets_fc"))
