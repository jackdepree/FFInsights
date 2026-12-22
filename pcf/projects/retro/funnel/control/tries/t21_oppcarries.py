"""Opponent run and pass defense, adjusted for the offenses it faced: carries/targets allowed per game against the league, by position."""

import polars as pl

c = pl.col


def forecast(past, now):
    p = past.filter(c("played"))
    g = p.group_by("opponent", "team", "pos", "gw").agg(t=c("targets").sum(), k=c("carries").sum()).sort("gw")
    lg = g.filter(c("gw") >= c("gw").max() - 60)
    base = lg.group_by("pos").agg(bt=c("t").mean(), bk=c("k").mean())
    off = g.group_by("team", "pos").agg(ot=c("t").tail(16).mean(), ok=c("k").tail(16).mean())
    d = g.join(off, on=["team", "pos"], how="left").with_columns(
        rt=(c("t") - c("ot")), rk=(c("k") - c("ok"))
    )
    a = d.sort("gw").group_by("opponent", "pos").agg(rt=c("rt").tail(8).mean(), rk=c("rk").tail(8).mean())
    r = now.join(a, on=["opponent", "pos"], how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_opp=c("rt").fill_null(0) * c("t_sh_r8").fill_null(0),
        c_opp=c("rk").fill_null(0) * c("c_sh_r8").fill_null(0) * (c("pos") == "RB").cast(pl.Float64),
    )
