"""Carries nobody listed takes: the team's last 8 games' share of carries not taken by its RB/WR/TE (quarterback runs, trick plays); backs get fewer when it is high."""

import polars as pl

c = pl.col


def forecast(past, now):
    g = past.filter(c("played")).group_by("team", "gw").agg(tk=c("team_carries").first(), sk=c("carries").sum(), tt=c("team_targets").first(), st=c("targets").sum()).sort("gw")
    u = g.with_columns(uk=1 - c("sk") / c("tk").clip(1), ut=1 - c("st") / c("tt").clip(1)).group_by("team").agg(uk=c("uk").tail(8).mean(), ut=c("ut").tail(8).mean())
    r = now.join(u, on="team", how="left", maintain_order="left")
    rb = (c("pos") == "RB").cast(pl.Float64)
    return r.select("gsis_id", "game_id", c_unc=c("uk").fill_null(0) * c("shipped_carries").fill_null(0) * rb, t_unc=c("ut").fill_null(0) * c("shipped_targets").fill_null(0))
