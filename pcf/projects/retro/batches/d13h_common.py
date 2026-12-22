# ruff: noqa: E501
"""D13 Haiku batch: shared reads and estimators. Design and pass rules: D13_haiku_bets.md (committed first).
Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR pointing at the main checkout's pcf/data (a worktree has none)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal

seal()
c = pl.col
LAST = 2024
SEED = 20261218
COPIES = 19
DRAWS = 2000
HERE = Path(__file__).resolve().parent
DATA = get_config().zone("outputs").parent
B = str(DATA).replace("\\", "/") + "/"


def rd(path: str, col: str = "season") -> pl.DataFrame:
    """A parquet read that stops at 2024 at the read."""
    return pl.scan_parquet(path).filter(c(col) <= LAST).collect()


def raw(name: str, seasons) -> pl.DataFrame:
    fs = [str(p) for s in seasons for p in (DATA / "raw" / "nflverse" / name / f"season={s}").glob("*.parquet")]
    return pl.concat([pl.read_parquet(f) for f in fs], how="diagonal_relaxed")


class Out:
    def __init__(self, name: str):
        self.name, self.lines, self.seasons = name, [], []

    def __call__(self, *parts):
        line = " ".join(str(p) for p in parts)
        self.lines.append(line)
        print(line, flush=True)

    def season(self, test: str, by: dict, **extra):
        for s, v in sorted(by.items()):
            self.seasons.append({"test": test, "season": int(s), "gain": float(v), **extra})

    def save(self):
        (HERE / f"{self.name}.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        if self.seasons:
            pl.DataFrame(self.seasons).write_csv(HERE / f"{self.name}_seasons.csv")


def gain_ci(ea: np.ndarray, eb: np.ndarray, key: np.ndarray, seed: int = SEED) -> tuple[float, float, float]:
    """Share of eb's sum that ea removes; 90% interval resampling the key's groups."""
    u, inv = np.unique(key, return_inverse=True)
    sa, sb = np.bincount(inv, ea), np.bincount(inv, eb)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    boot = 1 - (w @ sa) / (w @ sb)
    return float(1 - sa.sum() / sb.sum()), float(np.quantile(boot, 0.05)), float(np.quantile(boot, 0.95))


def slope_ci(x: np.ndarray, y: np.ndarray, key: np.ndarray, seed: int = SEED) -> tuple[float, float, float]:
    """Slope of y on x through the origin (both centred by the caller); 90% interval resampling key groups."""
    u, inv = np.unique(key, return_inverse=True)
    sxy, sxx = np.bincount(inv, x * y), np.bincount(inv, x * x)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    b = (w @ sxy) / np.maximum(w @ sxx, 1e-12)
    return float(sxy.sum() / sxx.sum()), float(np.quantile(b, 0.05)), float(np.quantile(b, 0.95))


def ols(X: np.ndarray, y: np.ndarray, ridge: float = 1e-6) -> np.ndarray:
    k = X.shape[1]
    return np.linalg.solve(X.T @ X + ridge * np.eye(k), X.T @ y)


def f_ci(t, k: float = 1.0, unit: str = "", d: int = 2) -> str:
    return f"{t[0] * k:+.{d}f}{unit} (90% {t[1] * k:+.{d}f} to {t[2] * k:+.{d}f})"
