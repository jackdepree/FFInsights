"""Memory: a player who changed teams keeps his career share, not the share he had with his old team."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    played = past.filter(c("played"))
    career = played.group_by("gsis_id").agg(
        t_car=(c("targets") / c("team_targets").clip(1)).mean(),
        c_car=(c("carries") / c("team_carries").clip(1)).mean(),
    )
    last_team = past.group_by("gsis_id").agg(team_last=c("team").last())
    r = now.join(career, on="gsis_id", how="left", maintain_order="left")
    r = r.join(last_team, on="gsis_id", how="left", maintain_order="left")
    moved = (c("team_last") != c("team")).fill_null(False)
    t_base = pl.when(moved).then(c("t_car")).otherwise(c("t_sh_r8")).fill_null(c("t_sh_r8"))
    c_base = pl.when(moved).then(c("c_car")).otherwise(c("c_sh_r8")).fill_null(c("c_sh_r8"))
    return r.select(
        "gsis_id", "game_id",
        t_travel=(t_base - c("t_sh_r8")) * c("team_targets_fc"),
        c_travel=(c_base - c("c_sh_r8")) * c("team_carries_fc"),
    )
