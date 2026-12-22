"""Why the pies work: the carry pie and the position-mix pie with no chance-to-play in them (plain shipped shares of the team-game's sum, times the team's forecast), and the team's forecast carries alone, to see what part is the team total and what part is the split."""

import polars as pl

c = pl.col
ALL = ("team", "game_id")


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g_now = now["gw"].max()
    recent = past.filter(c("played") & (c("gw") >= g_now - 8))
    team_tot = recent.group_by("team").agg(tt=c("targets").sum())
    mix = (
        recent.group_by("team", "pos").agg(tp=c("targets").sum()).join(team_tot, on="team", how="left")
        .with_columns(mix=c("tp") / c("tt").clip(1)).select("team", "pos", "mix")
    )
    r = now.join(mix, on=["team", "pos"], how="left", maintain_order="left").with_columns(mix=c("mix").fill_null(0.0))
    sc, st = c("shipped_carries"), c("shipped_targets")
    r = r.with_columns(
        sc_all=sc.sum().over(ALL), st_all=st.sum().over(ALL), st_pos=st.sum().over(["team", "game_id", "pos"])
    ).with_columns(w=c("mix") * st / c("st_pos").clip(1e-9)).with_columns(w_all=c("w").sum().over(ALL))
    return r.select(
        "gsis_id",
        "game_id",
        c_pie_np=sc / c("sc_all").clip(1) * c("team_carries_fc"),
        t_pos_np=c("w") / c("w_all").clip(1e-9) * c("team_targets_fc"),
        t_pie_np=st / c("st_all").clip(1) * c("team_targets_fc"),
        c_fc=c("team_carries_fc"),
        t_fc=c("team_targets_fc"),
    )
