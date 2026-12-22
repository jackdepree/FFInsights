"""Defence form: the share of offence targets and carries this defence gave this position over its last 3 games, against its last 8, times the team's forecast."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g = past.filter(c("played")).group_by("game_id", "team", "opponent", "pos").agg(
        t=c("targets").sum(), k=c("carries").sum(),
        tt=c("team_targets").first(), tk=c("team_carries").first(), gw=c("gw").first(),
    ).filter(c("tt") > 0)
    g = g.with_columns(st=c("t") / c("tt"), sk=c("k") / c("tk").clip(1))
    allowed = g.sort("gw").group_by("opponent", "pos").agg(
        st3=c("st").tail(3).mean(), st8=c("st").tail(8).mean(),
        sk3=c("sk").tail(3).mean(), sk8=c("sk").tail(8).mean(),
    )
    r = now.join(allowed, on=["opponent", "pos"], how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_form=(c("st3") - c("st8")).fill_null(0) * c("team_targets_fc").fill_null(0),
        c_form=(c("sk3") - c("sk8")).fill_null(0) * c("team_carries_fc").fill_null(0),
    )
