"""Untouched table (roster): older receivers gain fewer yards than forecast.

Age in years at the season's September 1, from the roster's birth date; 0 distance when unknown. Written as years
above his position's mean age in that week's rows.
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


DIRECTION = {"u_age_over_position": -1}


def columns(data):
    r = data["roster"].select("gsis_id", "game_id", "birth_date").unique(["gsis_id", "game_id"], keep="last", maintain_order=True)
    j = data["rows"].select(*K, "season", "gw", "position").join(r, on=K, how="left")
    born = c("birth_date").cast(pl.Date)
    age = (pl.date(c("season"), 9, 1) - born).dt.total_days() / 365.25
    j = j.with_columns(age=age)
    j = j.with_columns(u_age_over_position=c("age") - c("age").mean().over("gw", "position"))
    return done(data, j, ["u_age_over_position"])
