# ruff: noqa: B905
# ruff: noqa: E501, I001
"""Night batch D11 (I733, I735, I738): shared reads and estimators. Design calls, odds and pass rules are
in D11_bets.md (committed first). Run from pcf/ with PYTHONPATH=src; a worktree has no data folder, so
point PCF_DATA_DIR at the main checkout's `pcf/data`."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from n17_common import Out  # noqa: E402,F401  (importing it calls seal())
from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import Gateway, TableSource  # noqa: E402

c = pl.col
LAST = 2024
AT = datetime(2025, 3, 1, tzinfo=UTC)
SEED = 20261217
DRAWS = 2000
COPIES = 19
V2_RUN = "823d8d5969e24935b8f1e6c7d0af6458"  # PCA, the rung the CEO confirmed
INPUTS = {
    "play": ("pbp", "participation"),
    "player_game": ("roster", "snaps", "stats"),
    "roster_week": ("status",),
    "contract": ("signed",),
    "draft_pick": ("pick",),
}


def table(name: str, seasons, inputs=None) -> pl.DataFrame:
    v = Gateway(TableSource(seasons=list(seasons))).view(
        AT, "retrospective", inputs or {name: INPUTS[name]}
    )
    return v.table(name, seasons=list(seasons))


def history() -> pl.DataFrame:
    """roles-archetypes v2's PCA history, stopped at 2024 at the read."""
    f = get_config().zone("outputs") / "roles-archetypes-v2" / V2_RUN / "history.parquet"
    return (
        pl.scan_parquet(f)
        .filter(c("season") <= LAST)
        .collect()
        .with_columns(c("season").cast(pl.Int32))
    )


def z_in(col: str, *over: str) -> pl.Expr:
    return (c(col) - c(col).mean().over(over)) / c(col).std().over(over)


# ---------------------------------------------------------------- fixed effects and clustered slopes
def demean(
    M: np.ndarray, groups: list[np.ndarray], iters: int = 100, tol: float = 1e-8
) -> np.ndarray:
    """Remove the means of each grouping (alternating projections)."""
    M = np.array(M, dtype=float, copy=True)
    if M.ndim == 1:
        M = M[:, None]
    ns = [np.bincount(g) for g in groups]
    for _ in range(iters):
        worst = 0.0
        for g, n in zip(groups, ns):
            for j in range(M.shape[1]):
                m = np.bincount(g, M[:, j], minlength=len(n)) / np.maximum(n, 1)
                worst = max(worst, float(np.abs(m).max()))
                M[:, j] -= m[g]
        if len(groups) == 1 or worst < tol:
            break
    return M


class Partial:
    """Frisch-Waugh: y and the controls with fixed effects removed once; then the slope of any one column."""

    def __init__(self, y: np.ndarray, Z: np.ndarray, groups: list[np.ndarray]):
        self.groups = groups
        Zd = demean(Z, groups)
        U, s, _ = np.linalg.svd(Zd, full_matrices=False)
        self.Q = U[:, s > 1e-7 * s.max()]
        self.y = self.resid(y)

    def resid(self, v: np.ndarray) -> np.ndarray:
        d = demean(v, self.groups)[:, 0]
        return d - self.Q @ (self.Q.T @ d)

    def slope(self, x: np.ndarray) -> float:
        xr = self.resid(x)
        return float(xr @ self.y / (xr @ xr))

    def slope_ci(
        self, x: np.ndarray, clusters: np.ndarray, seed: int = SEED
    ) -> tuple[float, float, float]:
        xr = self.resid(x)
        sxy, sxx = np.bincount(clusters, xr * self.y), np.bincount(clusters, xr * xr)
        n = len(sxx)
        w = np.random.default_rng(seed).multinomial(n, np.full(n, 1 / n), size=DRAWS)
        b = (w @ sxy) / (w @ sxx)
        return (
            float(xr @ self.y / (xr @ xr)),
            float(np.quantile(b, 0.05)),
            float(np.quantile(b, 0.95)),
        )


def codes(*cols: np.ndarray) -> np.ndarray:
    """Integer group ids for the combinations of the given columns."""
    _, inv = np.unique(
        np.stack([np.asarray(x).astype(str) for x in cols], axis=1), axis=0, return_inverse=True
    )
    return inv.ravel()


def dummies(x: np.ndarray) -> np.ndarray:
    u, inv = np.unique(np.asarray(x).astype(str), return_inverse=True)
    return np.eye(len(u))[inv.ravel()][:, 1:]


def f_ci(t: tuple[float, float, float], k: float = 1.0, unit: str = "", d: int = 2) -> str:
    return f"{t[0] * k:+.{d}f}{unit} (90% {t[1] * k:+.{d}f} to {t[2] * k:+.{d}f})"
