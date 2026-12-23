"""Own idea: a man on a new team gets less than forecast while he learns it.

1 while he has played fewer than 4 games for this week's team, having played for another before; else 0.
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


DIRECTION = {"v_new_team": -1}


def columns(data):
    ro = data["roster"].select("gsis_id", "game_id", "team").unique(["gsis_id", "game_id"], keep="last", maintain_order=True)
    s = data["snaps"].filter(c("offense_snaps") > 0).select("gsis_id", "game_id", "gw").join(ro, on=K, how="inner").sort("gsis_id", "gw")
    s = s.with_columns(new=(c("team") != c("team").shift(1).over("gsis_id")).fill_null(True))
    s = s.with_columns(stint=c("new").cast(pl.Int32).cum_sum().over("gsis_id"))
    s = s.with_columns(k=pl.int_range(1, pl.len() + 1).over("gsis_id", "stint"))
    h = s.select("gsis_id", "gw", "stint", "k", last_team="team")
    j = before(data["rows"].select(*K, "gw", "team"), h, tol=None)
    fresh = pl.when(c("last_team").is_null()).then(False).when(c("last_team") != c("team")).then(True).otherwise((c("stint") > 1) & (c("k") < 4))
    return done(data, j.with_columns(v_new_team=fresh.cast(pl.Float64)), ["v_new_team"])
