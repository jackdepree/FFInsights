"""Own idea: the yards his recent targets were worth exceed what he gained: more yards next.

Over his last 8 games with a target before this one: the mean per game of each target's completion chance times
(air yards + expected yards after catch), minus the mean per game of the receiving yards he got on them.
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


DIRECTION = {"v_expected_minus_got": 1}


def columns(data):
    p = data["plays"].filter((c("pass_attempt") == 1) & c("receiver_player_id").is_not_null()
                             & c("cp").is_not_null() & c("air_yards").is_not_null() & c("xyac_mean_yardage").is_not_null())
    g = p.group_by("game_id", gsis_id=c("receiver_player_id")).agg(
        ex=(c("cp") * (c("air_yards") + c("xyac_mean_yardage"))).sum(), got=c("receiving_yards").fill_null(0).sum(),
        gw=(c("season") * 100 + c("week")).first())
    g = g.with_columns(d=c("ex") - c("got"))
    h = roll(g, "d", 8, "v").select("gsis_id", "gw", "v")
    j = before(data["rows"].select(*K, "gw"), h)
    return done(data, j.with_columns(v_expected_minus_got=c("v")), ["v_expected_minus_got"])
