"""Made-up, broken on purpose: a row for a season it wasn't handed."""

import polars as pl


def credit(data):
    g = data["targets"].group_by(gsis_id="receiver_id", season="season").agg(v=pl.col("epa").mean())
    return g.select("gsis_id", season=pl.col("season") + 1, value="v", sd=pl.lit(1.0))
