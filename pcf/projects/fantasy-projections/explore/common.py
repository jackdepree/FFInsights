"""Shared pieces of the fantasy-projections exploration. Run each script from `pcf/` with
`uv run python projects/fantasy-projections/explore/NN_name.py`.

Data is read from PCF_DATA_DIR (set it if this checkout has no data, e.g. a git worktree).
Nothing here writes to the data folder's outputs or MLflow; the cache is `CACHE`.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import polars as pl

from pcf.validation.compare import block_interval

c = pl.col
HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("FP_CACHE", HERE.parents[2] / "data" / "interim" / "fp_explore"))
CACHE.mkdir(parents=True, exist_ok=True)
KEYS = ["gsis_id", "game_id"]
POSITIONS = ("QB", "RB", "WR", "TE")
ALL_SEASONS = [2019, 2020, 2021, 2022, 2023, 2024]  # 2025 is the vault: never read
TEST = [2022, 2023, 2024]
HALF_LIFE = 4.0
LEVELS = (0.1, 0.5, 0.9)


def save(df: pl.DataFrame, name: str) -> None:
    df.write_parquet(CACHE / f"{name}.parquet")


def load(name: str) -> pl.DataFrame:
    return pl.read_parquet(CACHE / f"{name}.parquet")


def pinball_np(y: np.ndarray, q10, q50, q90) -> np.ndarray:
    """The range score per row: the mean pinball loss of q10, q50 and q90, in points."""
    out = 0.0
    for q, lvl in zip((q10, q50, q90), LEVELS, strict=True):
        d = y - q
        out = out + np.maximum(lvl * d, (lvl - 1) * d)
    return out / 3


def with_loss(df: pl.DataFrame) -> pl.DataFrame:
    """Add `loss` (range score) and `cover` (inside q10-q90) to rows with y, q10, q50, q90."""
    y = df["y"].to_numpy()
    q = [df[n].to_numpy() for n in ("q10", "q50", "q90")]
    return df.with_columns(
        loss=pl.Series(pinball_np(y, *q)),
        cover=pl.Series(((y >= q[0]) & (y <= q[2])).astype(float)),
    )


def compare(a: pl.DataFrame, b: pl.DataFrame, value: str = "loss") -> dict:
    """a against b on the rows both have, resampling whole weeks. `gain` is the % of b's score a
    removes (positive: a is better); lo and hi are its 90% interval."""
    j = a.select(*KEYS, "week_id", value).join(
        b.select(*KEYS, other=value), on=KEYS, how="inner"
    )
    per = j.group_by("week_id").agg(
        d=(c("other") - c(value)).sum(), n=pl.len(), base=c("other").sum()
    ).sort("week_id")
    d, n = per["d"].to_numpy(), per["n"].to_numpy().astype(float)
    lo, hi = block_interval(d, n, seed=0)
    base = per["base"].sum() / n.sum()
    mean = d.sum() / n.sum()
    return {
        "rows": int(n.sum()),
        "gain": 100 * mean / base,
        "lo": 100 * lo / base,
        "hi": 100 * hi / base,
    }


def fmt(cmp: dict) -> str:
    return f"{cmp['gain']:+.2f}% ({cmp['lo']:+.2f} to {cmp['hi']:+.2f})"


def season_gains(a: pl.DataFrame, b: pl.DataFrame) -> dict[int, float]:
    return {
        s: round(compare(a.filter(c("season") == s), b)["gain"], 2)
        for s in sorted(a["season"].unique().to_list())
    }
