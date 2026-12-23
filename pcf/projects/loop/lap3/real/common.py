"""Shared by the football checks: the frozen data (through 2024, vault sealed), resampling by
player and the weighted fits. Football checks only; nothing here feeds a try."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scorer"))

import numpy as np
import paths  # noqa: E402  (seals the vault, finds the data)
import polars as pl

c = pl.col
DRAWS, SEED = 2000, 2026


def table(name: str) -> pl.DataFrame:
    return pl.read_parquet(paths.BUILD / f"{name}.parquet")


def partition(folder: Path, seasons) -> pl.DataFrame:
    out = []
    for s in seasons:
        for f in sorted((folder / f"season={s}").glob("*.parquet")):
            out.append(pl.scan_parquet(f).filter(c("season") == s).collect())
    return pl.concat(out, how="diagonal_relaxed")


def man_flags(seasons) -> pl.DataFrame:
    """game_id, play_id, man (1/0) for every play with a coverage label."""
    p = partition(paths.DATA / "tables" / "play" / "participation", seasons)
    man = pl.when(c("defense_man_zone_type") == "MAN_COVERAGE").then(1.0).when(c("defense_man_zone_type") == "ZONE_COVERAGE").then(0.0)
    return p.select("game_id", c("play_id").cast(pl.Int64), man=man).filter(c("man").is_not_null()).unique(["game_id", "play_id"], keep="first", maintain_order=True)


def boot(groups, stat, draws: int = DRAWS) -> tuple[float, float, float]:
    """(estimate, 5%, 95%). `stat(weights)` takes one weight per row; groups are drawn whole."""
    u, inv = np.unique(np.asarray(groups).astype(str), return_inverse=True)
    rng = np.random.default_rng(SEED)
    bs = [stat(rng.multinomial(len(u), np.full(len(u), 1 / len(u)))[inv].astype(float)) for _ in range(draws)]
    lo, hi = np.nanquantile(bs, [0.05, 0.95])
    return float(stat(np.ones(len(inv)))), float(lo), float(hi)


def wls(X: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Weighted least squares with an intercept; returns [intercept, slopes...]."""
    A = np.column_stack([np.ones(len(y)), X])
    s = np.sqrt(w)
    return np.linalg.lstsq(A * s[:, None], y * s, rcond=None)[0]


def fmt(r, unit: str = "", d: int = 3) -> str:
    return f"{r[0]:+.{d}f}{unit} (90% {r[1]:+.{d}f} to {r[2]:+.{d}f})"
