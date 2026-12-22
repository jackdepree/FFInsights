"""Memory of role: snap share in his last game vs his last 8; coaches move snaps before they move targets."""

import polars as pl

c = pl.col


def forecast(past, now):
    d = (c("snap_last") - c("snap_r8")).fill_null(0)
    rb = (c("pos") == "RB").cast(pl.Float64)
    return now.select(
        "gsis_id", "game_id",
        t_trend=d * c("shipped_targets").fill_null(0),
        c_trend=d * c("shipped_carries").fill_null(0) * rb,
    )
