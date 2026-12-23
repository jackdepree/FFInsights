"""H301: a defense that usually lines up close (small cushion) gives up more yards than forecast.

Claim: when defenders play short the QB goes deep for a huge gain (read as cushion: how close they line up).
The column is the next opponent's usual cushion: the mean Next Gen cushion of the WR and TE it faced, over its
last 8 games before this one, minus the league's average over the last 21 weeks of play. It is the defense's number, so
every receiver in the game gets it, backs too (their own cushion is never read).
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


DIRECTION = {"h301_opp_cushion": -1}


def columns(data):
    n = ngs_rec(data).filter(c("position") != "RB").select(*K, "gw", cush="ngs_rec_avg_cushion").drop_nulls()
    n = n.join(data["rows"].select(*K, "opponent"), on=K, how="left")
    g = n.group_by(team=c("opponent"), gw=c("gw")).agg(cush=c("cush").mean())
    avg = g.group_by("gw").agg(w=c("cush").mean()).sort("gw").with_columns(avg=c("w").rolling_mean(21, min_samples=1), all=pl.lit(1)).select("all", "gw", "avg")
    d = roll(g, "cush", 8, "usual", by="team").select("team", "gw", "usual")
    rows = data["rows"].select(*K, "gw", "opponent").rename({"opponent": "team"}).with_columns(all=pl.lit(1))
    j = before(rows, d, by="team")
    j = before(j, avg, by="all", tol=None)
    j = j.with_columns(h301_opp_cushion=c("usual") - c("avg"))
    return done(data, j, ["h301_opp_cushion"])
