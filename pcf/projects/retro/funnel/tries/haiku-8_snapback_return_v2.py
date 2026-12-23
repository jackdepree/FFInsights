"""Snapback (v2): a position-mate who missed his team's last game (not played, one definition in every season) and is likely back now takes back the share the players around him picked up while he was out (the learned bump, reversed)."""

import polars as pl

c = pl.col
ROOM = ("team", "game_id", "pos")
K = 10.0


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    ins = past.with_columns(out=(~c("played")).cast(pl.Float64))
    ins = ins.with_columns(mates_out=c("out").sum().over(ROOM) - c("out"))
    p = ins.filter(c("played") & (c("team_targets") > 0) & (c("team_carries") > 0)).with_columns(
        ts=c("targets") / c("team_targets").clip(1),
        cs=c("carries") / c("team_carries").clip(1),
        hit=(c("mates_out") > 0).cast(pl.Float64),
    )
    a = p.group_by("gsis_id").agg(
        n=pl.len(), n_hit=c("hit").sum(),
        t_hit=(c("ts") * c("hit")).sum(), t_all=c("ts").sum(),
        c_hit=(c("cs") * c("hit")).sum(), c_all=c("cs").sum(),
    )
    n_not = (c("n") - c("n_hit")).clip(1.0)
    k = c("n_hit") / (c("n_hit") + K)
    a = a.with_columns(
        t_b=pl.when(c("n_hit") >= 3).then(k * (c("t_hit") / c("n_hit").clip(1.0) - (c("t_all") - c("t_hit")) / n_not)).otherwise(0.0),
        c_b=pl.when(c("n_hit") >= 3).then(k * (c("c_hit") / c("n_hit").clip(1.0) - (c("c_all") - c("c_hit")) / n_not)).otherwise(0.0),
    )
    # who missed his team's most recent game in the past
    last = past.sort("gw").group_by("gsis_id").agg(
        last_out=(~c("played")).cast(pl.Float64).last().fill_null(0.0)
    )
    nw = now.join(last, on="gsis_id", how="left", maintain_order="left").with_columns(
        back=((c("last_out").fill_null(0.0) > 0) & (c("p_active").fill_null(0.0) >= 0.5)).cast(pl.Float64)
    )
    nw = nw.with_columns(n_back=c("back").sum().over(ROOM) - c("back"))
    r = nw.join(a.select("gsis_id", "t_b", "c_b"), on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_snapback=-c("t_b").fill_null(0.0) * c("n_back") * c("team_targets_fc"),
        c_snapback=-c("c_b").fill_null(0.0) * c("n_back") * c("team_carries_fc"),
    )
