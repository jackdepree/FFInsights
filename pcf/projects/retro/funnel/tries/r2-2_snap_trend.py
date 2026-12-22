"""Snap trend: his last three played games' snap share, carried half-way on by its change from his last eight, as a ratio to participation's snap share."""

import polars as pl

c = pl.col


def _out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_trend=c("shipped_targets").fill_null(0.0) * adj,
        c_trend=c("shipped_carries").fill_null(0.0) * adj,
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    s = (
        past.filter(c("played") & c("snap_share").is_not_null())
        .sort("gw")
        .group_by("gsis_id")
        .agg(s3=c("snap_share").tail(3).mean(), s8=c("snap_share").tail(8).mean())
    )
    r = now.join(s, on="gsis_id", how="left", maintain_order="left")
    trend = (c("s3") + 0.5 * (c("s3") - c("s8"))).clip(0.0, 1.0)
    base = c("snap_hat").fill_null(c("snap_r8")).clip(0.05, 1.0)
    return _out(r.with_columns(ratio=(trend / base).fill_null(1.0).clip(0.5, 1.5)))
