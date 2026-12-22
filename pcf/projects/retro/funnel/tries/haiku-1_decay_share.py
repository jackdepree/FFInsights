"""Memory: an exponentially decayed share of team targets and carries over every past game."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    recent = (
        past.filter(c("played"))
        .group_by("gsis_id")
        .agg(
            t_d=(c("targets") / c("team_targets").clip(1)).ewm_mean(alpha=0.4).last(),
            c_d=(c("carries") / c("team_carries").clip(1)).ewm_mean(alpha=0.4).last(),
        )
    )
    r = now.join(recent, on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_jump=(c("t_d").fill_null(c("t_sh_r8")) - c("t_sh_r8")) * c("team_targets_fc"),
        c_jump=(c("c_d").fill_null(c("c_sh_r8")) - c("c_sh_r8")) * c("team_carries_fc"),
    )
