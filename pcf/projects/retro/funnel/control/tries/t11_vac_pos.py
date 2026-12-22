"""Slack by position room: how far this week's available shares fall from what that position's room usually sums to (learned from the past)."""

import polars as pl

c = pl.col
T = ("team", "game_id")


def forecast(past, now):
    a = c("p_active").fill_null(1.0)
    # typical room sum, by position, from the last ~3 seasons of past rows
    q = past.filter(c("gw") >= c("gw").max() - 60).with_columns(
        ts=(c("t_sh_r8").fill_null(0) * a).sum().over(T), ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T)
    )
    typ = q.group_by("pos").agg(ts0=c("ts").mean(), ks0=c("ks").mean())
    # whole-team typical
    ty = q.select(ts0=c("ts").mean(), ks0=c("ks").mean())
    r = now.with_columns(
        ts=(c("t_sh_r8").fill_null(0) * a).sum().over(T), ks=(c("c_sh_r8").fill_null(0) * a).sum().over(T)
    )
    t0, k0 = (ty["ts0"][0], ty["ks0"][0]) if ty.height and ty["ts0"][0] is not None else (0.75, 0.9)
    rb = (c("pos") == "RB").cast(pl.Float64)
    return r.select(
        "gsis_id", "game_id",
        t_slack=(t0 - c("ts")) * c("t_sh_r8").fill_null(0) * c("team_targets_fc"),
        c_slack=(k0 - c("ks")) * c("c_sh_r8").fill_null(0) * c("team_carries_fc") * rb,
    )
