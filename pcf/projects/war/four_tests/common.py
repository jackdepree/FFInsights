# ruff: noqa: E501
"""The four tests' shared reads (FOUR_TESTS_RULES.md): war's frames and the board's season values.
Nothing is saved outside the scratch folder given by FOUR_SCRATCH."""

from __future__ import annotations

import os
import pickle
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.war import data as D
from pcf.experts.war import ratings as R

c = pl.col
WAR_RUN, VOE_RUN = "2793e2786d7645f1a76142f18ca3629c", "dbad2fdd4a5d4363808b90ba7ce8955f"
SCRATCH = Path(os.environ["FOUR_SCRATCH"])


def saved(expert: str, run: str, name: str = "history") -> pl.DataFrame:
    return pl.read_parquet(get_config().zone("outputs") / expert / run / f"{name}.parquet")


def frames() -> D.Frames:
    path = SCRATCH / "frames.pkl"
    if path.exists():
        with path.open("rb") as fh:
            return pickle.load(fh)
    seal()
    f = D.frames()
    with path.open("wb") as fh:
        pickle.dump(f, fh)
    return f


def rank_z(d: pl.DataFrame, col: str, by=("season", "grp")) -> pl.Series:
    """Normal score of the rank within position and season."""
    from scipy.stats import norm

    r = d.select(((c(col).rank().over(*by) - 0.5) / pl.len().over(*by)).alias("r"))["r"].to_numpy()
    return pl.Series(f"z_{col}", norm.ppf(r))


def boot_counts(cluster: np.ndarray, draws: int = 2000, seed: int = 1):
    """(codes, draws x clusters counts) for resampling players whole."""
    _, ix = np.unique(cluster, return_inverse=True)
    n = ix.max() + 1
    rng = np.random.default_rng(seed)
    return ix, rng.multinomial(n, np.full(n, 1 / n), size=draws).astype(float)


__all__ = ["D", "R", "WAR_RUN", "VOE_RUN", "SCRATCH", "saved", "frames", "rank_z", "boot_counts", "c"]
