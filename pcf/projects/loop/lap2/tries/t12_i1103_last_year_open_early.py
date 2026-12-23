"""I1103: last season's Next Gen separation adds to this season's early yards. Running backs are left at 0.

Weeks 1 to 6 only: last season's separation (ngs_season) minus the average of that season's receivers at his
position. 0 from week 7 on, and without a season total.
"""

import numpy as np
import polars as pl

c = pl.col
K = ["gsis_id", "game_id"]


def before(rows, hist, by="gsis_id", tol=200):
    """Each row gets hist's latest entry from a strictly earlier week (tol: oldest allowed, in gw; 200 is about two seasons back at most)."""
    by = [by] if isinstance(by, str) else by
    return rows.sort("gw").join_asof(hist.sort("gw"), on="gw", by=by, strategy="backward",
                                     allow_exact_matches=False, tolerance=tol, check_sortedness=False)


def earlier_avg(t, value, by="position", name="avg"):
    """Average of `value` by group over all weeks up to and including each week (join with before(), so strictly earlier)."""
    w = t.filter(c(value).is_not_null()).group_by(by, "gw").agg(s=c(value).sum(), n=pl.len()).sort(by, "gw")
    return w.with_columns((c("s").cum_sum().over(by) / c("n").cum_sum().over(by)).alias(name)).select(by, "gw", name)


def roll(t, value, n, name, by="gsis_id"):
    """Mean of his last n entries including this one (join with before())."""
    return t.sort(by, "gw").with_columns(c(value).rolling_mean(n, min_samples=1).over(by).alias(name))


def done(data, x, cols):
    """One row per player-game, 0 where there is nothing."""
    out = data["rows"].select(K).join(x.select(*K, *cols), on=K, how="left")
    return out.with_columns(c(v).fill_null(0.0).fill_nan(0.0) for v in cols)


def ngs_rec(data):
    """Next Gen receiving rows (games with five targets), with his position."""
    n = data["ngs"].filter(c("ngs_rec_targets").is_not_null())
    return n.join(data["rows"].select(*K, "position"), on=K, how="inner")


DIRECTION = {"i1103_early_open": 1}


def columns(data):
    ng = data["ngs_season"].select("gsis_id", "season", sep="avg_separation").drop_nulls()
    pos = data["roster"].select("gsis_id", "season", "position").unique(["gsis_id", "season"], keep="last", maintain_order=True)
    ng = ng.join(pos, on=["gsis_id", "season"], how="inner")
    ng = ng.select("gsis_id", season=c("season") + 1, d=c("sep") - c("sep").mean().over("season", "position"))
    j = data["rows"].select(*K, "season", "week", "position").join(ng, on=["gsis_id", "season"], how="left")
    j = j.with_columns(i1103_early_open=pl.when((c("week") <= 6) & (c("position") != "RB")).then(c("d")).otherwise(0.0))
    return done(data, j, ["i1103_early_open"])
