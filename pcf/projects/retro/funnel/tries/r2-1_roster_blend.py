"""Roster total: the team's total moved halfway from its forecast toward the sum of its players' expected volume (shipped forecast times chance of a snap), shared out by those expectations."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    r = now.with_columns(
        sh_t=c("shipped_targets").fill_null(0) * p, sh_c=c("shipped_carries").fill_null(0) * p,
    ).with_columns(
        it=c("sh_t").sum().over(ALL), ic=c("sh_c").sum().over(ALL),
    ).with_columns(
        nt=0.5 * c("team_targets_fc") + 0.5 * c("it"), nc=0.5 * c("team_carries_fc") + 0.5 * c("ic"),
    )
    return r.select(
        "gsis_id", "game_id",
        t_rost=(c("sh_t") / c("it").clip(1e-6)) * (c("nt") - c("team_targets_fc")),
        c_rost=(c("sh_c") / c("ic").clip(1e-6)) * (c("nc") - c("team_carries_fc")),
    )
