"""Own pace: a team's offensive snaps over its last 3 games against its last 8, applied to its targets and carries."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    tg = past.group_by("gw", "team", "game_id").agg(sn=c("team_snaps").first()).sort("team", "gw")
    pace = tg.group_by("team").agg(l8=c("sn").tail(8).mean(), l3=c("sn").tail(3).mean()).with_columns(
        p=c("l3") / c("l8").clip(1))
    r = now.join(pace.select("team", "p"), on="team", how="left", maintain_order="left")
    f = c("p").fill_null(1.0) - 1
    return r.select(
        "gsis_id", "game_id",
        t_pace=c("t_sh_r8").fill_null(0) * c("team_targets_fc") * f,
        c_pace=c("c_sh_r8").fill_null(0) * c("team_carries_fc") * f,
    )
