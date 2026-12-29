"""A made-up schedule for the week-lock tests: dates and game types only, shaped like 2025 (vault)
and 2026 (live). Week 16 of 2026 ends on Monday 2026-12-28."""

from __future__ import annotations

from datetime import date, timedelta

import polars as pl
import pytest

from pcf.core import vault

TODAY = date(2026, 12, 29)
AFTER_SEASON = date(2027, 3, 1)
FIRST_THURSDAY = {2024: date(2024, 9, 5), 2025: date(2025, 9, 4), 2026: date(2026, 9, 10)}
ROUNDS = [("REG", n, 2) for n in range(1, 19)] + [
    ("WC", 19, 6),
    ("DIV", 20, 4),
    ("CON", 21, 2),
    ("SB", 22, 1),
]


def schedule(playoff_shift: int = 0) -> pl.DataFrame:
    """Each round's games on its Thursday and, the last one, the Monday after. `playoff_shift`
    renumbers the live season's playoff weeks, so only the game type can match them."""
    rows = []
    for season, first in FIRST_THURSDAY.items():
        for i, (game_type, week, games) in enumerate(ROUNDS):
            thursday = first + timedelta(weeks=i)
            if season == 2026 and game_type != "REG":
                week += playoff_shift
            for g in range(games):
                last = g == games - 1
                day = thursday + timedelta(days=4 if last else 0)
                rows.append((season, game_type, week, str(day)))
    return pl.DataFrame(
        rows,
        schema={"season": pl.Int32, "game_type": pl.String, "week": pl.Int32, "gameday": pl.String},
        orient="row",
    )


def use(monkeypatch: pytest.MonkeyPatch, today: date = TODAY, frame: pl.DataFrame | None = None):
    """Make the guard see `frame` (default: `schedule()`), downloaded `today`, on `today`."""
    frame = schedule() if frame is None else frame
    monkeypatch.setattr(vault, "today_et", lambda: today)
    monkeypatch.setattr(vault, "_load", lambda: (frame, today))
