"""Made-up, broken on purpose: every player gets the same credit."""

import polars as pl


def credit(data):
    g = data["targets"].group_by(gsis_id="receiver_id", season="season").len()
    return g.select("gsis_id", "season", value=pl.lit(1.0), sd=pl.lit(1.0))
