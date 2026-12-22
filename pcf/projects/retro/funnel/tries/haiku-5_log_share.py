"""Logs of shares: his last-8 games' log of (share of team targets and carries + 0.02), averaged, then turned back into a share."""

import polars as pl

c = pl.col
FLOOR = 0.02


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    sh = (
        past.filter(c("played") & (c("team_targets") > 0) & (c("team_carries") > 0))
        .group_by("gsis_id")
        .agg(
            t=((c("targets") / c("team_targets")) + FLOOR).log().tail(8).mean(),
            k=((c("carries") / c("team_carries")) + FLOOR).log().tail(8).mean(),
        )
    )
    r = now.join(sh, on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id",
        "game_id",
        t_logsh=(c("t").exp() - FLOOR) * c("team_targets_fc"),
        c_logsh=(c("k").exp() - FLOOR) * c("team_carries_fc"),
    )
