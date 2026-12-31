"""Which weeks are open: the vault rolls week by week (decisions 0157, 0158; VALIDATION.md §1).

When every game of a week of the current season (``config.seasons.live``) is played, the same week
of last season (``config.seasons.vault``) opens. Playoff rounds match by game type, not week number.
Everything after the last open week is sealed; earlier seasons are always open.

Worked out from the schedule's game types and dates only, never from scores. It fails shut:

- a week counts as played from the day after its last game (dates are US Eastern);
- the schedule must have been downloaded after that last game, so a postponed game shows its new
  date (a missing or stale schedule opens nothing);
- weeks open in order, so one unplayed game also holds back every later week;
- a playoff round opens only with all its games listed.

``window(today)`` is the shared answer. Pass a ``schedule`` frame (``season, game_type, week,
gameday``) and the date it was ``fetched`` to get it without reading any file (the tests do).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import polars as pl

from pcf.config import get_config

__all__ = ["Window", "is_open", "last_open", "today_et", "window"]

c = pl.col
EASTERN = ZoneInfo("America/New_York")
PLAYOFFS = {"WC": 6, "DIV": 4, "CON": 2, "SB": 1}  # games per round since 2020
COLUMNS = ["season", "game_type", "week", "gameday"]


@dataclass(frozen=True)
class Window:
    """What is open on one day."""

    vault: int  # the season that opens week by week
    week: int  # its last open week; 0 when none is
    full: bool  # all of it is open (the current season's Super Bowl is played)
    before: int | None = None  # the last week of the season before `vault`, when known

    @property
    def last_full(self) -> int:
        """The last season that is open from start to finish."""
        return self.vault if self.full else self.vault - 1

    @property
    def last(self) -> tuple[int, int | None]:
        """The last open (season, week). The week is None if the schedule can't name it."""
        return (self.vault, self.week) if self.week else (self.vault - 1, self.before)

    def is_open(self, season: int, week: int | None = None) -> bool:
        """Whether that week is open; with no week, whether the whole season is."""
        if season != self.vault:
            return season < self.vault
        return self.full or (week is not None and 1 <= week <= self.week)

    def describe(self) -> str:
        if self.full:
            return f"all of {self.vault} is open"
        if not self.week:
            return f"all of {self.vault} is sealed"
        return f"{self.vault} is open through week {self.week}"


def today_et() -> date:
    return datetime.now(EASTERN).date()


def _paths() -> tuple[Path, Path]:
    root = get_config().zone("raw") / "nflverse"
    return root / "schedules" / "games.parquet", root / "_manifest"


def _fetched(manifest: Path) -> date | None:
    """The Eastern date of the latest download of the schedule file, from the manifest."""
    for path in sorted(manifest.glob("*_schedules.parquet"), reverse=True):
        rows = pl.read_parquet(path, columns=["run_at", "dataset", "stored"])
        rows = rows.filter((c("dataset") == "schedules") & c("stored"))
        if rows.height:
            return rows["run_at"].max().astimezone(EASTERN).date()
    return None


@lru_cache(maxsize=4)
def _read(path: Path, manifest: Path, stamp: int) -> tuple[pl.DataFrame, date | None]:
    return pl.read_parquet(path, columns=COLUMNS), _fetched(manifest)


def _load() -> tuple[pl.DataFrame | None, date | None]:
    """The raw schedule's four columns and its download date; (None, None) if unreadable."""
    try:
        path, manifest = _paths()
        return _read(path, manifest, path.stat().st_mtime_ns)
    except (OSError, pl.exceptions.PolarsError):
        return None, None


def _rounds(schedule: pl.DataFrame, season: int) -> pl.DataFrame:
    """One row per round of `season`: its week, game count and last game date (null if any
    game has no date)."""
    day = c("gameday")
    if schedule.schema["gameday"] != pl.Date:
        day = day.str.to_date("%Y-%m-%d", strict=False)
    return (
        schedule.filter(c("season") == season)
        .with_columns(day=day)
        .group_by("game_type", "week")
        .agg(
            games=pl.len(),
            last=pl.when(c("day").null_count() == 0).then(c("day").max()),
        )
    )


def window(
    today: date, schedule: pl.DataFrame | None = None, fetched: date | None = None
) -> Window:
    """What is open on `today`. Without `schedule`, the built data folder's raw schedule."""
    seasons = get_config().seasons
    vault, live = seasons.vault, seasons.live
    if schedule is None:
        schedule, fetched = _load()
    if schedule is None or fetched is None:
        return Window(vault, 0, False)

    earlier = schedule.filter(c("season") == vault - 1)["week"].max()
    now = _rounds(schedule, live)
    then = _rounds(schedule, vault)
    order = [("REG", n) for n in range(1, _last_reg(now) + 1)] + [(t, None) for t in PLAYOFFS]
    opened, full = 0, False
    for game_type, number in order:
        this = now.filter(c("game_type") == game_type)
        that = then.filter(c("game_type") == game_type)
        if number is not None:
            this = this.filter(c("week") == number)
            that = that.filter(c("week") == number)
        if this.height != 1 or that.height != 1:
            break
        _, _, games, last = this.row(0)
        if games < PLAYOFFS.get(game_type, 1) or last is None or last >= min(today, fetched):
            break
        opened = that["week"][0]
        full = game_type == "SB"
    return Window(vault, opened, full, earlier)


def _last_reg(rounds: pl.DataFrame) -> int:
    return rounds.filter(c("game_type") == "REG")["week"].max() or 0


def is_open(
    season: int,
    week: int | None,
    today: date,
    schedule: pl.DataFrame | None = None,
    fetched: date | None = None,
) -> bool:
    return window(today, schedule, fetched).is_open(season, week)


def last_open(
    today: date, schedule: pl.DataFrame | None = None, fetched: date | None = None
) -> tuple[int, int | None]:
    return window(today, schedule, fetched).last
