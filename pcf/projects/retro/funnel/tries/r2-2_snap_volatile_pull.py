"""Volatile snaps pulled to the room's level: a player whose snap share swings a lot over his last eight games has his snap estimate pulled toward the position's average, by the size of the swing against the typical swing."""

import polars as pl

c = pl.col


def _out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_volpull=c("shipped_targets").fill_null(0.0) * adj,
        c_volpull=c("shipped_carries").fill_null(0.0) * adj,
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    v = (
        past.filter(c("played") & c("snap_share").is_not_null())
        .sort("gw")
        .group_by("gsis_id")
        .agg(sd8=c("snap_share").tail(8).std(), n8=c("snap_share").tail(8).len())
    )
    r = now.join(v, on="gsis_id", how="left", maintain_order="left")
    sh = c("snap_hat").fill_null(c("snap_r8")).clip(0.05, 1.0)
    room = c("snap_hat").fill_null(c("snap_r8")).mean().over("pos")
    typical = c("sd8").median().over("pos")
    w = (c("sd8").fill_null(0.0) / (c("sd8").fill_null(0.0) + typical).clip(1e-9)).clip(0.0, 0.8)
    est = (1.0 - w) * sh + w * room
    r = r.with_columns(ratio=(est / sh).fill_null(1.0).clip(0.5, 1.5))
    return _out(r)
