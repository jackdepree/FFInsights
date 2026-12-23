"""I1104: a receiver defenders usually play far off gains no more yards than forecast, or fewer. Running backs are left at 0.

His mean Next Gen cushion over his last 8 such games before this one, minus his position's average over the last 21 weeks;
0 without any. The claim says more catches and flat yards; the yards test declares fewer, as H301's twin.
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


DIRECTION = {"i1104_own_cushion": -1}


def columns(data):
    n = ngs_rec(data).filter(c("position") != "RB").select(*K, "gw", "position", cush="ngs_rec_avg_cushion").drop_nulls()
    avg = n.group_by("position", "gw").agg(w=c("cush").mean()).sort("position", "gw")
    avg = avg.with_columns(avg=c("w").rolling_mean(21, min_samples=1).over("position")).select("position", "gw", "avg")
    h = roll(n, "cush", 8, "c8").select("gsis_id", "gw", "c8")
    j = before(before(data["rows"].select(*K, "gw", "position"), h), avg, by="position", tol=None)
    j = j.with_columns(i1104_own_cushion=pl.when(c("position") == "RB").then(0.0).otherwise(c("c8") - c("avg")))
    return done(data, j, ["i1104_own_cushion"])
