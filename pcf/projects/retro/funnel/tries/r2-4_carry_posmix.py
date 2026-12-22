"""Carry position mix: a team's last-8 carries by position (backs, receivers, tight ends) times each player's carry share inside his position. Adds the difference from the plain carry split."""

import polars as pl

c = pl.col
WEEKS = 8
POS = ["RB", "WR", "TE"]


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    g_now = now["gw"].max()
    recent = past.filter(c("played") & (c("gw") >= g_now - WEEKS) & c("pos").is_in(POS))
    tc = recent.group_by("team").agg(tc=c("carries").sum())
    mix = (
        recent.group_by("team", "pos")
        .agg(cp=c("carries").sum())
        .join(tc, on="team", how="left")
        .with_columns(cmix=c("cp") / c("tc").clip(1))
        .select("team", "pos", "cmix")
    )
    r = now.join(mix, on=["team", "pos"], how="left", maintain_order="left")
    r = r.with_columns(cmix=c("cmix").fill_null(0.0), ca=c("c_sh_r8").fill_null(0.0) * p)
    r = r.with_columns(w=c("cmix") * c("ca") / c("ca").sum().over(["team", "game_id", "pos"]).clip(1e-9))
    r = r.with_columns(
        v_new=c("w") / c("w").sum().over(["team", "game_id"]).clip(1e-9) * c("team_carries_fc"),
        v_old=c("ca") / c("ca").sum().over(["team", "game_id"]).clip(1e-9) * c("team_carries_fc"),
    )
    return r.select("gsis_id", "game_id", c_carry_mix=c("v_new") - c("v_old"))
