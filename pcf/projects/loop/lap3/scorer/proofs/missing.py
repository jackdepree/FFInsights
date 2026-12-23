"""Made-up, broken on purpose: credit only for the busiest receivers."""

import polars as pl


def credit(data):
    g = data["targets"].group_by(gsis_id="receiver_id", season="season").agg(n=pl.len(), v=pl.col("epa").mean())
    return g.filter(pl.col("n") >= 110).select("gsis_id", "season", value="v", sd=pl.lit(1.0))
