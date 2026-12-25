"""Correlations over season pairs, resampling players whole, and the four gaps (METHOD.md).

Each player's sums (n, x, y, xx, yy, xy) per stat are added up once; a draw is then a matrix
product of the draw counts with those sums.
"""

from __future__ import annotations

import numpy as np
import polars as pl

import build as B

DRAWS = 2000
SEED = 20261225
MIN_SHARED = 60
STAYER_BAR = 0.2


def arrays(p: pl.DataFrame, stats: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """x, y (rows × stats, NaN where missing) and each row's player id."""
    x = p.select([f"x_{s}" for s in stats]).to_numpy().astype(float)
    y = p.select([f"y_{s}" for s in stats]).to_numpy().astype(float)
    return x, y, p["gsis_id"].to_numpy()


def sums(x: np.ndarray, y: np.ndarray, player: np.ndarray, players: np.ndarray) -> np.ndarray:
    """players × stats × (n, x, y, xx, yy, xy), a row counting for a stat only with both seasons."""
    ok = np.isfinite(x) & np.isfinite(y)
    a, b = np.where(ok, x, 0.0), np.where(ok, y, 0.0)
    terms = np.stack([ok.astype(float), a, b, a * a, b * b, a * b], axis=-1)
    out = np.zeros((len(players), x.shape[1], 6))
    np.add.at(out, np.searchsorted(players, player), terms)
    return out


def corr(total: np.ndarray) -> np.ndarray:
    """(..., 6) summed terms → correlation."""
    n, sx, sy, sxx, syy, sxy = np.moveaxis(total, -1, 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (sxy - sx * sy / n) / np.sqrt((sxx - sx * sx / n) * (syy - sy * sy / n))


def draws(n_players: int, seed: int = SEED, n: int = DRAWS) -> np.ndarray:
    """draws × players: how often each player is drawn."""
    return np.random.default_rng(seed).multinomial(n_players, np.full(n_players, 1 / n_players), size=n).astype(float)


def boot(weights: np.ndarray, s: np.ndarray) -> np.ndarray:
    """draws × stats correlations."""
    flat = s.reshape(s.shape[0], -1)
    return corr((weights @ flat).reshape(len(weights), s.shape[1], 6))


def gap(r: np.ndarray, mine: np.ndarray, way: str) -> np.ndarray:
    """most: the picks' average minus the rest's; least: the rest minus the picks. `r`: (..., stats),
    `mine`: a mask over stats."""
    diff = r[..., mine].mean(-1) - r[..., ~mine].mean(-1)
    return diff if way == "most" else -diff


def interval(values: np.ndarray) -> tuple[float, float]:
    lo, hi = np.nanpercentile(values, [5, 95])
    return float(lo), float(hi)


def call(point: float, lo: float, hi: float) -> str:
    """PICKS_RULES.md's three calls."""
    if lo > 0:
        return "held"
    if hi < 0 or (point < 0 and hi < 0.05):
        return "failed"
    return "unclear"


def samples(p: pl.DataFrame, stats: list[str]) -> tuple[pl.DataFrame, pl.DataFrame, bool]:
    """(movers, stayers, shared): the pairs with all the list's stats, or, with under 60 movers
    among them, every pair (each stat then uses all it has)."""
    full = B.complete(p, stats)
    shared = full.filter(pl.col("moved")).height >= MIN_SHARED
    use = full if shared else p
    return use.filter(pl.col("moved")), use.filter(~pl.col("moved")), shared
