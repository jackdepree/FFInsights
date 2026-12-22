"""Thin-sample snap pull: his recent snap share is shrunk toward the position's average, harder the fewer games he has played (four games' weight on the average)."""

import polars as pl

c = pl.col
K = 4.0


def _out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_sample=c("shipped_targets").fill_null(0.0) * adj,
        c_sample=c("shipped_carries").fill_null(0.0) * adj,
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    pm = c("snap_r8").mean().over("pos")
    n = c("hist").fill_null(0).cast(pl.Float64).clip(0.0, 8.0)
    r = now.with_columns(
        n=n,
        pm=pm,
    )
    est = (c("n") * c("snap_r8").fill_null(c("pm")) + K * c("pm")) / (c("n") + K)
    sh = c("snap_hat").fill_null(c("snap_r8")).clip(0.05, 1.0)
    r = r.with_columns(ratio=(est / sh).fill_null(1.0).clip(0.5, 1.5))
    return _out(r)
