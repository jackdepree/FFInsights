"""Shared loaders for older-seasons part two (PLAN2.md). Never reads 2025 or 2026."""

from __future__ import annotations

import os
import sys
from pathlib import Path

PCF = Path(__file__).resolve().parents[3]
os.environ.setdefault("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data")
for _v in ("POLARS_MAX_THREADS", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "4")
sys.path.insert(0, str(PCF / "src"))

import polars as pl  # noqa: E402

from pcf.core.seal import seal  # noqa: E402

seal()
c = pl.col
RAW = os.environ["PCF_DATA_DIR"] + "/raw/nflverse/"
FIRST, LAST = 2006, 2024
SEASONS = range(FIRST, LAST + 1)
FR = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX", "WSH": "WAS",
      "ARZ": "ARI", "BLT": "BAL", "CLV": "CLE", "HST": "HOU", "SL": "LA"}  # fmt: skip  (the last five: weekly rosters before 2016)
GROUP = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE",
         "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL",
         "LB": "LB", "ILB": "LB", "OLB": "LB", "MLB": "LB",
         "CB": "DB", "S": "DB", "FS": "DB", "SS": "DB", "DB": "DB", "SAF": "DB"}  # fmt: skip


def read(name: str, season: int, cols: list[str] | None = None) -> pl.DataFrame:
    assert FIRST <= season <= LAST, season
    q = pl.scan_parquet(f"{RAW}{name}/season={season}/*.parquet")
    if cols:
        q = q.select(cols)
    return q.collect()


def out(*a, **k):
    print(*a, **k, flush=True)
