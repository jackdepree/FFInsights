# ruff: noqa: E501
"""Night batch N26: shared pieces. Rules: N26_bets.md (committed first). Run from pcf/ with PYTHONPATH=src and
PCF_DATA_DIR pointing at the main checkout's data (reads only; this batch's caches go to N24_SCRATCH)."""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from n17_common import LAST, Out, c, data_dir  # noqa: E402,F401  (imports seal())
from pcf.composites.player_opportunity import model as M  # noqa: E402

SEED = 20261221
COPIES = 19
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def gain(ea, eb, cluster, season, seed: int = SEED):
    """Share of b's loss that a removes, 90% interval (clusters resampled), and per season."""
    ea, eb, cluster, season = (np.asarray(x) for x in (ea, eb, cluster, season))
    g, lo, hi = M.gain(ea, eb, cluster, seed)
    return g, lo, hi, M.by_season(ea, eb, season)


def txt(g) -> str:
    return f"{pct(g[0])} (90% {pct(g[1])} to {pct(g[2])})"


def seas(by: dict) -> str:
    pos = sum(v > 0 for v in by.values())
    return " ".join(f"{s % 100:02d}:{100 * v:+.2f}" for s, v in sorted(by.items())) + f"  ({pos} of {len(by)} positive)"


def keep(out: Out, test: str, g) -> None:
    out.season(test, {s: 100 * v for s, v in g[3].items()})
