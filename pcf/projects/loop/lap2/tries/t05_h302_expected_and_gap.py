"""H302: yards expected from separation (more is more), and real yards above them (more is fewer). Running backs are left at 0.

A linear fit of Next Gen yards on separation, cushion, intended air yards and targets, for each season from earlier
seasons only. Per receiver, over his last 8 Next Gen games before this one: the mean expected yards, as distance
from his position's earlier average, and the mean gap (real minus expected). 0 with no games; 2016 has no fit.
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


DIRECTION = {"h302_expected": 1, "h302_gap": -1}


def columns(data):
    feats = ["ngs_rec_avg_separation", "ngs_rec_avg_cushion", "ngs_rec_avg_intended_air_yards", "ngs_rec_targets"]
    n = ngs_rec(data).select(*K, "gw", "season", "position", "ngs_rec_yards", *feats).drop_nulls().sort("gw", "gsis_id")
    out = []
    for s in sorted(n["season"].unique().to_list()):
        train, here = n.filter(c("season") < s), n.filter(c("season") == s)
        if train.height == 0:
            continue
        A = np.column_stack([np.ones(train.height), train.select(feats).to_numpy().astype(float)])
        beta = np.linalg.lstsq(A, train["ngs_rec_yards"].to_numpy().astype(float), rcond=None)[0]
        B = np.column_stack([np.ones(here.height), here.select(feats).to_numpy().astype(float)])
        out.append(here.with_columns(exp=pl.Series(B @ beta)))
    e = pl.concat(out).with_columns(gap=c("ngs_rec_yards") - c("exp"))
    avg = earlier_avg(e, "exp")
    h = roll(roll(e, "exp", 8, "exp8"), "gap", 8, "gap8").select("gsis_id", "gw", "exp8", "gap8")
    rows = data["rows"].select(*K, "gw", "position")
    j = before(before(rows, h), avg, by="position", tol=None)
    j = j.with_columns(
        h302_expected=pl.when(c("position") == "RB").then(0.0).otherwise(c("exp8") - c("avg")),
        h302_gap=pl.when(c("position") == "RB").then(0.0).otherwise(c("gap8")),
    )
    return done(data, j, ["h302_expected", "h302_gap"])
