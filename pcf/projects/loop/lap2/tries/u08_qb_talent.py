"""Untouched table (qb_talent): a better-rated starter means more receiving yards than forecast.

This week's starter (pregame qb_id): the quarterback expert's next-game expected points a dropback after his last
earlier game, minus the average of that over all earlier weeks.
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


DIRECTION = {"u_qb_talent": 1}


def columns(data):
    q = data["qb_talent"].select(qb_id="gsis_id", gw="gw", v="next_game_epa_per_dropback").drop_nulls()
    avg = earlier_avg(q.with_columns(all=pl.lit(1)), "v", by="all")
    rows = data["rows"].select(*K, "gw", "team").join(data["pregame"].select("game_id", "team", "qb_id"), on=["game_id", "team"], how="left")
    j = before(rows.with_columns(all=pl.lit(1)), q, by="qb_id", tol=None)
    j = before(j, avg, by="all", tol=None)
    return done(data, j.with_columns(u_qb_talent=c("v") - c("avg")), ["u_qb_talent"])
