"""The only way the close-calls scripts reach the new season (RULES.md, decision 0157).

"New season" is 2025 for the real run and 2024 for the dry run. It is read from the environment
variable CC_NEW and defaults to 2024, so 2025 is only read when a run asks for it.

Kept: every row of an earlier season, and the new season's regular-season rows with week 1-16.
Dropped at the read: everything else. A new-season row with no week (a season total) raises.
"""

from __future__ import annotations

import glob
import os
from pathlib import Path

import polars as pl

MODE = os.environ.get("CC_NEW", "2024")
if MODE not in ("old", "2024", "2025"):
    raise RuntimeError(f"CC_NEW must be old, 2024 (dry run) or 2025, not {MODE}")
# "old" reproduces first results: every season to 2024 in full, no 2025 row
NEW, LAST_WEEK = (2025, 0) if MODE == "old" else (int(MODE), 16)
DATA = Path(os.environ.get("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data"))
BANNED = ("pfr_season", "_backup", "vault")

c = pl.col


class SealError(RuntimeError):
    pass


def _season(names: list[str]) -> pl.Expr:
    if "season" in names:
        return c("season").cast(pl.Int32)
    return c("game_id").str.slice(0, 4).cast(pl.Int32)


def _week(names: list[str]) -> pl.Expr:
    if "week" in names:
        return c("week").cast(pl.Int32, strict=False)
    if "game_id" in names:
        return c("game_id").str.slice(5, 2).cast(pl.Int32, strict=False)
    return pl.lit(None, pl.Int32)


def keep(frame: pl.LazyFrame | pl.DataFrame, new: int = NEW, last: int = LAST_WEEK) -> pl.DataFrame:
    """The frame's open rows. Raises SealError on a new-season row with no week."""
    lf = frame.lazy()
    names = lf.collect_schema().names()
    if "season" not in names and "game_id" not in names:
        raise SealError("no season or game_id column: the loader can't tell what is open")
    season, week = _season(names), _week(names)
    kind = next((k for k in ("season_type", "game_type") if k in names), None)
    regular = pl.lit(True) if kind is None else (c(kind) == "REG")
    total = week.is_null() | (week == 0)
    if last == 0:
        return lf.filter(season < new).collect()
    is_open = (season < new) | ((season == new) & (total | (regular & (week <= last))))
    out = lf.filter(is_open).collect()
    bad = out.filter((season == new) & total)
    if bad.height:
        raise SealError(f"{bad.height} season-level {new} rows: a season total includes sealed weeks")
    return out


def _files(path: str) -> list[str]:
    if any(b in path.lower() for b in BANNED):
        raise SealError(f"never read: {path}")
    p = DATA / path
    if p.is_file():
        return [str(p)]
    return sorted(glob.glob(str(p / "**" / "*.parquet"), recursive=True))


def _season_of(path: str) -> int | None:
    for part in Path(path).parts:
        if part.startswith("season="):
            return int(part.split("=")[1])
    return None


def read(path: str, columns: list[str] | None = None, first: int | None = None, rename: dict[str, str] | None = None) -> pl.DataFrame:
    """Open rows of every parquet file under `path` (relative to the data folder).

    Files in a later season's folder are not opened at all. `columns` are chosen after the filter
    (the filter needs its own columns); `rename` is applied before it (e.g. nflverse_game_id).
    """
    out = []
    for f in _files(path):
        s = _season_of(f)
        if s is not None and (s > NEW or (s == NEW and LAST_WEEK == 0) or (first is not None and s < first)):
            continue
        lf = pl.scan_parquet(f)
        if rename:
            lf = lf.rename(rename, strict=False)
        names = lf.collect_schema().names()
        if columns is not None:
            need = [k for k in ("season", "week", "season_type", "game_type", "game_id") if k in names]
            lf = lf.select(list(dict.fromkeys([*[k for k in columns if k in names], *need])))
        d = keep(lf)
        if first is not None:
            d = d.filter(_season(d.columns) >= first)
        if columns is not None:
            d = d.select([k for k in columns if k in d.columns])
        out.append(d)
    if not out:
        raise FileNotFoundError(path)
    return pl.concat(out, how="diagonal_relaxed")


def table(name: str, columns: list[str] | None = None, first: int | None = None) -> pl.DataFrame:
    """A built table, e.g. table("play/pbp")."""
    return read(f"tables/{name}", columns, first)


def raw(source: str, columns: list[str] | None = None, first: int | None = None, rename: dict[str, str] | None = None) -> pl.DataFrame:
    """A raw nflverse source, e.g. raw("pbp"). Participation needs rename={"nflverse_game_id": "game_id"}."""
    return read(f"raw/nflverse/{source}", columns, first, rename)


def schedule(columns: list[str] | None = None) -> pl.DataFrame:
    """nflverse's one-file schedule: results, lines, coaches, QBs."""
    return raw("schedules", columns)


def facts(path: str, columns: list[str], year: str | None = None) -> pl.DataFrame:
    """A file with no game rows (players, contracts). With `year`, only facts dated at or before the new
    season. Contract history columns are refused: they are a current snapshot."""
    if any(k.endswith("_history") for k in columns):
        raise SealError("history columns are a current snapshot")
    lf = pl.concat([pl.scan_parquet(f).select(columns) for f in _files(path)], how="diagonal_relaxed")
    if year is not None:
        lf = lf.filter(c(year) <= NEW)
    return lf.collect()
