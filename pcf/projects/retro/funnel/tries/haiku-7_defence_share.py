"""Defence pie: the share of the offence's targets and carries this defence gave this position over its last 8 games, times the team's forecast."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g = past.filter(c("played")).group_by("game_id", "team", "opponent", "pos").agg(
        t=c("targets").sum(), k=c("carries").sum(),
        tt=c("team_targets").first(), tk=c("team_carries").first(), gw=c("gw").first(),
    ).filter(c("tt") > 0)
    g = g.with_columns(st=c("t") / c("tt"), sk=c("k") / c("tk").clip(1))
    allowed = g.sort("gw").group_by("opponent", "pos").agg(
        st=c("st").tail(8).mean(), sk=c("sk").tail(8).mean()
    )
    r = now.join(allowed, on=["opponent", "pos"], how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_def=c("st").fill_null(0) * c("team_targets_fc").fill_null(0),
        c_def=c("sk").fill_null(0) * c("team_carries_fc").fill_null(0),
    )
