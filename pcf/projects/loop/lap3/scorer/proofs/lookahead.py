"""Made-up, broken on purpose: a player's season credit leans on his next season."""

import polars as pl


def credit(data):
    t = data["targets"]
    g = t.group_by(gsis_id="receiver_id", season="season").agg(v=pl.col("epa").mean())
    nxt = g.select("gsis_id", season=pl.col("season") - 1, nxt="v")
    j = g.join(nxt, on=["gsis_id", "season"], how="left")
    return j.select("gsis_id", "season", value=pl.col("v") + pl.col("nxt").fill_null(0), sd=pl.lit(1.0))
