"""The far tail and the dud and boom chances. q95 and q99 come from a generalized Pareto curve
fitted to the misses past the 90th percentile (I1018), as flood engineers do for rare floods,
instead of counting the few past booms."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.composites.outcome_distributions.ranges import HALF_LIFE, MIN_CELL

c = pl.col
DUD_QUANTILE = 0.25  # a dud: below the 25th percentile of the position's earlier scores
BOOM_QUANTILE = 0.90  # a boom: above the 90th


def wq(values: np.ndarray, weights: np.ndarray, taus) -> np.ndarray:
    """Weighted quantiles (midpoint positions, linear between)."""
    order = np.argsort(values)
    v, w = values[order], weights[order]
    at = (np.cumsum(w) - 0.5 * w) / w.sum()
    return np.interp(taus, at, v)


def gpd_tail(e: np.ndarray, w: np.ndarray, taus, base: float = 0.9) -> np.ndarray:
    """Quantiles above `base` from a generalized Pareto fit (weighted probability-weighted
    moments, Hosking and Wallis 1987) to the misses past the `base` quantile."""
    u = wq(e, w, [base])[0]
    over = e > u
    x, wx = e[over] - u, w[over]
    order = np.argsort(x)
    x, wx = x[order], wx[order]
    f = (np.cumsum(wx) - 0.5 * wx) / wx.sum()
    b0 = np.average(x, weights=wx)
    b1 = np.average(x * (1 - f), weights=wx)
    k = b0 / (b0 - 2 * b1) - 2
    k = float(np.clip(k, -0.4, 0.4))
    a = b0 * (1 + k)
    p = (np.asarray(taus) - base) / (1 - base)
    if abs(k) < 1e-4:
        return u - a * np.log(1 - p)
    return u + a / k * (1 - (1 - p) ** k)


def tail_ranges(p: pl.DataFrame, seasons: Sequence[int]) -> pl.DataFrame:
    """For `ranges.prepared` rows: q05 (counted), q95 and q99 (fitted), q95c and q99c (counted,
    the plain twin), p_dud and p_boom, each week from earlier weeks' misses in the cell."""
    week, season = p["week_id"].to_numpy(), p["season"].to_numpy()
    pos = p["position"].to_numpy()
    tier = p["tier"].to_numpy()
    y, mean = p["y"].to_numpy().astype(float), p["mean"].to_numpy().astype(float)
    known = ~np.isnan(y)
    names = ("q05", "q95", "q99", "q95c", "q99c", "p_dud", "p_boom")
    out = {n: np.full(p.height, np.nan) for n in names}
    for step in np.unique(week[np.isin(season, list(seasons))]):
        for where in np.unique(pos):
            past_pos = known & (week < step) & (pos == where)
            if past_pos.sum() < MIN_CELL:
                continue
            w_pos = 0.5 ** ((int(step) // 100 - season[past_pos]) / HALF_LIFE)
            dud, boom = wq(y[past_pos], w_pos, [DUD_QUANTILE, BOOM_QUANTILE])
            for t in (1, 2, 3, 4):
                now = np.flatnonzero((week == step) & (pos == where) & (tier == t))
                if not len(now):
                    continue
                use = past_pos & (tier == t)
                if use.sum() < MIN_CELL:
                    use = past_pos
                e = (y - mean)[use]
                w = 0.5 ** ((int(step) // 100 - season[use]) / HALF_LIFE)
                lo = wq(e, w, [0.05])[0]
                counted = wq(e, w, [0.95, 0.99])
                fitted = gpd_tail(e, w, [0.95, 0.99])
                order = np.argsort(e)
                es, share = e[order], np.cumsum(w[order]) / w.sum()
                out["q05"][now] = mean[now] + lo
                for n, v in zip(("q95c", "q99c"), counted, strict=True):
                    out[n][now] = mean[now] + v
                for n, v in zip(("q95", "q99"), fitted, strict=True):
                    out[n][now] = mean[now] + v
                for i in now:
                    out["p_dud"][i] = np.interp(dud - mean[i], es, share, left=0.0, right=1.0)
                    out["p_boom"][i] = 1 - np.interp(boom - mean[i], es, share, left=0.0, right=1.0)
    return p.with_columns(pl.Series(n, v) for n, v in out.items()).filter(c("q95").is_not_nan())
