"""I1100: snaps up last game with targets not up yet: more yards next.

From games before this one, same season: how far his offensive snap share in his last game rose above the mean of
the 4 games before (0 if it fell), counted only if his target share in that last game was no higher than the mean
of those 4. All offensive snaps stand in for pass snaps (pass snaps aren't known in season).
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


DIRECTION = {"i1100_snaps_first": 1}


def columns(data):
    s = data["snaps"].filter(c("offense_snaps") > 0).select("gsis_id", "game_id", "gw", "season", "offense_pct")
    st = data["stats"].select("gsis_id", "game_id", "target_share")
    s = s.join(st, on=K, how="left").with_columns(c("target_share").fill_null(0)).sort("gsis_id", "gw")
    def prev(v):
        return c(v).shift(1).rolling_mean(4, min_samples=2).over("gsis_id", "season")
    s = s.with_columns(p=prev("offense_pct"), t=prev("target_share"))
    s = s.with_columns(x=pl.when(c("target_share") <= c("t")).then((c("offense_pct") - c("p")).clip(0)).otherwise(0.0))
    h = s.select("gsis_id", "gw", "x", last_season="season")
    j = before(data["rows"].select(*K, "gw", "season"), h, tol=10)
    j = j.with_columns(i1100_snaps_first=pl.when(c("last_season") == c("season")).then(c("x")).otherwise(0.0))
    return done(data, j, ["i1100_snaps_first"])
