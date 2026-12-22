"""Version 5b (step 5), written before its score: version 5 cut to the smallest set's pieces. The carry pie and the position-mix pie with his last-eight mean standing in where the shipped forecast is empty (2016), so those training rows look like the others, with no extra shipped column."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    g_now = now["gw"].max()
    recent = past.filter(c("played") & (c("gw") >= g_now - 8))
    team_tot = recent.group_by("team").agg(tt=c("targets").sum())
    mix = (
        recent.group_by("team", "pos")
        .agg(tp=c("targets").sum())
        .join(team_tot, on="team", how="left")
        .with_columns(mix=c("tp") / c("tt").clip(1))
        .select("team", "pos", "mix")
    )
    r = now.join(mix, on=["team", "pos"], how="left", maintain_order="left")
    st = c("shipped_targets").fill_null(c("targets_r8")).fill_null(0.0)
    sc = c("shipped_carries").fill_null(c("carries_r8")).fill_null(0.0)
    r = r.with_columns(mix=c("mix").fill_null(0.0), st=st, sc=sc, sh_t=st * p).with_columns(
        pos_all=c("sh_t").sum().over(["team", "game_id", "pos"]),
        c_all=(c("sc") * p).sum().over(ALL),
    ).with_columns(w=c("mix") * c("sh_t") / c("pos_all").clip(1e-9)).with_columns(w_all=c("w").sum().over(ALL))
    return r.select(
        "gsis_id",
        "game_id",
        c_pie=c("sc") / c("c_all").clip(1) * c("team_carries_fc"),
        t_pos=c("w") / c("w_all").clip(1e-9) * c("team_targets_fc"),
    )
