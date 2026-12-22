"""Carry position mix pulled toward the league: a team's last-8 carry mix by position, shrunk to the league's carry mix with 4 pseudo-games, times each player's carry share inside his position. Adds the difference from the plain carry split."""

import polars as pl

c = pl.col
WEEKS = 8
K = 4.0  # pseudo-games of league carry mix, set before scoring
POS = ["RB", "WR", "TE"]


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    g_now = now["gw"].max()
    recent = past.filter(c("played") & (c("gw") >= g_now - WEEKS) & c("pos").is_in(POS))
    tc = recent.group_by("team").agg(tc=c("carries").sum(), ng=c("game_id").n_unique())
    lg = (
        recent.group_by("pos")
        .agg(lp=c("carries").sum())
        .with_columns(lmix=c("lp") / c("lp").sum())
        .select("pos", "lmix")
    )
    raw = (
        recent.group_by("team", "pos")
        .agg(cp=c("carries").sum())
        .join(tc, on="team", how="left")
        .with_columns(raw=c("cp") / c("tc").clip(1))
        .select("team", "pos", "raw")
    )
    grid = (
        tc.select("team", "ng")
        .join(lg, how="cross")
        .join(raw, on=["team", "pos"], how="left")
        .with_columns(
            cmix=(c("ng") * c("raw").fill_null(0.0) + K * c("lmix")) / (c("ng") + K),
        )
        .select("team", "pos", "cmix")
    )
    r = now.join(grid, on=["team", "pos"], how="left", maintain_order="left")
    r = r.with_columns(cmix=c("cmix").fill_null(0.0), ca=c("c_sh_r8").fill_null(0.0) * p)
    r = r.with_columns(w=c("cmix") * c("ca") / c("ca").sum().over(["team", "game_id", "pos"]).clip(1e-9))
    r = r.with_columns(
        v_new=c("w") / c("w").sum().over(["team", "game_id"]).clip(1e-9) * c("team_carries_fc"),
        v_old=c("ca") / c("ca").sum().over(["team", "game_id"]).clip(1e-9) * c("team_carries_fc"),
    )
    return r.select("gsis_id", "game_id", c_carry_mix_shr=c("v_new") - c("v_old"))
