"""Opponent-scaled pie: the e4 pie, with each team's totals scaled by what its opponent allowed to backs and receivers last 8 weeks."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    r = now.with_columns(
        t_all=(c("shipped_targets") * p).sum().over(ALL),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
    ).with_columns(
        t_opp=(c("o_a_targets_r") / c("o_a_targets_r").mean()).fill_null(1.0),
        c_opp=(c("o_a_carries_r") / c("o_a_carries_r").mean()).fill_null(1.0),
    )  # fmt: skip
    return r.select(
        "gsis_id",
        "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
        t_opp=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc") * c("t_opp"),
        c_opp=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc") * c("c_opp"),
    )
