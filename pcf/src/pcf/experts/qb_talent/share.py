"""A QB's carry share before a game (I560, decision 0094): his carries over his chances (attempts +
sacks + carries) in his previous `WINDOW` games, across seasons, `None` under `LEAST` games.

It is an input to QB rushing forecasts (the yardstick's `qb_rushing` board gains +1.0% beside the
crude forecast and qb-talent's designed runs a game, F-numbers in RESULTS2.md), not one of
qb-talent's forecast outputs: no live adapter reads it, so the ledger records nothing new. Strictly
earlier games only: a row's own game and anything after it never enter.
"""

from __future__ import annotations

import numpy as np
import polars as pl

c = pl.col
WINDOW, LEAST = 16, 4


def carry_share_before(games: pl.DataFrame) -> pl.DataFrame:
    """`games`: one row per QB game with `id`, `season`, `week`, `carries`, `chances`.
    Returns the same keys with `carry_share` (his share before that game) and `games_behind`."""
    g = games.select("id", "season", "week", "carries", "chances").with_columns(t=c("season").cast(pl.Int64) * 100 + c("week")).sort("id", "t")
    out = []
    for _, d in g.group_by("id", maintain_order=True):
        t = d["t"].to_numpy()
        num = np.concatenate([[0.0], np.cumsum(d["carries"].to_numpy().astype(float))])
        den = np.concatenate([[0.0], np.cumsum(d["chances"].to_numpy().astype(float))])
        hi = np.searchsorted(t, t, side="left")  # games strictly before this one's week
        lo = np.maximum(hi - WINDOW, 0)
        n = hi - lo
        with np.errstate(invalid="ignore", divide="ignore"):
            share = (num[hi] - num[lo]) / (den[hi] - den[lo])
        share = np.where((n >= LEAST) & np.isfinite(share), share, np.nan)
        out.append(d.select("id", "season", "week").with_columns(carry_share=pl.Series(share), games_behind=pl.Series(n)))
    return pl.concat(out).with_columns(c("carry_share").fill_nan(None))
