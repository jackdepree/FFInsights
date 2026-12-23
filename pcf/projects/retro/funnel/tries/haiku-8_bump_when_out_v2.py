"""Learned absence bump (v2): each player's target and carry share in past games when a position-mate was out (not played, one definition in every season), minus his share otherwise, shrunk, times the expected mates out now."""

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
        n=pl.len(),
        n_hit=c("hit").sum(),
        t_hit=(c("ts") * c("hit")).sum(),
        t_all=c("ts").sum(),
        c_hit=(c("cs") * c("hit")).sum(),
        c_all=c("cs").sum(),
    )
    n_not = (c("n") - c("n_hit")).clip(1.0)
    k = c("n_hit") / (c("n_hit") + K)
    a = a.with_columns(
        t_b=pl.when(c("n_hit") >= 3).then(
            k * (c("t_hit") / c("n_hit").clip(1.0) - (c("t_all") - c("t_hit")) / n_not)
        ).otherwise(0.0),
        c_b=pl.when(c("n_hit") >= 3).then(
            k * (c("c_hit") / c("n_hit").clip(1.0) - (c("c_all") - c("c_hit")) / n_not)
        ).otherwise(0.0),
    )
    nw = now.with_columns(xo=(1 - c("p_active").fill_null(1.0)).clip(0.0, 1.0))
    nw = nw.with_columns(mo=c("xo").sum().over(ROOM) - c("xo"))
    r = nw.join(a.select("gsis_id", "t_b", "c_b"), on="gsis_id", how="left", maintain_order="left")
    return r.select(
        "gsis_id", "game_id",
        t_absence=c("t_b").fill_null(0.0) * c("mo") * c("team_targets_fc"),
        c_absence=c("c_b").fill_null(0.0) * c("mo") * c("team_carries_fc"),
    )
