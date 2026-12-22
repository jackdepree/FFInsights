"""Sharp pie: the team's targets split by each receiver's recent share squared, so the top target-getter takes more than his share, beside the e4 pie."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    r = now.with_columns(
        t_all=(c("shipped_targets") * p).sum().over(ALL),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
        sq=(c("t_sh_r8").fill_null(0.0) * p) ** 2,
    ).with_columns(
        sq_all=c("sq").sum().over(ALL),
    )  # fmt: skip
    return r.select(
        "gsis_id",
        "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
        t_sharp=c("sq") / c("sq_all").clip(1e-9) * c("team_targets_fc"),
    )
