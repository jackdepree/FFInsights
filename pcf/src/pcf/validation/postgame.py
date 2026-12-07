"""The harness's post-game mode (I62, decision 0082): experts that describe plays that happened.

A pre-kickoff model predicts at a weekly run before its game (`splits.py`). A post-game expert
speaks at the first weekly run **after** the game, once what it reads is out. It keeps its own
runner (its grain is a play, and it refits by season), and takes these two pieces from here:

- `after_game(calendar, lag)`: each game's `as_of`, the first weekly run at least `lag` after
  kickoff (`MORNING_AFTER` for the play-by-play, `CHARTED` for FTN's charting).
- `assert_known(rows, known, at)`: every training row was known by `at`, the first `as_of` the
  fitted model speaks at (leakage check 7 for post-game experts).

Seasons still go through `backtest.check_seasons` (the vault), and comparisons through `compare`.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import polars as pl

from pcf.data.timeline import Calendar
from pcf.data.timeline.moments import runs

c = pl.col
MORNING_AFTER = timedelta(days=1)  # the play-by-play and snaps (participation-live)
CHARTED = timedelta(days=14)  # FTN's charting (participation-late, context-live)


def after_game(cal: Calendar, lag: timedelta) -> pl.DataFrame:
    """game_id, as_of: the first weekly run at least `lag` after each game's kickoff (null for a
    game with no run that late yet)."""
    r = runs(cal).select("at").sort("at")
    games = cal.games.select("game_id", "kickoff").with_columns(known=c("kickoff") + lag)
    out = games.sort("known").join_asof(r, left_on="known", right_on="at", strategy="forward")
    return out.select("game_id", as_of="at")


def assert_known(rows: pl.DataFrame, known: pl.Expr, at: datetime, name: str = "") -> None:
    """Raise if any training row wasn't known by `at`. A row with no known time counts as late."""
    late = rows.filter((known > at).fill_null(True)).height
    if late:
        raise ValueError(f"{name or 'post-game'}: {late} training rows weren't known by {at}")
