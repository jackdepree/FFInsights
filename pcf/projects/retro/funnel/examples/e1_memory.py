"""Memory: his last three games' share of team targets and carries, beside the long run."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    recent = (
        past.filter(c("played"))
        .group_by("gsis_id")
        .agg(
            t3=(c("targets") / c("team_targets").clip(1)).tail(3).mean(),
            c3=(c("carries") / c("team_carries").clip(1)).tail(3).mean(),
        )
    )
    r = now.join(recent, on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_jump=(c("t3") - c("t_sh_r8")) * c("team_targets_fc"),
        c_jump=(c("c3") - c("c_sh_r8")) * c("team_carries_fc"),
    )
