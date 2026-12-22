"""Receiving-back carry pie: the team's carries split by each back's share of carries, discounted by his recent share of targets (pass-catchers get fewer carries), beside the e4 pie."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    r = now.with_columns(
        t_all=(c("shipped_targets") * p).sum().over(ALL),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
        cw=c("c_sh_r8").fill_null(0.0) * p * (1.0 - c("t_sh_r8").fill_null(0.0).clip(0.0, 1.0)),
    ).with_columns(
        cw_all=c("cw").sum().over(ALL),
    )  # fmt: skip
    return r.select(
        "gsis_id",
        "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
        c_recv=c("cw") / c("cw_all").clip(1e-9) * c("team_carries_fc"),
    )
