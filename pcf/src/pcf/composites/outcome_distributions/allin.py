"""Ranges that include the chance he doesn't play (I1029): with probability `p` he plays and his
score is the projection plus a past miss of his position and tier; otherwise it is zero. The range
is that mixture's quantiles. A width factor per week, chosen on earlier weeks only, pulls q10 and
q90 toward q50 until the 80% range holds about 80% (I1016's came in too wide).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.composites.outcome_distributions.ranges import HALF_LIFE, KEYS, LEVELS, MIN_CELL, Q

c = pl.col
FACTORS = np.round(np.arange(0.5, 1.001, 0.05), 2)
TARGET_COVER = 0.80


def wquantile(values: np.ndarray, cum: np.ndarray, tau) -> np.ndarray:
    """Weighted quantiles of sorted `values` with cumulative weights `cum` (midpoint positions)."""
    w = np.diff(cum, prepend=0.0)
    at = (cum - 0.5 * w) / cum[-1]
    return np.interp(tau, at, values)


def mixture_quantile(misses: np.ndarray, cum: np.ndarray, mean: float, p: float, tau: float):
    """The tau-quantile of: 0 with probability 1-p, else mean + a miss (sorted, weighted)."""
    if p <= 0:
        return 0.0
    below = np.interp(-mean, misses, (cum - 0.5 * np.diff(cum, prepend=0.0)) / cum[-1])
    below_mass = p * below
    if tau <= below_mass:
        return mean + wquantile(misses, cum, tau / p)
    if tau <= below_mass + (1 - p):
        return 0.0
    return mean + wquantile(misses, cum, (tau - (1 - p)) / p)


def raw_ranges(p: pl.DataFrame, seasons: Sequence[int], chance: str = "p_play") -> pl.DataFrame:
    """Mixture quantiles for every listed row of `seasons`. `p` is `ranges.prepared` output with a
    chance column; `y` is null where he didn't play."""
    week, season = p["week_id"].to_numpy(), p["season"].to_numpy()
    cell = (p["position"] + p["tier"].cast(pl.String)).to_numpy()
    y, mean = p["y"].to_numpy().astype(float), p["mean"].to_numpy().astype(float)
    pp = np.clip(p[chance].fill_null(1.0).to_numpy().astype(float), 0.0, 1.0)
    miss = y - mean
    out = np.full((p.height, 3), np.nan)
    for step in np.unique(week[np.isin(season, list(seasons))]):
        past = (week < step) & ~np.isnan(miss)
        now = np.flatnonzero(week == step)
        pools: dict = {}
        for key in np.unique(cell[now]):
            use = past & (cell == key)
            if use.sum() < MIN_CELL:
                use = past & (p["position"].to_numpy() == key[:-1])
            if use.sum() < MIN_CELL:
                continue
            order = np.argsort(miss[use])
            w = 0.5 ** ((int(step) // 100 - season[use]) / HALF_LIFE)
            pools[key] = (miss[use][order], np.cumsum(w[order]))
        for i in now:
            if cell[i] not in pools:
                continue
            e, cum = pools[cell[i]]
            out[i] = [mixture_quantile(e, cum, mean[i], pp[i], lv) for lv in LEVELS]
    got = p.with_columns(pl.Series(n, out[:, k]) for k, n in enumerate(Q))
    return got.filter(c("q50").is_not_nan())


def calibrated(raw: pl.DataFrame) -> pl.DataFrame:
    """Each week's width factor: the one whose coverage on all earlier weeks' listed rows (no-show
    scored as 0) is closest to 80%; 1.0 until there is a history."""
    d = raw.sort("week_id", *KEYS)
    y0 = d["y"].fill_null(0.0).to_numpy().astype(float)
    q10, q50, q90 = (d[n].to_numpy().astype(float) for n in Q)
    week = d["week_id"].to_numpy()
    hits = np.stack(
        [(y0 >= q50 - f * (q50 - q10)) & (y0 <= q50 + f * (q90 - q50)) for f in FACTORS]
    ).astype(float)
    factor = np.ones(d.height)
    seen, total = np.zeros(len(FACTORS)), 0
    for step in np.unique(week):
        now = week == step
        if total >= 1000:
            factor[now] = FACTORS[int(np.argmin(np.abs(seen / total - TARGET_COVER)))]
        seen += hits[:, now].sum(axis=1)
        total += int(now.sum())
    return d.with_columns(
        q10=pl.Series(q50 - factor * (q50 - q10)),
        q90=pl.Series(q50 + factor * (q90 - q50)),
        factor=pl.Series(factor),
    )


def all_in(p: pl.DataFrame, seasons: Sequence[int], chance: str = "p_play") -> pl.DataFrame:
    return calibrated(raw_ranges(p, seasons, chance))
