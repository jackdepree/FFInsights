"""Standardised regression weights over season pairs, resampling players whole, and the calls
for H347 to H350 (METHOD.md). Draws and seed are picks/analyze.py's."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "picks"))

import analyze as A  # noqa: E402  (picks/analyze.py)

FAIL_TOP = 0.05
FAIL_POWER = 0.80


@dataclass(frozen=True)
class Fit:
    """One regression and the sum of weights that is read from it: {column: coefficient}."""

    y: str
    x: tuple[str, ...]
    read: dict[str, float]


def diff(a: str, b: str) -> dict[str, float]:
    return {a: 1.0, b: -1.0}


# A part is a list of (sign, Fit); its value is the signed sum of the fits' readings.
CUSH = Fit("y_cush", ("a_cush", "b_cush"), diff("b_cush", "a_cush"))
SEP = Fit("y_sep", ("a_sep", "b_sep"), diff("b_sep", "a_sep"))
OTHER = Fit("y_big", ("x_big", "x_press", "x_other"), {"x_other": 1.0})
NEAR_FAR = Fit("y_big", ("x_big", "x_press", "x_near", "x_far"), diff("x_near", "x_far"))
SHARE = Fit("y_rprr", ("x_rprr", "x_share"), {"x_share": 1.0})
HIT = Fit("y_sack", ("x_sack", "x_hit"), {"x_hit": 1.0})

# hunch: (rows' key in links_build.build_all, {part: [(sign, fit)]})
TESTS = {
    "H347": ("h347", {"new team over own, on cushion": [(1, CUSH)],
                      "that gap, cushion over separation": [(1, CUSH), (-1, SEP)]}),
    "H348": ("rushers", {"other tackles add": [(1, OTHER)], "near over far": [(1, NEAR_FAR)]}),
    "H349": ("h349", {"target share adds": [(1, SHARE)]}),
    "H350": ("rushers", {"hit rate adds": [(1, HIT)]}),
}  # fmt: skip


def zscore(values: np.ndarray) -> np.ndarray:
    """Each column over its standard deviation (mean taken out)."""
    return (values - values.mean(0)) / values.std(0, ddof=1)


def design(f: pl.DataFrame, x: tuple[str, ...]) -> np.ndarray:
    """rows × (1 + predictors), standardised."""
    z = zscore(f.select(x).to_numpy().astype(float))
    return np.column_stack([np.ones(len(z)), z])


def members(f: pl.DataFrame) -> np.ndarray:
    """players × rows, 1 where the row is the player's. Players sorted by id."""
    ids = f["gsis_id"].to_numpy()
    players, at = np.unique(ids, return_inverse=True)
    m = np.zeros((len(players), len(ids)))
    m[at, np.arange(len(ids))] = 1.0
    return m


def cross(m: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """players × k × j: each player's sum of a[row] outer b[row]."""
    return np.einsum("pn,nk,nj->pkj", m, a, b, optimize=True)


class Fitter:
    """One set of rows: every fit on it shares the same player draws."""

    def __init__(self, f: pl.DataFrame, seed: int = A.SEED):
        self.f = f
        self.m = members(f)
        self.w = A.draws(self.m.shape[0], seed=seed)

    def slopes(self, x: tuple[str, ...], y: str) -> tuple[np.ndarray, np.ndarray]:
        """Point weights (k) and draws × k."""
        d = design(self.f, x)
        z = zscore(self.f.select(y).to_numpy().astype(float))
        xx, xy = cross(self.m, d, d), cross(self.m, d, z)
        point = np.linalg.solve(xx.sum(0), xy.sum(0))[1:, 0]
        boot = np.linalg.solve(np.tensordot(self.w, xx, 1), np.tensordot(self.w, xy, 1))[:, 1:, 0]
        return point, boot

    def read(self, fit: Fit) -> tuple[float, np.ndarray]:
        point, boot = self.slopes(fit.x, fit.y)
        c = np.array([fit.read.get(k, 0.0) for k in fit.x])
        return float(point @ c), boot @ c

    def part(self, fits: list[tuple[int, Fit]]) -> tuple[float, np.ndarray]:
        got = [(sign, self.read(fit)) for sign, fit in fits]
        return sum(s * g[0] for s, g in got), sum(s * g[1] for s, g in got)

    def corr(self, x: str, y: str) -> tuple[float, np.ndarray]:
        """The plain correlation of two columns and its draws."""
        sx = self.f.select(x).to_numpy().astype(float)
        sy = self.f.select(y).to_numpy().astype(float)
        cols = np.column_stack([sx, sy])
        flat = cross(self.m, cols, cols)
        ones = self.m.sum(1)
        tot = self.m @ cols

        def r(w):
            n = w @ ones
            s = w @ tot
            ss = np.tensordot(w, flat, 1)
            cov = ss - s[..., :, None] * s[..., None, :] / n[..., None, None]
            return cov[..., 0, 1] / np.sqrt(cov[..., 0, 0] * cov[..., 1, 1])

        return float(r(np.ones(len(ones)))), r(self.w)

    def corrected(self, x: tuple[str, ...], y: str, rel: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Weights with each predictor's noise taken out: (R - diag(1 - reliability))^-1 r.
        Per observed standard deviation; times sqrt(rel) is per true one."""
        d = design(self.f, x)
        z = np.column_stack([d[:, 1:], zscore(self.f.select(y).to_numpy().astype(float))])
        flat, tot, ones = cross(self.m, z, z), self.m @ z, self.m.sum(1)
        k = len(x)

        def solve(w):
            n = w @ ones
            s = w @ tot
            cov = np.tensordot(w, flat, 1) - s[..., :, None] * s[..., None, :] / n[..., None, None]
            cov = cov / (n[..., None, None] - 1)
            xx = cov[..., :k, :k].copy()
            # the error variance is fixed at its share of the full sample's variance (1 here)
            xx -= np.diag(1 - rel)
            return np.linalg.solve(xx, cov[..., :k, k:])[..., 0]

        return solve(np.ones(len(ones))), solve(self.w)


def interval(values: np.ndarray) -> tuple[float, float]:
    return A.interval(values)


def call(lo: float, hi: float, power: float) -> str:
    """RULES_H347_H350.md: held, failed or unclear. `power`: how often the planted check found a
    real effect of 0.10."""
    if lo > 0:
        return "held"
    if hi < 0 or (hi < FAIL_TOP and power >= FAIL_POWER):
        return "failed"
    return "unclear"


def overall(parts: list[str]) -> str:
    """A hunch with two parts needs both; one clearly failed part fails it."""
    if all(p == "held" for p in parts):
        return "held"
    return "failed" if "failed" in parts else "unclear"


def loso(f: pl.DataFrame, base: tuple[str, ...], add: str, y: str) -> dict:
    """Gain in squared error from `add`, each season forecast from the others, with a player
    interval on the gain."""
    season = f["season"].to_numpy()
    yv = f[y].to_numpy().astype(float)
    err = {}
    for name, cols in (("base", base), ("full", (*base, add))):
        d = np.column_stack([np.ones(f.height), f.select(cols).to_numpy().astype(float)])
        e = np.empty(f.height)
        for s in np.unique(season):
            out = season == s
            beta = np.linalg.lstsq(d[~out], yv[~out], rcond=None)[0]
            e[out] = (yv[out] - d[out] @ beta) ** 2
        err[name] = e
    fit = Fitter(f)
    b, a = fit.m @ err["base"], fit.m @ err["full"]
    boot = 1 - (fit.w @ a) / (fit.w @ b)
    lo, hi = interval(boot)
    return {"estimate": 1 - a.sum() / b.sum(), "lo": lo, "hi": hi}
