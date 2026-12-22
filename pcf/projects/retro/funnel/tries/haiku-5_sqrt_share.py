"""Square roots of shares: his last-8 games' square-rooted share of team targets and carries, averaged, then squared back to a share."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    sh = (
        past.filter(c("played") & (c("team_targets") > 0) & (c("team_carries") > 0))
        .group_by("gsis_id")
        .agg(
            t=(c("targets") / c("team_targets")).sqrt().tail(8).mean(),
            k=(c("carries") / c("team_carries")).sqrt().tail(8).mean(),
        )
    )
    r = now.join(sh, on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id",
        "game_id",
        t_sqrt=c("t") ** 2 * c("team_targets_fc"),
        c_sqrt=c("k") ** 2 * c("team_carries_fc"),
    )
