"""The pie and the room's slack together: rescale to the team's total, and absorb the slack."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    p = c("p_snap").fill_null(0.5)
    a = c("p_active").fill_null(1.0)
    rb = (c("pos") == "RB").cast(pl.Float64)
    r = now.with_columns(
        t_all=(c("shipped_targets") * p).sum().over(T),
        c_all=(c("shipped_carries") * p).sum().over(T),
        ts=(c("t_sh_r8").fill_null(0) * a).sum().over(T),
        ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T),
    )
    return r.select(
        "gsis_id", "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc") * rb,
        t_slack=(0.75 - c("ts")) * c("t_sh_r8").fill_null(0) * c("team_targets_fc"),
        c_slack=(0.9 - c("ks")) * c("c_sh_r8").fill_null(0) * c("team_carries_fc") * rb,
    )
