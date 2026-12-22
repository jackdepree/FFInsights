"""Carry split for backs' targets: inside the backfield, a back's share of the team's back-targets follows his recent share of carries (his carry split), not his target share. Adds the difference from the target split."""

import polars as pl

c = pl.col
WEEKS = 8
K_RB = 1.0


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    g_now = now["gw"].max()
    recent = past.filter(c("played") & (c("gw") >= g_now - WEEKS))
    tt = recent.group_by("team").agg(tt=c("targets").sum())
    rbt = recent.filter(c("pos") == "RB").group_by("team").agg(rbt=c("targets").sum())
    r = now.join(tt, on="team", how="left", maintain_order="left").join(rbt, on="team", how="left", maintain_order="left")
    isrb = (c("pos") == "RB").cast(pl.Float64)
    r = r.with_columns(
        pool=(c("rbt").fill_null(0.0) / c("tt").fill_null(0.0).clip(1)) * c("team_targets_fc"),
        ts=c("shipped_targets") * p * isrb,
        ca=c("c_sh_r8").fill_null(0.0) * p * isrb,
    )
    r = r.with_columns(
        ts_n=c("ts") / c("ts").sum().over(["team", "game_id"]).clip(1e-9),
        ca_n=c("ca") / c("ca").sum().over(["team", "game_id"]).clip(1e-9),
    )
    return r.select("gsis_id", "game_id", t_rb_carry=c("pool") * (c("ca_n") - c("ts_n")))
