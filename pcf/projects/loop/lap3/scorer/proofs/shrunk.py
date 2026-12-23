"""Made-up: shrunk points a target, the plain thing the opponent already has."""

import polars as pl


def credit(data):
    t = data["targets"]
    out = []
    for who, k in (("receiver_id", 60.0), ("passer_id", 200.0)):
        g = t.group_by(gsis_id=who, season="season").agg(s=pl.col("voe_outcome").sum(), n=pl.len())
        out.append(g.select("gsis_id", "season", value=pl.col("s") / (pl.col("n") + k), sd=1.6 / (pl.col("n") + k).sqrt(), w=pl.col("n")))
    return pl.concat(out).sort("w", descending=True).unique(["gsis_id", "season"], keep="first").drop("w").sort("gsis_id", "season")
