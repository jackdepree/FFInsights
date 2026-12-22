"""Candidate 2: candidate 1 plus the carry split, each back's share of the team's carries by his usual carry share times his chance to play."""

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
    r = now.join(mix, on=["team", "pos"], how="left", maintain_order="left").with_columns(
        mix=c("mix").fill_null(0.0), sh_t=c("shipped_targets") * p, ca=c("c_sh_r8").fill_null(0.0) * p
    ).with_columns(
        pos_all=c("sh_t").sum().over(["team", "game_id", "pos"]),
        c_all=(c("shipped_carries") * p).sum().over(ALL),
        ca_all=c("ca").sum().over(ALL),
    ).with_columns(w=c("mix") * c("sh_t") / c("pos_all").clip(1e-9)).with_columns(w_all=c("w").sum().over(ALL))
    return r.select(
        "gsis_id",
        "game_id",
        c_pie=c("shipped_carries") / c("c_all").clip(1) * c("team_carries_fc"),
        c_act=c("ca") / c("ca_all").clip(1e-9) * c("team_carries_fc"),
        t_pos=c("w") / c("w_all").clip(1e-9) * c("team_targets_fc"),
        t_ship=c("shipped_targets"),
        c_ship=c("shipped_carries"),
    )
