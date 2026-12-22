"""Memory: a long gap since his last game pulls his recent share toward his career share."""

import polars as pl

c = pl.col
HALF_LIFE = 6.0  # weeks; a fixed prior for how fast a memory goes stale, not tuned to the score


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    played = past.filter(c("played"))
    career = played.group_by("gsis_id").agg(
        t_car=(c("targets") / c("team_targets").clip(1)).mean(),
        c_car=(c("carries") / c("team_carries").clip(1)).mean(),
        gw_last=c("gw").max(),
    )
    r = now.join(career, on="gsis_id", how="left", maintain_order="left")
    gap = (c("gw") - c("gw_last")).fill_null(0).clip(0, None).cast(pl.Float64)
    w = (0.5 ** (gap / HALF_LIFE))  # weight on the recent share; falls with the gap
    t_s = w * c("t_sh_r8") + (1 - w) * c("t_car").fill_null(c("t_sh_r8"))
    c_s = w * c("c_sh_r8") + (1 - w) * c("c_car").fill_null(c("c_sh_r8"))
    return r.select(
        "gsis_id", "game_id",
        t_stale=(t_s - c("t_sh_r8")) * c("team_targets_fc"),
        c_stale=(c_s - c("c_sh_r8")) * c("team_carries_fc"),
    )
