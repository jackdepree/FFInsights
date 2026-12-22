"""Script odds: a back's carry share when his team led versus trailed, weighted by how often his team has won its last 8 games, against his overall share."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played")).with_columns(
        sk=c("carries") / c("team_carries").clip(1),
        lead=(c("team_score") > c("opp_score")),
    )
    own = p.group_by("gsis_id").agg(
        sa=c("sk").mean(),
        sl=pl.when(c("lead")).then(c("sk")).otherwise(None).mean(),
        st_=pl.when(~c("lead")).then(c("sk")).otherwise(None).mean(),
    )
    games = p.group_by("game_id", "team").agg(
        w=c("lead").cast(pl.Float64).first(), gw=c("gw").first()
    )
    wp = games.sort("gw").group_by("team").agg(p_lead=c("w").tail(8).mean())
    own = own.with_columns(
        sl=c("sl").fill_null(c("sa")), st_=c("st_").fill_null(c("sa"))
    )
    r = now.join(own, on="gsis_id", how="left", maintain_order="left")
    r = r.join(wp, on="team", how="left", maintain_order="left")
    pl_ = c("p_lead").fill_null(0.5)
    return r.select(
        "gsis_id", "game_id",
        c_lead=((pl_ * c("sl") + (1 - pl_) * c("st_") - c("sa")).fill_null(0)
                * c("team_carries_fc").fill_null(0)),
    )
