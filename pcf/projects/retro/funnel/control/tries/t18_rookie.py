"""Draft capital: for players with few games, a higher pick earns a bigger role than the (empty) history says."""

import polars as pl

c = pl.col


def forecast(past, now):
    w = ((8 - c("games_played").fill_null(0)).clip(0, 8) / 8)
    d = (1 / (1 + c("draft_number").fill_null(300).cast(pl.Float64) / 32))
    rb = (c("pos") == "RB").cast(pl.Float64)
    return now.select(
        "gsis_id", "game_id",
        t_draft=w * d * c("team_targets_fc"),
        c_draft=w * d * c("team_carries_fc") * rb,
    )
