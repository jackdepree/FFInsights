"""Made-up example: a receiver is worth his yards a passing snap, a passer his yards a throw, both pulled to average."""

import polars as pl

c = pl.col


def credit(data):
    """One row per player and season: value (more is better), sd (how unsure)."""
    snaps = data["snaps"].filter(c("position") != "QB").group_by("gsis_id", "season").agg(n=pl.len())
    t = data["targets"]
    rec = t.group_by(gsis_id="receiver_id", season="season").agg(y=c("yards").sum())
    rec = snaps.join(rec, on=["gsis_id", "season"], how="left").with_columns(c("y").fill_null(0))
    qb = t.group_by(gsis_id="passer_id", season="season").agg(y=c("yards").sum(), n=pl.len())

    out = []
    for frame, k in ((rec, 150.0), (qb, 200.0)):
        mean = frame.group_by("season").agg(m=c("y").sum() / c("n").sum())
        f = frame.join(mean, on="season")
        out.append(f.select("gsis_id", "season", value=(c("y") + k * c("m")) / (c("n") + k), sd=9.0 / (c("n") + k).sqrt(), n="n"))
    # a player who both threw and ran routes keeps the row with more chances
    both = pl.concat(out, how="vertical_relaxed").sort(["n", "value"], descending=True)
    return both.unique(["gsis_id", "season"], keep="first").drop("n").sort("gsis_id", "season")
