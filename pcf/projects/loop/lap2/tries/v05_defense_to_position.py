"""Own idea (the twin of lap 1's H292): a defense that has given his position many yards gives him more.

Receiving yards the opponent allowed to his position per game over its last 8 games before this one, minus the
league's average for that position over the last 21 weeks.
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


DIRECTION = {"v_def_to_position": 1}


def columns(data):
    st = data["stats"].select("gsis_id", "game_id", "gw", "receiving_yards").filter(c("receiving_yards").is_not_null())
    ro = data["roster"].select("gsis_id", "game_id", "team", "position").unique(["gsis_id", "game_id"], keep="last", maintain_order=True)
    sc = data["schedule"].select("game_id", "home_team", "away_team")
    pos = ro.join(sc, on="game_id").with_columns(opponent=pl.when(c("team") == c("home_team")).then(c("away_team")).otherwise(c("home_team")))
    pos = pos.with_columns(position=pl.when(c("position") == "FB").then(pl.lit("RB")).otherwise(c("position")))
    g = st.join(pos.filter(c("position").is_in(["WR", "TE", "RB"])), on=K, how="inner").group_by(team=c("opponent"), position=c("position"), gw=c("gw")).agg(y=c("receiving_yards").sum())
    lg = g.group_by("position", "gw").agg(w=c("y").mean()).sort("position", "gw")
    lg = lg.with_columns(avg=c("w").rolling_mean(21, min_samples=1).over("position")).select("position", "gw", "avg")
    d = roll(g.with_columns(key=c("team") + "|" + c("position")), "y", 8, "v", by="key").select("key", "gw", "v")
    rows = data["rows"].select(*K, "gw", "position", "opponent").with_columns(key=c("opponent") + "|" + c("position"))
    j = before(rows, d, by="key")
    j = before(j, lg, by="position", tol=None)
    return done(data, j.with_columns(v_def_to_position=c("v") - c("avg")), ["v_def_to_position"])
