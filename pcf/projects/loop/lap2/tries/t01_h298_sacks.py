"""H298: a starter who takes more sacks (with his accuracy beside) leaves his receivers fewer yards.

Claim: a QB who avoids sacks gives his receivers more chances. Columns belong to this week's starter (pregame qb_id),
from his last 16 games before this one: sacks per dropback (shrunk toward 0.065 with 100 dropbacks) and
completion percentage over expected (shrunk toward 0 with 100 throws), as the accuracy held beside it.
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


DIRECTION = {"h298_sack_rate": -1, "h298_qb_cpoe": 1}


def columns(data):
    rows = data["rows"].select(*K, "gw", "team")
    starter = data["pregame"].select("game_id", "team", "qb_id")
    rows = rows.join(starter, on=["game_id", "team"], how="left")
    q = data["qb_games"].sort("gsis_id", "gw")
    q = q.with_columns(
        db=c("dropbacks").rolling_sum(16, min_samples=1).over("gsis_id"),
        sk=c("sacks").rolling_sum(16, min_samples=1).over("gsis_id"),
    ).select(qb_id="gsis_id", gw="gw", db="db", sk="sk")
    p = data["plays"].filter(c("cpoe").is_not_null() & c("passer_player_id").is_not_null())
    p = p.group_by(qb_id=c("passer_player_id"), gw=c("season") * 100 + c("week")).agg(s=c("cpoe").sum(), n=pl.len()).sort("qb_id", "gw")
    p = p.with_columns(
        s=c("s").rolling_sum(16, min_samples=1).over("qb_id"), n=c("n").rolling_sum(16, min_samples=1).over("qb_id")
    )
    j = before(rows, q, by="qb_id", tol=None)
    j = before(j, p, by="qb_id", tol=None)
    j = j.with_columns(
        h298_sack_rate=(c("sk").fill_null(0) + 6.5) / (c("db").fill_null(0) + 100),
        h298_qb_cpoe=c("s").fill_null(0) / (c("n").fill_null(0) + 100),
    )
    return done(data, j, ["h298_sack_rate", "h298_qb_cpoe"])
