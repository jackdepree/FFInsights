"""Control: only the roster total against the team forecast, spread by the shipped forecast without his own chance of a snap."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    k = ["team", "game_id"]
    t, r = c("shipped_targets").fill_null(0), c("shipped_carries").fill_null(0)
    return now.select(
        "gsis_id", "game_id",
        t_lv=t * ((t * p).sum().over(k) / c("team_targets_fc").clip(1) - 1),
        c_lv=r * ((r * p).sum().over(k) / c("team_carries_fc").clip(1) - 1),
    )
