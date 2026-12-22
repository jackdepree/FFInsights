"""The scorecard's interval: n whole weeks drawn from the backtest's same week numbers."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import polars as pl

from pcf.validation import ledger_score
from pcf.validation.ledger_score import against_close, interval, over, season_interval


def weeks(losses: dict[int, float], rows: int = 100) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "season": [2020] * len(losses),
            "week": list(losses),
            "rows": [rows] * len(losses),
            "loss": [v * rows for v in losses.values()],
        }
    )


def test_identical_weeks_give_a_point_interval():
    lo, hi = interval(weeks({1: 0.04, 2: 0.04, 3: 0.04}), [1, 2], seed=1)
    assert abs(lo - 0.04) < 1e-12 and abs(hi - 0.04) < 1e-12


def test_only_the_live_week_numbers_are_drawn():
    lo, hi = interval(weeks({1: 0.02, 2: 0.03, 17: 0.10}), [1, 2], seed=1)
    assert 0.02 <= lo <= hi <= 0.03


def test_more_weeks_give_a_narrower_interval():
    pool = pl.concat(
        weeks({w: 0.02 + 0.002 * ((w + s) % 5) for w in range(1, 19)}).with_columns(
            season=pl.lit(s)
        )
        for s in range(2016, 2025)
    )
    lo1, hi1 = interval(pool, [5], seed=1)
    lo8, hi8 = interval(pool, list(range(1, 9)), seed=1)
    assert hi8 - lo8 < hi1 - lo1


def seasons(levels: dict[int, float]) -> pl.DataFrame:
    """18 weeks a season, every week of a season at that season's level."""
    return pl.concat(
        weeks(dict.fromkeys(range(1, 19), v)).with_columns(season=pl.lit(s))
        for s, v in levels.items()
    )


def test_the_season_interval_keeps_a_whole_seasons_level():
    """Easy and hard seasons: pooled weeks average them out, drawn seasons don't."""
    pool = seasons({s: 0.02 if s % 2 else 0.04 for s in range(2016, 2025)})
    live = list(range(1, 14))
    lo, hi = season_interval(pool, live, seed=1)
    assert abs(lo - 0.02) < 1e-12 and abs(hi - 0.04) < 1e-12
    w_lo, w_hi = interval(pool, live, seed=1)
    assert lo < w_lo < w_hi < hi


def test_the_season_interval_draws_only_the_live_week_numbers():
    pool = weeks({1: 0.02, 2: 0.03, 17: 0.10})
    lo, hi = season_interval(pool, [1, 2], seed=1)
    assert 0.02 <= lo <= hi <= 0.03


def test_the_season_interval_does_not_depend_on_row_order():
    pool = seasons({2016: 0.02, 2017: 0.03, 2018: 0.05}).with_columns(
        loss=pl.col("loss") * (1 + pl.col("week") / 100)
    )
    live = [3, 4, 5]
    assert season_interval(pool, live, seed=1) == season_interval(pool.reverse(), live, seed=1)


LINES = pl.DataFrame(
    {
        "game_id": ["g1", "g2", "g3"],
        "spread_line": [6.0, -2.0, None],  # g3 has no line: left out of both sides
        "total_line": [44.0, 41.0, 47.0],
        "home_moneyline": [-250, 110, -400],
        "away_moneyline": [210, -130, 320],
    }
)


def test_elo_is_set_against_the_close_on_the_same_games():
    scored = pl.DataFrame(
        {"game_id": ["g1", "g2", "g3"], "y": [7.0, -3.0, 10.0], "q50": [3.0, 0.0, 4.0]}
    )
    row = against_close(scored, "elo/margin", LINES)
    assert row["games"] == 2
    assert row["ours"] == (4 + 3) / 2
    assert row["close"] == (1 + 1) / 2
    assert row["behind_close"] == row["ours"] - row["close"] > 0


def test_a_win_chance_is_set_against_the_no_vig_moneyline():
    scored = pl.DataFrame({"game_id": ["g1", "g2"], "y": [1.0, 0.0], "mean": [0.6, 0.4]})
    row = against_close(scored, "elo/win", LINES)
    assert row["measure"] == "log loss"
    assert row["games"] == 2
    assert row["close"] < row["ours"]  # the close leaned the right way harder in both games


def test_a_window_still_being_played_is_not_an_outcome_yet():
    at = datetime(2026, 12, 7, tzinfo=UTC)
    outcomes = pl.DataFrame(
        {"game_id": ["done", "running"], "y": [1.0, 0.0], "known_at": [at, at + timedelta(days=7)]}
    )
    assert over(outcomes, at)["game_id"].to_list() == ["done"]


def test_the_backtests_weeks_come_in_order(monkeypatch, tmp_path):
    """The week interval draws by position, so an unordered group moved it between runs (F985)."""
    n, pipe = 400, SimpleNamespace(history="h.parquet", quantity="q")
    scored = pl.DataFrame({
        "season": [2016 + (i * 7) % 9 for i in range(n)],
        "week": [1 + (i * 5) % 18 for i in range(n)],
        "loss": [0.01 * (i % 11) for i in range(n)],
    })  # fmt: skip
    monkeypatch.setattr(ledger_score, "PIPELINES", {"x": pipe})
    config = SimpleNamespace(zone=lambda _: tmp_path)
    monkeypatch.setattr(ledger_score, "get_config", lambda: config)
    monkeypatch.setattr(ledger_score, "_scored", lambda *_: scored)
    pl.DataFrame({"game_id": ["2016_01"], "quantity": ["q"]}).write_parquet(tmp_path / "h.parquet")
    got = ledger_score.backtest_weeks("x", None)
    assert got.equals(got.sort("season", "week"))
