"""Goal-line pie: the carry forecast split by each back's recent share of his team's goal-line carries, beside the plain pie."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    team_gl = past.group_by("team", "game_id").agg(tgl=c("gl_carries").sum())
    gl = (
        past.filter(c("played"))
        .join(team_gl, on=["team", "game_id"], how="left")
        .with_columns(g=c("gl_carries") / c("tgl").clip(1))
        .sort("gw")
        .group_by("gsis_id")
        .agg(g_hat=c("g").tail(8).mean())
    )
    r = now.join(gl, on="gsis_id", how="left", maintain_order="left").with_columns(
        g_hat=c("g_hat").fill_null(0.0),
        a=p,
    ).with_columns(
        gw_=c("g_hat") * c("a"),
    ).with_columns(
        t_all=(c("shipped_targets") * p).sum().over(ALL),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
        g_all=c("gw_").sum().over(ALL),
    )  # fmt: skip
    return r.select(
        "gsis_id",
        "game_id",
        t_pie=c("shipped_targets") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
        c_gl=c("gw_") / c("g_all").clip(1e-9) * c("team_carries_fc"),
    )
