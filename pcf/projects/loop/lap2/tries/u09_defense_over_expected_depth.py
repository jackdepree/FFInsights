"""Untouched table (pressure): a defense that has let throws go deeper than the situation predicts gives more yards.

Per defense, over its last 8 games before this one: mean of actual air yards minus the pressure table's expected
air yards, on its targeted throws (2017 on).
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


DIRECTION = {"u_def_depth_over": 1}


def columns(data):
    p = data["plays"].filter((c("pass_attempt") == 1) & c("air_yards").is_not_null() & c("receiver_player_id").is_not_null()).select(
        "game_id", "play_id", "defteam", "air_yards", gw=c("season") * 100 + c("week"))
    p = p.join(data["pressure"].select("game_id", "play_id", "air_yards_exp"), on=["game_id", "play_id"], how="inner")
    g = p.group_by(team=c("defteam"), gw=c("gw")).agg(v=(c("air_yards") - c("air_yards_exp")).mean())
    d = roll(g, "v", 8, "v8", by="team").select("team", "gw", "v8")
    rows = data["rows"].select(*K, "gw", team="opponent")
    j = before(rows, d, by="team")
    return done(data, j.with_columns(u_def_depth_over=c("v8")), ["u_def_depth_over"])
