# ruff: noqa: E501, I001
"""Night batch N24 group 2: shared pieces (N24_g2_bets.md, committed first). Import before anything that reads data."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from n17_common import Out, read_to_last  # noqa: E402,F401  (importing it calls seal())
from n3b_common import boot_gain, fmt  # noqa: E402,F401

c = pl.col
LAST = 2024
SEED = 20261218
COPIES = 19
DRAWS = 2000
