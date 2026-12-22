"""Position room: each team's share of its last 6 games' targets and carries that went to each position, spread across the players at that position."""

import polars as pl

c = pl.col
G = 6


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    s = past.filter(c("played"))
    games = s.select("team", "game_id").unique(maintain_order=True).group_by("team").agg(
        c("game_id").tail(G))
    win = games.explode("game_id")
    rows = s.join(win, on=["team", "game_id"])
    tot = (
        rows.select("team", "game_id", "team_targets", "team_carries")
        .unique(["team", "game_id"])
        .group_by("team")
        .agg(c("team_targets").sum().alias("tt"), c("team_carries").sum().alias("tc"))
    )
    pos = rows.group_by("team", "pos").agg(
        c("targets").sum().alias("pt"), c("carries").sum().alias("pc"))
    mix = pos.join(tot, on="team").with_columns(
        t_mix=c("pt") / c("tt").clip(1),
        c_mix=c("pc") / c("tc").clip(1),
    ).select("team", "pos", "t_mix", "c_mix")
    n = now.group_by("team", "pos").agg(pl.len().alias("n"))
    r = now.join(n, on=["team", "pos"], how="left", maintain_order="left").join(
        mix, on=["team", "pos"], how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_room=c("t_mix") * c("team_targets_fc") / c("n"),
        c_room=c("c_mix") * c("team_carries_fc") / c("n"),
    )
