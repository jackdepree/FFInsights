"""Absent mates' snaps: the snap share a teammate at his position is expected to lose (his chance of being out times his snap estimate) goes to the healthy mates, in proportion to their own snap estimates; a player's snap estimate rises by his share of what the others lost."""

import polars as pl

c = pl.col


def _out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_absence=c("shipped_targets").fill_null(0.0) * adj,
        c_absence=c("shipped_carries").fill_null(0.0) * adj,
    )


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    r = now.with_columns(
        sh=c("snap_hat").fill_null(c("snap_r8")).fill_null(0.0).clip(0.05, 1.0),
        pa=c("p_active").fill_null(1.0).clip(0.0, 1.0),
    )
    r = r.with_columns(own_loss=(1.0 - c("pa")) * c("sh"), w=c("pa") * c("sh"))
    r = r.with_columns(
        L=c("own_loss").sum().over(["team", "game_id", "pos"]),
        H=c("w").sum().over(["team", "game_id", "pos"]),
    )
    others_loss = c("L") - c("own_loss")
    others_healthy = c("H") - c("w")
    gain = pl.when(others_healthy > 1e-9).then(others_loss * c("w") / others_healthy).otherwise(0.0)
    r = r.with_columns(ratio=((c("sh") + gain) / c("sh")).fill_null(1.0).clip(0.5, 1.5))
    return _out(r)
