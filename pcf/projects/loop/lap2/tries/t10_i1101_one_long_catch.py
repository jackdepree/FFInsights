"""I1101: recent yards that came mostly from one long catch flatter him: fewer yards next.

Over his last 4 games with snaps before this one: 1 if his longest catch was at least 30 yards and at least half
of all his receiving yards in those games, else 0.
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


DIRECTION = {"i1101_one_long": -1}


def columns(data):
    p = data["plays"].filter((c("complete_pass") == 1) & c("receiver_player_id").is_not_null())
    g = p.group_by("game_id", gsis_id=c("receiver_player_id")).agg(yds=c("receiving_yards").fill_null(0).sum(),
                                                                   top=c("receiving_yards").fill_null(0).max())
    s = data["snaps"].filter(c("offense_snaps") > 0).select("gsis_id", "game_id", "gw")
    s = s.join(g, on=K, how="left").with_columns(c("yds").fill_null(0), c("top").fill_null(0)).sort("gsis_id", "gw")
    s = s.with_columns(y4=c("yds").rolling_sum(4, min_samples=1).over("gsis_id"),
                       m4=c("top").rolling_max(4, min_samples=1).over("gsis_id"))
    h = s.select("gsis_id", "gw", flag=((c("m4") >= 30) & (c("m4") >= 0.5 * c("y4"))).cast(pl.Float64))
    j = before(data["rows"].select(*K, "gw"), h, tol=100)
    j = j.with_columns(i1101_one_long=c("flag"))
    return done(data, j, ["i1101_one_long"])
