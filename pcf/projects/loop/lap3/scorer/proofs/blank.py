"""Made-up, broken on purpose: no credit at all."""

import polars as pl


def credit(data):
    g = data["targets"].group_by(gsis_id="receiver_id", season="season").len()
    return g.select("gsis_id", "season", value=pl.lit(None, dtype=pl.Float64), sd=pl.lit(1.0))
