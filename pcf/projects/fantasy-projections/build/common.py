"""Shared settings of the build scripts. Run each from `pcf/`:

    uv run python projects/fantasy-projections/build/NN_name.py

Tables and saved histories are read from `--data` / PCF_READ_DATA (a worktree points it at the
main checkout; nothing is written there). Everything written goes under this checkout's data
folder.
"""

from __future__ import annotations

import os
from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.core.log import setup_logging

setup_logging()
READ = Path(os.environ.get("PCF_READ_DATA") or get_config().data_dir)
CACHE = get_config().data_dir / "interim" / "fp_build"
CACHE.mkdir(parents=True, exist_ok=True)
SEASONS = [2019, 2020, 2021, 2022, 2023, 2024]  # 2025 is the vault: never read here
TEST = [2022, 2023, 2024]


def save(df: pl.DataFrame, name: str) -> None:
    df.write_parquet(CACHE / f"{name}.parquet")


def load(name: str) -> pl.DataFrame:
    return pl.read_parquet(CACHE / f"{name}.parquet")
