"""Game script: each team's last-8 average margin, times each position's slope of usage share on game margin, fitted on earlier games."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played")).with_columns(
        x=(c("team_score") - c("opp_score")).cast(pl.Float64),
        st=c("targets") / c("team_targets").clip(1),
        sk=c("carries") / c("team_carries").clip(1),
    )
    p = p.with_columns(mx=c("x") - c("x").mean())
    slopes = p.group_by("pos").agg(
        bt=((c("mx")) * (c("st") - c("st").mean())).sum() / (c("mx") ** 2).sum(),
        bk=((c("mx")) * (c("sk") - c("sk").mean())).sum() / (c("mx") ** 2).sum(),
    )
    games = past.filter(c("played")).group_by("game_id", "team").agg(
        m=(c("team_score") - c("opp_score")).cast(pl.Float64).first(), gw=c("gw").first()
    )
    m8 = games.sort("gw").group_by("team").agg(m8=c("m").tail(8).mean())
    r = now.join(m8, on="team", how="left", maintain_order="left")
    r = r.join(slopes, on="pos", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_script=c("bt").fill_null(0) * c("m8").fill_null(0) * c("team_targets_fc").fill_null(0),
        c_script=c("bk").fill_null(0) * c("m8").fill_null(0) * c("team_carries_fc").fill_null(0),
    )
