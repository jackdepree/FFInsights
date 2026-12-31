"""Combine 40 times by role (2012-2024 medians) and the speed and burst they become (../RULES_V3.md)."""

from __future__ import annotations

import numpy as np
import polars as pl
from real import DATA

ROLES = dict(
    edge=["EDGE", "DE", "OLB"],
    interior=["DT", "DL"],
    linebacker=["LB", "ILB"],
    tackle=["OT"],
    guard_center=["C", "G", "OG"],
    back=["RB"],
)
TAU = 1.4  # s to reach top speed from rest


def forty() -> dict:
    c = pl.read_parquet(sorted((DATA / "raw/nflverse/combine").rglob("*.parquet")))
    c = c.filter(pl.col("season").is_between(2012, 2024) & pl.col("forty").is_not_null())
    return {
        role: float(np.median(c.filter(pl.col("pos").is_in(pos))["forty"]))
        for role, pos in ROLES.items()
    }


def motion(t40: float) -> tuple[float, float]:
    """Top speed (yd/s) and burst (yd/s²): constant burst for TAU s, then top speed, 40 yd in t40."""
    top = 40 / (t40 - TAU / 2)
    return top, top / TAU


if __name__ == "__main__":
    for role, t in forty().items():
        v, a = motion(t)
        print(f"{role:13} 40 {t:.3f}s  top {v:.2f} yd/s  burst {a:.2f}  10yd {np.sqrt(20 / a):.2f}s")
