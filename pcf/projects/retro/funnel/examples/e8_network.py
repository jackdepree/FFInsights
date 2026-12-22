"""The room as a network: the share his position-mates usually take but may not this week."""

import polars as pl

c = pl.col
ROOM = ("team", "game_id", "pos")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    out_chance = 1 - c("p_active").fill_null(1.0)
    r = now.with_columns(
        t_gone=(c("t_sh_r8").fill_null(0) * out_chance).sum().over(ROOM) - c("t_sh_r8").fill_null(0) * out_chance,
        c_gone=(c("c_sh_r8").fill_null(0) * out_chance).sum().over(ROOM) - c("c_sh_r8").fill_null(0) * out_chance,
    )
    # it goes to him in proportion to what he already takes
    return r.select(
        "gsis_id", "game_id",
        t_room=c("t_gone") * c("shipped_targets"),
        c_room=c("c_gone") * c("shipped_carries"),
    )
