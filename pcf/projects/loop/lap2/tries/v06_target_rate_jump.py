"""Own idea: more targets a snap in his last 2 games than in the 8 before: more yards than forecast.

Targets per offensive snap over his last 2 games minus the same over the 8 before them, from games before this one;
0 with fewer than 40 snaps in the earlier 8 or 10 in the last 2.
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


DIRECTION = {"v_rate_jump": 1}


def columns(data):
    s = data["snaps"].filter(c("offense_snaps") > 0).select("gsis_id", "game_id", "gw", "offense_snaps")
    s = s.join(data["stats"].select("gsis_id", "game_id", "targets"), on=K, how="left").with_columns(c("targets").fill_null(0)).sort("gsis_id", "gw")
    def tot(v, n, shift=0):
        return c(v).shift(shift).rolling_sum(n, min_samples=1).over("gsis_id")
    s = s.with_columns(t2=tot("targets", 2), n2=tot("offense_snaps", 2), t8=tot("targets", 8, 2), n8=tot("offense_snaps", 8, 2))
    h = s.select("gsis_id", "gw", v=pl.when((c("n8") >= 40) & (c("n2") >= 10)).then(c("t2") / c("n2") - c("t8") / c("n8")).otherwise(0.0))
    j = before(data["rows"].select(*K, "gw"), h, tol=100)
    return done(data, j.with_columns(v_rate_jump=c("v")), ["v_rate_jump"])
