"""Injury report: a player listed questionable or limited in practice who plays still carries a smaller load."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    rs = c("report_status").fill_null("")
    ps = c("practice_status").fill_null("")
    q = (rs.str.to_lowercase().str.contains("question|doubt")).cast(pl.Float64)
    lim = (ps.str.to_lowercase().str.contains("limited|did not")).cast(pl.Float64)
    return now.select(
        "gsis_id", "game_id",
        t_q=q * c("shipped_targets").fill_null(0), c_q=q * c("shipped_carries").fill_null(0),
        t_lim=lim * c("shipped_targets").fill_null(0), c_lim=lim * c("shipped_carries").fill_null(0),
    )
