"""Untouched columns (roster): first- and second-year men drafted early gain more than forecast.

For a man in his first or second season: log(262 / draft pick number) (0 if undrafted). 0 for veterans.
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


DIRECTION = {"u_young_pedigree": 1}


def columns(data):
    r = data["roster"].sort("gsis_id", "gw", "game_id").with_columns(c("draft_number", "rookie_year").forward_fill().over("gsis_id"))
    r = r.select("gsis_id", "game_id", "rookie_year", "draft_number").unique(["gsis_id", "game_id"], keep="last", maintain_order=True)
    j = data["rows"].select(*K, "season").join(r, on=K, how="left")
    pick = c("draft_number").cast(pl.Float64, strict=False)
    young = (c("season") - c("rookie_year").cast(pl.Int64, strict=False)).is_between(0, 1) & pick.is_not_null()
    j = j.with_columns(u_young_pedigree=pl.when(young).then((262.0 / pick).log()).otherwise(0.0))
    return done(data, j, ["u_young_pedigree"])
