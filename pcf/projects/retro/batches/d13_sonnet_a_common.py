# ruff: noqa: E501, I001
"""D13 Sonnet part A: shared pieces. Odds and pass rules: D13_sonnet_a_bets.md (committed first).
Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR pointing at the main checkout's pcf/data (read only).
Every read stops at 2024 (seal, decision 0079)."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from n17_common import Out  # noqa: E402,F401  (importing it calls seal())
from pcf.data.gateway import Gateway, TableSource  # noqa: E402

c = pl.col
LAST = 2024
AT = datetime(2025, 3, 1, tzinfo=UTC)
SEED = 20261218
COPIES = 19
DRAWS = 2000


def table(name: str, inputs: tuple, seasons) -> pl.DataFrame:
    seasons = [s for s in seasons if s <= LAST]
    v = Gateway(TableSource(seasons=seasons)).view(AT, "retrospective", {name: inputs})
    return v.table(name, seasons=seasons)


def pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


def boot_ci(num: np.ndarray, den: np.ndarray, groups: np.ndarray | None = None, seed: int = SEED):
    """1 - sum(num)/sum(den), bootstrapped over rows (or over `groups` when given). Returns (gain, lo, hi) at 90%."""
    rng = np.random.default_rng(seed)
    if groups is None:
        n = len(num)
        idx = rng.integers(0, n, (DRAWS, n))
        g = 1 - num[idx].sum(1) / den[idx].sum(1)
    else:
        _, inv = np.unique(groups, return_inverse=True)
        G = inv.max() + 1
        sn, sd = np.bincount(inv, num, G), np.bincount(inv, den, G)
        w = rng.multinomial(G, np.full(G, 1 / G), size=DRAWS)
        g = 1 - (w @ sn) / (w @ sd)
    return float(1 - num.sum() / den.sum()), float(np.quantile(g, 0.05)), float(np.quantile(g, 0.95))


# ---------------------------------------------------------------- matched design: team-season fixed effect
def matched_fit(f: pl.DataFrame, cols: list[str], nboot: int = 1000, seed: int = SEED, shuffle_within: bool = False):
    """Weighted within-team-season least squares of y on `cols`; cluster bootstrap over team-seasons.
    f needs team, season, n (weight), y. Returns (beta, lo, hi). With shuffle_within the columns are permuted
    among a team-season's games first (the fake-date placebo)."""
    rng = np.random.default_rng(seed)
    f = f.with_columns(cl=c("team") + c("season").cast(pl.String)).sort("cl")
    cl = np.unique(f["cl"].to_numpy(), return_inverse=True)[1]
    X = f.select(cols).to_numpy().astype(float)
    if shuffle_within:
        order = np.argsort(cl, kind="stable")
        starts = np.r_[0, np.flatnonzero(np.diff(cl[order])) + 1, len(cl)]
        X = X.copy()
        for a, z in zip(starts[:-1], starts[1:]):
            idx = order[a:z]
            X[idx] = X[rng.permutation(idx)]
    y, w = f["y"].to_numpy().astype(float), f["n"].to_numpy().astype(float)
    G, K = cl.max() + 1, len(cols)
    sw = np.bincount(cl, w, G)
    ym = np.bincount(cl, w * y, G) / sw
    Xd = X - np.column_stack([np.bincount(cl, w * X[:, j], G) / sw for j in range(K)])[cl]
    yd = y - ym[cl]
    A = np.zeros((G, K, K))
    b = np.zeros((G, K))
    for j in range(K):
        b[:, j] = np.bincount(cl, w * Xd[:, j] * yd, G)
        for m in range(K):
            A[:, j, m] = np.bincount(cl, w * Xd[:, j] * Xd[:, m], G)
    sol = lambda A_, b_: np.linalg.solve(A_ + 1e-12 * np.eye(K), b_)  # noqa: E731
    beta = sol(A.sum(0), b.sum(0))
    if nboot == 0:
        return beta, None, None
    bs = np.array([sol(A[s].sum(0), b[s].sum(0)) for s in (rng.integers(0, G, G) for _ in range(nboot))])
    lo, hi = np.percentile(bs, [5, 95], axis=0)
    return beta, lo, hi
