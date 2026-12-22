"""The room's slack: share the team's skill players usually take that nobody on this week's list will take; those left absorb it pro rata."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    r = now.with_columns(
        ts=(c("t_sh_r8").fill_null(0) * a).sum().over(T),
        ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T),
    )
    rb = (c("pos") == "RB").cast(pl.Float64)
    # slack against a typical total of skill-player shares (0.75 of targets, 0.9 of carries)
    return r.select(
        "gsis_id", "game_id",
        t_slack=(0.75 - c("ts")) * c("t_sh_r8").fill_null(0) * c("team_targets_fc"),
        c_slack=(0.9 - c("ks")) * c("c_sh_r8").fill_null(0) * c("team_carries_fc") * rb,
    )
