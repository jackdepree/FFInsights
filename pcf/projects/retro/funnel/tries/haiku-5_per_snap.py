"""Per snap, not per game: his last-8 targets and carries per offensive snap, times his forecast snaps in a team's usual number of plays."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    rate = (
        past.filter(c("played") & (c("offense_snaps") > 0) & (c("team_snaps") > 0))
        .group_by("gsis_id")
        .agg(
            t_ps=(c("targets") / c("offense_snaps")).tail(8).mean(),
            k_ps=(c("carries") / c("offense_snaps")).tail(8).mean(),
            plays=c("team_snaps").tail(8).mean(),
        )
    )
    r = now.join(rate, on="gsis_id", how="left", maintain_order="left")
    snaps = c("snap_hat").fill_null(c("snap_r8")) * c("plays")
    return r.select(
        "gsis_id",
        "game_id",
        t_ps=c("t_ps") * snaps,
        c_ps=c("k_ps") * snaps,
    )
