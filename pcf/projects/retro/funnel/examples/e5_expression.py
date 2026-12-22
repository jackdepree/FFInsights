"""Another expression of the target: square root of his last-8 opportunities per snap, times his forecast snaps."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    rate = (
        past.filter(c("played") & (c("offense_snaps") > 0))
        .group_by("gsis_id")
        .agg(
            t=(c("targets") / c("offense_snaps")).sqrt().tail(8).mean(),
            k=(c("carries") / c("offense_snaps")).sqrt().tail(8).mean(),
            snaps=c("team_snaps").tail(8).mean(),
        )
    )
    r = now.join(rate, on="gsis_id", how="left", maintain_order="left")
    n = c("snap_hat").fill_null(c("snap_r8")) * c("snaps")
    return r.select("gsis_id", "game_id", t_root=c("t") ** 2 * n, c_root=c("k") ** 2 * n)
