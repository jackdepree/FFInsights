"""Game script: teams' recent point margins say who leads; leaders run more and trailers throw more."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g = (
        past.filter(c("played"))
        .group_by("team", "gw")
        .agg(m=(c("team_score") - c("opp_score")).first())
        .sort("gw")
        .group_by("team")
        .agg(m=c("m").tail(10).mean(), n=c("m").tail(10).len())
        .with_columns(m=c("m") * c("n") / (c("n") + 4))
    )
    mt = g.rename({"m": "m_t"}).select("team", "m_t")
    mo = g.rename({"m": "m_o", "team": "opponent"}).select("opponent", "m_o")
    r = now.join(mt, on="team", how="left", maintain_order="left").join(mo, on="opponent", how="left", maintain_order="left")
    exp = (c("m_t").fill_null(0) - c("m_o").fill_null(0)) / 2 + c("home").cast(pl.Float64) * 1.5
    return r.select(
        "gsis_id", "game_id",
        t_script=exp * c("shipped_targets").fill_null(0),
        c_script=exp * c("shipped_carries").fill_null(0),
    )
