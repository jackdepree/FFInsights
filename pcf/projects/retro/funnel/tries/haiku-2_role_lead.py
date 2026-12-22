"""Team room rank: each player's rank in his team's room by target and carry share over his last 4 games, as 1/rank (1 = the team's lead)."""

import polars as pl

c = pl.col
N = 4


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    s = past.filter(c("played")).with_columns(
        t_sh=(c("targets") / c("team_targets").clip(1)).fill_null(0),
        c_sh=(c("carries") / c("team_carries").clip(1)).fill_null(0),
    )
    recent = s.group_by("gsis_id", maintain_order=True).agg(
        c("team").last(),
        c("t_sh").tail(N).mean().alias("t4"),
        c("c_sh").tail(N).mean().alias("c4"),
    )
    ranks = recent.with_columns(
        t_lead=1 / c("t4").rank("ordinal", descending=True).over("team"),
        c_lead=1 / c("c4").rank("ordinal", descending=True).over("team"),
    ).select("gsis_id", "team", "t_lead", "c_lead")
    r = now.join(ranks, on=["gsis_id", "team"], how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", "t_lead", "c_lead")
