"""Game pace: the team's forecast volume, scaled by how much volume the opponent's defence has faced over its last 8 games, against the league."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g = past.filter(c("played")).group_by("game_id", "team", "opponent").agg(
        tt=c("team_targets").first(), tk=c("team_carries").first(), gw=c("gw").first()
    )
    recent = g.filter(c("gw") >= c("gw").max() - 60)
    league_t = recent.select(c("tt").mean()).item()
    league_k = recent.select(c("tk").mean()).item()
    faced = g.sort("gw").group_by("opponent").agg(
        ft=c("tt").tail(8).mean(), fk=c("tk").tail(8).mean()
    )
    r = now.join(faced, on="opponent", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_pace=(c("ft") / league_t - 1).fill_null(0) * c("team_targets_fc").fill_null(0),
        c_pace=(c("fk") / league_k - 1).fill_null(0) * c("team_carries_fc").fill_null(0),
    )
