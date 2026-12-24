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
from pcf.core.seal import seal
from pcf.products.fantasy_projections import bar, ranges

setup_logging()
seal()  # a script read of a vault-season row raises (decision 0079)
READ = Path(os.environ.get("PCF_READ_DATA") or get_config().data_dir)
CACHE = get_config().data_dir / "interim" / "fp_build"
CACHE.mkdir(parents=True, exist_ok=True)
SEASONS = [2019, 2020, 2021, 2022, 2023, 2024]  # 2025 is the vault: never read here
TEST = [2022, 2023, 2024]


def save(df: pl.DataFrame, name: str) -> None:
    df.write_parquet(CACHE / f"{name}.parquet")


def load(name: str) -> pl.DataFrame:
    return pl.read_parquet(CACHE / f"{name}.parquet")


def scored(name: str, frame: pl.DataFrame) -> pl.DataFrame:
    """A model's ranges (the method chosen walk-forward) and range score, cached. `name` is a
    saved `mean_<name>` file, or a column of the frame."""
    path = CACHE / f"scored_{name}.parquet"
    if path.exists():
        return pl.read_parquet(path)
    if name in frame.columns:
        pred = frame.select("gsis_id", "game_id", mean=pl.col(name))
    else:
        pred = load(f"mean_{name}")
    out = ranges.with_both(pred, frame, SEASONS)["chosen"]
    out.write_parquet(path)
    return out


def views(frame: pl.DataFrame) -> dict[str, pl.DataFrame]:
    """The rows each result is read on (keys)."""
    main = bar.yardstick(frame)
    info = frame.join(main, on=["gsis_id", "game_id"], how="semi")
    wider = frame.filter(
        pl.col("ecr_rank").is_not_null() & pl.col("y").is_not_null() & pl.col("season").is_in(TEST)
    )
    cuts = {
        "yardstick": pl.lit(True),
        "QB": pl.col("position") == "QB",
        "ECR top 36": pl.col("ecr_rank") <= 36,
        "departure": pl.col("g_depart").fill_null(False),
    }
    out = {k: info.filter(e).select("gsis_id", "game_id") for k, e in cuts.items()}
    out["with Thu-Sat games"] = wider.select("gsis_id", "game_id")
    out["earlier 2019-21"] = frame.filter(
        pl.col("y").is_not_null() & pl.col("season").is_in([2019, 2020, 2021])
    ).select("gsis_id", "game_id")
    return out
