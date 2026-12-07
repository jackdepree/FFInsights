"""Shared pieces for night batch N6's scripts. Every read stops at 2024 (decision 0079)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

seal()
c = pl.col
LAST = 2024
HERE = Path(__file__).resolve().parent


class Out:
    """Print and keep each line; `save` writes the .txt (and the per-season .csv)."""

    def __init__(self, name: str):
        self.name, self.lines, self.seasons = name, [], []

    def __call__(self, *parts):
        line = " ".join(str(p) for p in parts)
        self.lines.append(line)
        print(line, flush=True)

    def save(self):
        (HERE / f"{self.name}.txt").write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        if self.seasons:
            pl.DataFrame(self.seasons).write_csv(HERE / f"{self.name}_seasons.csv")


def history(project: str, variant: str, run: str | None = None) -> pl.DataFrame:
    """A saved walk-forward history (the newest, or `run`), through 2024."""
    root = get_config().zone("outputs") / project / variant
    paths = sorted(root.glob("*/history.parquet"), key=lambda p: p.stat().st_mtime)
    if run:
        paths = [p for p in paths if p.parent.name == run] or paths
    season = c("game_id").str.slice(0, 4).cast(pl.Int32)
    return (
        pl.scan_parquet(paths[-1])
        .filter(season <= LAST)
        .with_columns(season=season, week=c("game_id").str.slice(5, 2).cast(pl.Int32))
        .collect()
    )


def gateway(first: int = 2006) -> Gateway:
    return Gateway(TableSource(seasons=list(range(first, LAST + 1))))


def full_view(inputs: dict, first: int = 2006):
    return gateway(first).view(END_OF_TIME, "in_season", inputs)


def interval(values: np.ndarray, blocks: np.ndarray, draws: int = 2000, seed: int = 0):
    """(mean, lo, hi): the row mean and its 90% interval, resampling whole blocks."""
    keys, idx = np.unique(blocks, return_inverse=True)
    sums = np.bincount(idx, weights=values)
    counts = np.bincount(idx).astype(float)
    pick = np.random.default_rng(seed).integers(0, len(keys), size=(draws, len(keys)))
    means = sums[pick].sum(1) / counts[pick].sum(1)
    return float(values.mean()), float(np.quantile(means, 0.05)), float(np.quantile(means, 0.95))


def gap_interval(v, group, blocks, draws: int = 2000, seed: int = 0):
    """(gap, lo, hi): the mean of `v` where group is 2 minus where it is 0, whole blocks
    resampled."""
    keys, idx = np.unique(blocks, return_inverse=True)
    parts = []
    for g in (2, 0):
        m = (group == g).astype(float)
        parts.append((np.bincount(idx, v * m, len(keys)), np.bincount(idx, m, len(keys))))
    pick = np.random.default_rng(seed).integers(0, len(keys), size=(draws, len(keys)))
    (s2, n2), (s0, n0) = parts
    d = s2[pick].sum(1) / n2[pick].sum(1) - s0[pick].sum(1) / n0[pick].sum(1)
    gap = v[group == 2].mean() - v[group == 0].mean()
    return float(gap), float(np.quantile(d, 0.05)), float(np.quantile(d, 0.95))


def range_score(y, q10, q50, q90) -> np.ndarray:
    """Each row's range score: the pinball loss averaged over q10, q50 and q90 (lower is better)."""
    out = 0.0
    for q, level in ((q10, 0.1), (q50, 0.5), (q90, 0.9)):
        out = out + np.maximum(level * (y - q), (level - 1) * (y - q))
    return out / 3


def widen_factor(y, q10, q50, q90, target: float = 0.8) -> float:
    """The factor on both half-widths (around q50) that would have covered `target` of rows."""
    lo, hi = 0.5, 2.0
    for _ in range(30):
        k = (lo + hi) / 2
        cover = np.mean((y >= q50 - k * (q50 - q10) - 1e-12) & (y <= q50 + k * (q90 - q50) + 1e-12))
        lo, hi = (k, hi) if cover < target else (lo, k)
    return (lo + hi) / 2


def widened(q10, q50, q90, k):
    return q50 - k * (q50 - q10), q50, q50 + k * (q90 - q50)


