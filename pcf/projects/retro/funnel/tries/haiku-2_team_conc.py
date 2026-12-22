"""Team concentration: how much of the team's targets and carries went to its top players over its last 4 games, scaling each player's recent share."""

import polars as pl

c = pl.col
G = 4


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    s = past.filter(c("played")).with_columns(
        t_sh=(c("targets") / c("team_targets").clip(1)).fill_null(0),
        c_sh=(c("carries") / c("team_carries").clip(1)).fill_null(0),
    )
    games = s.select("team", "game_id").unique(maintain_order=True).group_by("team").agg(
        c("game_id").tail(G))
    win = games.explode("game_id")
    rows = s.join(win, on=["team", "game_id"])
    # the team's concentration: sum of squared player shares, per game, averaged over the window
    conc = (
        rows.group_by("team", "game_id")
        .agg((c("t_sh") ** 2).sum().alias("t_hhi"), (c("c_sh") ** 2).sum().alias("c_hhi"))
        .group_by("team")
        .agg(c("t_hhi").mean(), c("c_hhi").mean())
    )
    mine = rows.group_by("gsis_id", "team").agg(
        c("t_sh").mean().alias("t_sh4"), c("c_sh").mean().alias("c_sh4"))
    r = now.join(mine, on=["gsis_id", "team"], how="left", maintain_order="left").join(
        conc, on="team", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_conc_x=c("t_sh4") * c("t_hhi") * c("team_targets_fc"),
        c_conc_x=c("c_sh4") * c("c_hhi") * c("team_carries_fc"),
    )
