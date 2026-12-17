"""Old against new forecasts, row by row (the files `consumers.py` saved).

    python compare.py qb <old> <new>
    python compare.py oq <old> <new>
    python compare.py stab <old> <new>

A gain is the share of the old forecast's weighted squared error that the new one removes (positive
favours the new), with a 90% interval from resampled players or teams.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
PRED = Path(__file__).resolve().parents[3] / "data" / "interim" / "expectation_audit" / "pred"


def gain(y, w, old, new, ids, draws: int = 2000) -> str:
    """1 - SSE(new)/SSE(old) with a 90% interval over resampled `ids`."""
    m = np.isfinite(y) & np.isfinite(old) & np.isfinite(new) & np.isfinite(w)
    y, w, old, new = y[m], w[m], old[m], new[m]
    _, ix = np.unique(np.asarray(ids)[m], return_inverse=True)
    a = np.bincount(ix, w * (y - old) ** 2)
    b = np.bincount(ix, w * (y - new) ** 2)
    rng = np.random.default_rng(0)
    pick = rng.integers(0, len(a), (draws, len(a)))
    lo, hi = np.quantile(1 - b[pick].sum(1) / a[pick].sum(1), [0.05, 0.95])
    moved = float(np.average(np.abs(new - old), weights=w))
    spread = float(np.sqrt(np.average((y - old) ** 2, weights=w)))
    return (
        f"{1 - b.sum() / a.sum():+.3%} (90% {lo:+.3%} to {hi:+.3%}); n {m.sum()}; "
        f"mean move {moved / spread:.2%} of the old error's size"
    )


def read(name: str) -> pl.DataFrame:
    return pl.read_parquet(PRED / f"{name}.parquet")


def pair(name: str, old: str, new: str, keys: list[str], part: str = "") -> pl.DataFrame:
    tail = f"_{part}" if part else ""
    a = read(f"{name}_{old}{tail}")
    b = read(f"{name}_{new}{tail}")
    assert a.height == b.height, (name, a.height, b.height)
    return a.join(b, on=keys, suffix="_new", how="inner", validate="1:1")


def qb(old: str, new: str) -> None:
    j = pair("qb", old, new, ["season", "id"], "season")
    print("next season (context rungs use receivers' yards after catch over expected)")
    for r in ("r1", "r2", "r4"):
        print(
            f"  {r}:",
            gain(*(j[x].to_numpy() for x in ("y", "w", r, f"{r}_new")), j["id"].to_numpy()),
        )
    m = np.isfinite(j["r1"].to_numpy()) & np.isfinite(j["r2"].to_numpy())
    f = j.filter(pl.Series(m))
    for lab, col in (("old", "r2"), ("new", "r2_new")):
        print(
            f"  the context rung against rung 1, {lab}:",
            gain(*(f[x].to_numpy() for x in ("y", "w", "r1", col)), f["id"].to_numpy()),
        )
    for part in ("next", "rest"):
        j = pair("qb", old, new, ["season", "week", "game_id", "id", "posteam"], part)
        for r in ("r1", "r2", "r3"):
            same = np.allclose(j[r].to_numpy(), j[f"{r}_new"].to_numpy(), equal_nan=True)
            print(f"in season, {part} {r}: identical {same}")


if __name__ == "__main__":
    {"qb": qb}[sys.argv[1]](sys.argv[2], sys.argv[3])
