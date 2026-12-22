"""The team as a pie: the shipped forecasts rescaled so a team's shares add to its forecast total."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    # the share of the pie each player is expected to take, if he plays with his forecast chance
    p = c("p_snap").fill_null(0.5)
    r = now.with_columns(
        t_all=(c("shipped_targets") * p).sum().over(ALL),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
    )
    return r.select(
        "gsis_id", "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
    )
