"""Memory: a player's share over past games, each game weighted by how many plays the team had that day."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    played = past.filter(c("played"))
    vol = (
        played.group_by("gsis_id")
        .agg(
            t_vw=((c("targets") / c("team_targets").clip(1)) * c("team_targets")).sum()
            / c("team_targets").sum().clip(1),
            c_vw=((c("carries") / c("team_carries").clip(1)) * c("team_carries")).sum()
            / c("team_carries").sum().clip(1),
        )
    )
    r = now.join(vol, on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_vol=(c("t_vw").fill_null(c("t_sh_r8")) - c("t_sh_r8")) * c("team_targets_fc"),
        c_vol=(c("c_vw").fill_null(c("c_sh_r8")) - c("c_sh_r8")) * c("team_carries_fc"),
    )
