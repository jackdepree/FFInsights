"""Goal-line exposure: the defence's last-8 rate of inside-the-20 targets and inside-the-5 carries, against the league, times the player's share of his team's usage."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g = past.group_by("game_id", "team", "opponent").agg(
        rt=c("rz_targets").sum(), gl=c("gl_carries").sum(), rk=c("rz_carries").sum(),
        tt=c("team_targets").first(), tk=c("team_carries").first(), gw=c("gw").first(),
    ).filter((c("tt") > 0) & (c("tk") > 0))
    g = g.with_columns(frt=c("rt") / c("tt"), fgl=c("gl") / c("tk"))
    recent = g.filter(c("gw") >= c("gw").max() - 60)
    league_rt = recent.select(c("frt").mean()).item()
    league_gl = recent.select(c("fgl").mean()).item()
    faced = g.sort("gw").group_by("opponent").agg(
        art=c("frt").tail(8).mean(), agl=c("fgl").tail(8).mean()
    )
    r = now.join(faced, on="opponent", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_rz=(c("art") - league_rt).fill_null(0) * c("team_targets_fc").fill_null(0) * c("t_sh_r8").fill_null(0),
        c_gl=(c("agl") - league_gl).fill_null(0) * c("team_carries_fc").fill_null(0) * c("c_sh_r8").fill_null(0),
    )
