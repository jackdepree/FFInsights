"""Shared helpers for night batch N3's rest."""

from __future__ import annotations

from pathlib import Path

import numpy as np

HERE = Path(__file__).parent


def boot_gain(loss_new, loss_base, groups, scale=None, draws=2000, seed=0):
    """Gain = (sum base - sum new) / scale (default: sum base), in percent, with the 90%
    interval from resampling whole groups."""
    _, g = np.unique(np.asarray(groups), return_inverse=True)
    a = np.bincount(g, weights=np.asarray(loss_new, float))
    b = np.bincount(g, weights=np.asarray(loss_base, float))
    s = b if scale is None else np.bincount(g, weights=np.asarray(scale, float))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), (draws, len(a)))
    d = 100 * (b[idx].sum(1) - a[idx].sum(1)) / s[idx].sum(1)
    point = 100 * (b.sum() - a.sum()) / s.sum()
    return float(point), float(np.quantile(d, 0.05)), float(np.quantile(d, 0.95))


def fmt(t, unit="%"):
    return f"{t[0]:+.2f}{unit} (90% {t[1]:+.2f} to {t[2]:+.2f})"
