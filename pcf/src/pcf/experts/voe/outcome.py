# ruff: noqa: E501
"""The outcomes (decision 0072, calls 1-3): EPA over the situation's expectation, and the same on
smoothed EPA (the play's luck-only parts replaced by their expectation), both point-in-time.

- `situation`: boosted trees on down, distance, field position, clock, score and win chance, fit
  only on the six seasons before the play's (the first look's rule).
- `smooth`: each play's EPA replaced by its expected value given the parts credited to a group
  (sack, hit, interception, completion, air yards, yards after the catch, first down for passes;
  yards and first down for runs), fit on **earlier seasons only** (I453: the exploration's
  other-seasons fit had a look-ahead). 2010 has nothing before it and stays raw.
"""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

from pcf.experts.voe.data import SIT

c = pl.col
PASS_P = [
    "sack",
    "qb_hit",
    "interception",
    "complete_pass",
    "air_yards",
    "yards_after_catch",
    "first_down",
]
RUN_P = ["yards_gained", "first_down"]
WINDOW = 6


def _hgb() -> HistGradientBoostingRegressor:
    return HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, max_leaf_nodes=31,
                                         min_samples_leaf=200, random_state=0)  # fmt: skip


def situation(p: pl.DataFrame, col: str, first: int = 2016) -> pl.DataFrame:
    """`col` less its situation expectation, for seasons `first` on (a model per season, fit on the
    six seasons before): adds `x_<col>` (the expectation) and `r_<col>` (the leftover)."""
    out = []
    for s in sorted(p["season"].unique().to_list()):
        if s < first:
            continue
        tr = p.filter(c("season").is_between(s - WINDOW, s - 1))
        te = p.filter(c("season") == s)
        m = _hgb().fit(tr.select(SIT).to_numpy(), tr[col].to_numpy())
        x = m.predict(te.select(SIT).to_numpy())
        out.append(te.with_columns(pl.Series(f"x_{col}", x)).with_columns(
            (c(col) - c(f"x_{col}")).alias(f"r_{col}")))  # fmt: skip
    return pl.concat(out)


def smooth(p: pl.DataFrame) -> pl.DataFrame:
    """Adds `smoothed`: the play's EPA expected from its credited parts and the situation, from a
    model fit on the six seasons before (all earlier ones when fewer), per play type."""
    sm = p["epa"].to_numpy().astype(float).copy()
    s = p["season"].to_numpy()
    y = p["epa"].to_numpy()
    for flag, parts in ((1.0, PASS_P), (0.0, RUN_P)):
        m = (p["pass"] == flag).to_numpy()
        X = p.select(*[c(x).fill_null(0.0) for x in parts], *SIT).to_numpy()
        for t in np.unique(s):
            tr = m & (s < t) & (s >= t - WINDOW)
            te = m & (s == t)
            if tr.sum() == 0:
                continue
            sm[te] = _hgb().fit(X[tr], y[tr]).predict(X[te])
    return p.with_columns(smoothed=pl.Series(sm))


def build(plays: pl.DataFrame) -> pl.DataFrame:
    """2016-2024 plays with `resid` (raw EPA over the situation: the roster-change test's target)
    and `sresid` (smoothed EPA over its own situation expectation: the values' outcome)."""
    p = plays.with_columns(*[c(x).fill_null(0.0) for x in sorted(set(PASS_P + RUN_P))])
    p = smooth(p)
    raw = situation(p, "epa")
    sm = situation(p, "smoothed").select("game_id", "play_id", sresid="r_smoothed")
    p = raw.rename({"r_epa": "resid"}).join(sm, on=["game_id", "play_id"])
    return p.with_columns(
        cpoe=pl.when(c("pass") == 1).then(c("complete_pass") - c("cp").fill_null(c("complete_pass"))).otherwise(0.0),
        yacoe=pl.when(c("complete_pass") == 1).then(c("yards_after_catch") - c("xyac_mean_yardage").fill_null(c("yards_after_catch"))).otherwise(0.0),
    )  # fmt: skip
