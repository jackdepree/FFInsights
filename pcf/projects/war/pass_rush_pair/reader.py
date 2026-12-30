"""The only way these scripts read season data (RULES.md, decision 0157; the pattern of
retro/close_calls/reader.py). PR_NEW=2024 (default): development, nothing of 2025 is opened.
PR_NEW=2025: the one held-out read; 2025 keeps regular-season weeks 1-16 only."""

from __future__ import annotations

import glob
import os
from pathlib import Path

import polars as pl

NEW = int(os.environ.get("PR_NEW", "2024"))
if NEW not in (2024, 2025):
    raise RuntimeError(f"PR_NEW must be 2024 or 2025, not {NEW}")
DATA = Path(os.environ["PCF_DATA_DIR"])
c = pl.col


class SealError(RuntimeError):
    pass


def last_open(season: int) -> int:
    """The last open week of a season: all of it up to 2024, weeks 1-16 of 2025."""
    if season > NEW:
        raise SealError(f"season {season} is not open in this run")
    return 16 if season == 2025 else 99


def season_rows(path: str, season: int, columns: list[str], rename: dict[str, str] | None = None) -> pl.DataFrame:
    """One season's folder under `path`, cut to its open weeks. The week comes from `week` or game_id."""
    last = last_open(season)
    files = sorted(glob.glob(str(DATA / path / f"season={season}" / "**" / "*.parquet"), recursive=True))
    if not files or "vault" in path or "pfr_season" in path:
        raise SealError(f"can't read {path} {season}")
    lf = pl.concat([pl.scan_parquet(f) for f in files], how="diagonal_relaxed")
    if rename:
        lf = lf.rename(rename, strict=False)
    names = lf.collect_schema().names()
    week = c("week").cast(pl.Int32) if "week" in names else c("game_id").str.slice(5, 2).cast(pl.Int32)
    lf = lf.filter(week <= last)
    for k in ("season_type", "game_type"):
        if k in names:
            lf = lf.filter(c(k) == "REG")
            break
    else:
        if season == 2025 and "week" not in names:
            lf = lf.filter(week <= 16)
    return lf.select(columns).collect()
