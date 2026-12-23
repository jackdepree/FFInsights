"""I1105: when pressure is expected, short-route receivers gain yards and deep ones lose them.

The line expert's pressure forecast for this game, minus its average over earlier weeks, times how much shorter
than his position's average his targets are thrown (position's earlier mean air yards minus his own over his last
16 games, per 10 yards). 0 without either (the line ratings start in 2018).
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


DIRECTION = {"i1105_pressure_short": 1}


def columns(data):
    lr = data["line_ratings"].select("game_id", "team", "gw", p="pressure_next_game").drop_nulls()
    lavg = earlier_avg(lr.with_columns(all=pl.lit(1)), "p", by="all")
    p = data["plays"].filter((c("pass_attempt") == 1) & c("receiver_player_id").is_not_null() & c("air_yards").is_not_null())
    g = p.group_by("game_id", gsis_id=c("receiver_player_id")).agg(air=c("air_yards").sum(), n=pl.len(),
                                                                   gw=(c("season") * 100 + c("week")).first())
    pos = data["rows"].select(*K, "position")
    pa = g.join(pos, on=K, how="inner").group_by("position", "gw").agg(a=c("air").sum(), n=c("n").sum()).sort("position", "gw")
    pa = pa.with_columns(pavg=c("a").cum_sum().over("position") / c("n").cum_sum().over("position")).select("position", "gw", "pavg")
    g = g.sort("gsis_id", "gw").with_columns(a16=c("air").rolling_sum(16, min_samples=1).over("gsis_id"),
                                             n16=c("n").rolling_sum(16, min_samples=1).over("gsis_id"))
    h = g.select("gsis_id", "gw", "a16", "n16")
    rows = data["rows"].select(*K, "gw", "team", "position").with_columns(all=pl.lit(1))
    j = rows.join(lr.select("game_id", "team", "p"), on=["game_id", "team"], how="left")
    j = before(j, lavg, by="all", tol=None)
    j = before(j, pa, by="position", tol=None)
    j = before(j, h)
    j = j.with_columns(short=(c("pavg") - (c("a16") + 20 * c("pavg")) / (c("n16") + 20)) / 10)
    j = j.with_columns(i1105_pressure_short=(c("p") - c("avg")) * c("short"))
    return done(data, j, ["i1105_pressure_short"])
