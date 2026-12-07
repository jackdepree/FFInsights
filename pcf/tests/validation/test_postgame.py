"""The post-game mode (decision 0082)."""

from datetime import UTC, datetime

import polars as pl
import pytest

from pcf.validation import postgame


def test_assert_known_raises_on_a_late_or_unknown_row():
    at = datetime(2024, 9, 10, tzinfo=UTC)
    ok = pl.DataFrame({"known_at": [datetime(2024, 9, 1, tzinfo=UTC), at]})
    postgame.assert_known(ok, pl.col("known_at"), at)
    for bad in (datetime(2024, 9, 11, tzinfo=UTC), None):
        rows = pl.DataFrame({"known_at": [bad]}, schema={"known_at": pl.Datetime("us", "UTC")})
        with pytest.raises(ValueError, match="weren't known"):
            postgame.assert_known(rows, pl.col("known_at"), at, "x")


def test_after_game_is_the_first_run_at_least_the_lag_after_kickoff(monkeypatch):
    days = [datetime(2024, 9, d, 10, tzinfo=UTC) for d in (10, 17, 24)]
    monkeypatch.setattr(postgame, "runs", lambda cal: pl.DataFrame({"at": days}))

    class Cal:
        games = pl.DataFrame(
            {
                "game_id": ["late", "early"],
                "kickoff": [
                    datetime(2024, 9, 16, 20, tzinfo=UTC),
                    datetime(2024, 9, 8, tzinfo=UTC),
                ],
            }
        )

    out = dict(postgame.after_game(Cal(), postgame.MORNING_AFTER).iter_rows())
    assert out == {"early": days[0], "late": days[2]}
