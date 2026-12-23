"""Made-up: yards a target against man coverage, so the gate must flag it off the old seasons."""

import polars as pl


def credit(data):
    t = data["targets"]
    out = []
    for who, k in (("receiver_id", 60.0), ("passer_id", 200.0)):
        g = t.group_by(gsis_id=who, season="season").agg(
            s=pl.col("yards").filter(pl.col("man") == 1).sum(), m=(pl.col("man") == 1).sum(), y=pl.col("yards").sum(), n=pl.len())
        g = g.with_columns(value=(pl.col("s") + k * pl.col("y") / pl.col("n")) / (pl.col("m") + k))
        out.append(g.select("gsis_id", "season", "value", sd=9.0 / (pl.col("m") + k).sqrt(), w=pl.col("n")))
    return pl.concat(out).sort("w", descending=True).unique(["gsis_id", "season"], keep="first").drop("w").sort("gsis_id", "season")
