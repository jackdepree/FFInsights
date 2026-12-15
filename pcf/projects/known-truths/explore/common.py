# ruff: noqa: E501, E731
"""Shared loaders for known-truths' exploration (2026-12-15). Seasons 1999-2024 only (the vault is sealed)."""

import glob

import numpy as np
import polars as pl

c = pl.col
RAW = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
LAST = 2024
FR = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX", "WSH": "WAS"}


def fr(x):
    return c(x).replace(FR)


def pbp(cols, seasons=range(1999, LAST + 1), reg_only=True):
    out = []
    for s in seasons:
        for f in glob.glob(RAW + f"pbp/season={s}/*.parquet"):
            q = pl.scan_parquet(f)
            have = q.collect_schema().names()
            q = q.select([x for x in cols if x in have] + (["season_type"] if "season_type" not in cols else []))
            if reg_only:
                q = q.filter(c("season_type") == "REG")
            out.append(q.collect())
    return pl.concat(out, how="diagonal_relaxed")


def games():
    return pl.scan_parquet(RAW + "schedules/games.parquet").filter(c("season") <= LAST).collect()


def season_glob(name, seasons):
    return pl.concat([pl.scan_parquet(f).collect() for s in seasons for f in glob.glob(RAW + f"{name}/season={s}/*.parquet")], how="diagonal_relaxed")


def group_sums(groups, *cols):
    """Per-group sums of each column (for resampling groups cheaply)."""
    u, inv = np.unique(groups, return_inverse=True)
    return [np.bincount(inv, weights=np.asarray(x, float), minlength=len(u)) for x in cols]


def boot_ratio(groups, num_cols, f, nb=2000, seed=1):
    """90% interval of f(*sums) where sums are group sums resampled with replacement."""
    S = group_sums(groups, *num_cols)
    rng = np.random.default_rng(seed)
    n = len(S[0])
    w = rng.multinomial(n, np.full(n, 1 / n), size=nb)
    vals = [f(*[(wi * s).sum() for s in S]) for wi in w]
    return np.percentile(vals, [5, 95])


def out(*a, **k):
    print(*a, **k, flush=True)
