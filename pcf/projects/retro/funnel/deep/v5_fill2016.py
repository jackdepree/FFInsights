"""Version 5 (step 5), written before its score. The shipped forecast is empty in 2016, so the plain pie and position-mix columns are all 0 in 2016, a fifth of the line's training rows, and the play discount only repairs that. Here the pies use his last-eight mean (targets or carries) where the shipped forecast is empty, so those rows look like the others: plain pie, carry split and position mix, with no extra shipped column."""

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
    r = r.with_columns(
        mix=c("mix").fill_null(0.0),
        st=st,
        sc=sc,
        sh_t=st * p,
        ca=c("c_sh_r8").fill_null(0.0) * p,
    ).with_columns(
        pos_all=c("sh_t").sum().over(["team", "game_id", "pos"]),
        t_all=c("sh_t").sum().over(ALL),
        c_all=(c("sc") * p).sum().over(ALL),
        ca_all=c("ca").sum().over(ALL),
    ).with_columns(w=c("mix") * c("sh_t") / c("pos_all").clip(1e-9)).with_columns(w_all=c("w").sum().over(ALL))
    return r.select(
        "gsis_id",
        "game_id",
        t_pie=c("st") / c("t_all").clip(1) * c("team_targets_fc"),
        c_pie=c("sc") / c("c_all").clip(1) * c("team_carries_fc"),
        c_act=c("ca") / c("ca_all").clip(1e-9) * c("team_carries_fc"),
        t_pos=c("w") / c("w_all").clip(1e-9) * c("team_targets_fc"),
    )
