"""Team tempo drift: the team's last two games' passes and runs against its last-8 mean; coordinators' plans and quarterbacks change quickly."""

import polars as pl

c = pl.col


def forecast(past, now):
    g = past.filter(c("played")).group_by("team", "gw").agg(t=c("team_targets").first(), k=c("team_carries").first()).sort("gw")
    r2 = g.group_by("team").agg(t2=c("t").tail(2).mean(), k2=c("k").tail(2).mean())
    r = now.join(r2, on="team", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_tempo=(c("t2") - c("team_targets_r")).fill_null(0) * c("t_sh_r8").fill_null(0),
        c_tempo=(c("k2") - c("team_carries_r")).fill_null(0) * c("c_sh_r8").fill_null(0) * (c("pos") == "RB").cast(pl.Float64),
    )
