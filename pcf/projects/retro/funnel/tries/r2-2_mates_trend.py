"""Shared room trend: each teammate at his position has a snap change (last three games against last eight); a player's snap estimate moves by the average change of his teammates at that position, leaving himself out."""

import polars as pl

c = pl.col


def _out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_mates=c("shipped_targets").fill_null(0.0) * adj,
        c_mates=c("shipped_carries").fill_null(0.0) * adj,
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    d = (
        past.filter(c("played") & c("snap_share").is_not_null())
        .sort("gw")
        .group_by("gsis_id")
        .agg(
            s3=c("snap_share").tail(3).mean(),
            s8=c("snap_share").tail(8).mean(),
            n8=c("snap_share").tail(8).len(),
        )
        .with_columns(dlt=pl.when(c("n8") >= 4).then(c("s3") - c("s8")).otherwise(None))
        .select("gsis_id", "dlt")
    )
    r = now.join(d, on="gsis_id", how="left", maintain_order="left")
    dd = c("dlt").fill_null(0.0)
    nn = c("dlt").is_not_null().cast(pl.Float64)
    S = dd.sum().over(["team", "pos"])
    N = nn.sum().over(["team", "pos"])
    loo = pl.when((N - nn) > 0).then((S - dd) / (N - nn)).otherwise(0.0)
    r = r.with_columns(loo=loo)
    sh = c("snap_hat").fill_null(c("snap_r8")).clip(0.05, 1.0)
    est = sh + c("loo")
    r = r.with_columns(ratio=(est / sh).fill_null(1.0).clip(0.5, 1.5))
    return _out(r)
