"""The week-by-week vault lock (decision 0158), on made-up schedules."""

from __future__ import annotations

from datetime import UTC, date, datetime

import polars as pl
import pytest

from pcf.config import get_config
from pcf.core import vault

from . import vault_world as W

c = pl.col


def _window(today: date = W.TODAY, schedule: pl.DataFrame | None = None, fetched=None):
    schedule = W.schedule() if schedule is None else schedule
    return vault.window(today, schedule, fetched or today)


def _move(schedule: pl.DataFrame, season: int, week: int, day: str | None) -> pl.DataFrame:
    """Move that week's Thursday game to `day` (a postponement)."""
    hit = (c("season") == season) & (c("week") == week) & (c("game_type") == "REG")
    first = hit & (c("gameday") == c("gameday").filter(hit).min())
    return schedule.with_columns(
        gameday=pl.when(first).then(pl.lit(day, pl.String)).otherwise(c("gameday"))
    )


def test_the_config_names_the_vault_and_live_seasons():
    s = get_config().seasons
    assert (s.vault, s.live) == (2025, 2026)


def test_today_week_16_is_open_and_week_17_and_2026_are_not():
    w = _window()
    assert w.last == (2025, 16) and not w.full and w.last_full == 2024
    assert w.is_open(2025, 16) and w.is_open(2024, 22) and w.is_open(2024)
    for season, week in [(2025, 17), (2025, 19), (2025, None), (2025, 0), (2026, 1), (2026, 16)]:
        assert not w.is_open(season, week), (season, week)
    assert vault.is_open(2025, 16, W.TODAY, W.schedule(), W.TODAY)
    assert vault.last_open(W.TODAY, W.schedule(), W.TODAY) == (2025, 16)


def test_a_week_with_a_game_still_to_play_is_shut():
    assert _window(date(2026, 12, 28)).last == (2025, 15)  # Monday night not yet played


def test_nothing_is_open_before_the_season():
    w = _window(date(2026, 9, 1))
    assert w.week == 0 and w.last == (2024, 22)
    assert not w.is_open(2025, 1) and w.is_open(2024, 1)


def test_a_postponed_game_holds_its_week_and_every_later_one():
    moved = _move(W.schedule(), 2026, 10, "2026-12-30")
    assert _window(schedule=moved).week == 9
    assert _window(date(2026, 12, 30), moved).week == 9
    assert _window(date(2026, 12, 31), moved).week == 16


def test_a_game_with_no_date_keeps_its_week_shut():
    assert _window(schedule=_move(W.schedule(), 2026, 16, None)).week == 15


@pytest.mark.parametrize(
    ("today", "week"),
    [
        (date(2027, 1, 11), 17),  # week 18's last game is that night
        (date(2027, 1, 12), 18),
        (date(2027, 1, 19), 19),  # wild card played
        (date(2027, 1, 26), 20),
        (date(2027, 2, 2), 21),
    ],
)
def test_playoff_rounds_open_by_game_type(today, week):
    assert _window(today).week == week
    renumbered = _window(today, W.schedule(playoff_shift=1))
    assert renumbered.week == week and not renumbered.full


def test_a_partly_listed_playoff_round_stays_shut():
    s = W.schedule()
    wc = (c("season") == 2026) & (c("game_type") == "WC")
    short = pl.concat([s.filter(~wc), s.filter(wc).head(4)])
    assert _window(date(2027, 1, 25), short).week == 18


@pytest.mark.parametrize("today", [date(2027, 2, 9), W.AFTER_SEASON, date(2027, 8, 1)])
def test_after_the_super_bowl_all_of_the_vault_season_is_open(today):
    w = _window(today)
    assert w.full and w.last_full == 2025
    assert w.is_open(2025) and w.is_open(2025, 0) and not w.is_open(2026, 1)


def test_a_missing_or_stale_schedule_fails_shut():
    assert vault.window(W.TODAY, W.schedule(), None).week == 0
    assert _window(W.AFTER_SEASON, fetched=date(2026, 12, 28)).week == 15  # old download
    assert _window(W.AFTER_SEASON, W.schedule().filter(c("season") != 2026)).week == 0
    assert _window(W.AFTER_SEASON, W.schedule().filter(c("season") != 2025)).week == 0


def test_it_reads_the_raw_schedule_and_its_download_date(tmp_path, monkeypatch):
    path, manifest = tmp_path / "games.parquet", tmp_path / "_manifest"
    monkeypatch.setattr(vault, "_paths", lambda: (path, manifest))
    assert vault.window(W.TODAY).week == 0  # no file

    W.schedule().write_parquet(path)
    assert vault.window(W.TODAY).week == 0  # no record of when it was downloaded

    manifest.mkdir()
    pl.DataFrame(
        {
            "run_at": [datetime(2026, 12, 29, 15, tzinfo=UTC)],
            "dataset": ["schedules"],
            "stored": [True],
        }
    ).write_parquet(manifest / "20261229T150000Z_schedules.parquet")
    vault._read.cache_clear()
    assert vault.window(W.TODAY).week == 16
