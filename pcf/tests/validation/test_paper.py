"""The wind bet as a paper bet (decision 0057, calls 32-36): today's forecast read into the window,
the live rows made as the backtest's, the bet at 1.5 points, and one write-once ledger run."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl
import pytest

from pcf.data.sources import open_meteo as om
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import paper as P
from pcf.validation import paper as V

c = pl.col
NOW = datetime(2026, 11, 29, 17, 0, tzinfo=UTC)  # a Sunday noon, Eastern
K1 = NOW + timedelta(hours=1)


def _sched() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "game_id": ["a_dome", "b_wind", "c_nofc"],
            "season": pl.Series([2026] * 3, dtype=pl.Int32),
            "week": pl.Series([13] * 3, dtype=pl.Int32),
            "kickoff": [K1] * 3,
            "weekday": ["Sunday"] * 3,
            "roof": ["dome", "outdoors", "outdoors"],
            "surface": ["fieldturf", "grass", "grass"],
            "stadium_id": ["DET00", "CLE00", "BUF00"],
            "home_rest": [7, 7, 7],
            "away_rest": [7, 7, 7],
        }
    ).with_columns(c("kickoff").dt.cast_time_unit("us"))


def _wx() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "game_id": ["b_wind"],
            "fetched_at": [NOW],
            "lead_hours": [1.0],
            "wx_wind": [22.0],
            "wx_gust": [30.0],
            "wx_temp": [35.0],
            "wx_precip": [0.0],
            "wx_rain": [0.0],
            "wx_snow": [0.0],
            "wx_elevation": [180.0],
        }
    ).with_columns(c("fetched_at").dt.cast_time_unit("us"))


def _fit() -> L.Fit:
    rng = np.random.default_rng(0)
    n = 400
    x = pl.DataFrame({k: rng.uniform(0, 1, n) for k in D.GAME_X}).with_columns(
        wind=pl.Series(rng.uniform(0, 25, n))
    )
    y = -0.3 * x["wind"].to_numpy() + rng.normal(0, 1, n)
    return L.fit(x, y, D.GAME_X, "ols")


def test_live_rows_set_domes_calm_and_drop_outdoor_games_without_a_forecast():
    rows = V.live_rows(_sched(), _wx()).sort("game_id")
    assert rows["game_id"].to_list() == ["a_dome", "b_wind"]
    dome = rows.row(0, named=True)
    assert (dome["wx_source"], dome["wind"], dome["cold"], dome["precip"]) == ("roof", 0, 0, 0)
    wind = rows.row(1, named=True)
    assert (wind["wx_source"], wind["wind"], wind["cold"]) == ("live_forecast", 22.0, 15.0)


def test_the_bet_is_the_under_at_1_5_points_with_the_shadow_rules_beside_it():
    b = P.leans(_fit(), V.live_rows(_sched(), _wx())).sort("game_id")
    assert b["bet_under"].to_list() == [False, True]  # 22 mph at -0.3 a mph: about -6.6
    assert b["rule_wind15"].to_list() == [False, True]
    assert b["rule_rain"].to_list() == [False, False]
    assert (b["q10"] < b["mean"]).all() and (b["mean"] < b["q90"]).all()


def test_forecast_now_reads_the_kickoff_window(monkeypatch):
    start = K1 - timedelta(hours=2)
    times = [(start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(6)]
    body = {
        "elevation": 10.0,
        "hourly": {
            "time": times,
            **{v: [0.0] * 6 for v in om.VARIABLES.values()},
            "wind_speed_10m": [1.0, 2.0, 30.0, 30.0, 30.0, 99.0],
        },
    }
    monkeypatch.setattr(om, "_request", lambda kind, rows, tries=3: [body] * len(rows))
    monkeypatch.setattr(om, "stadiums", lambda: pl.DataFrame({"stadium_id": ["CLE00"], "lat": [41.5], "lon": [-81.7]}))
    wx = om.forecast_now(_sched().filter(c("game_id") == "b_wind").select("game_id", "kickoff", "stadium_id"), NOW)
    assert wx["wx_wind"].item() == pytest.approx(30.0)
    assert wx["lead_hours"].item() == pytest.approx(1.0)


def test_a_paper_run_writes_once_to_the_trial_folder(monkeypatch, tmp_path):
    class View:
        def table(self, name):
            return _sched()

    class Gw:
        def view(self, at, cadence, inputs):
            assert inputs == V.SCHEDULE
            return View()

    due = _sched().select("game_id", "season", "week", "kickoff", moment=pl.lit(NOW))
    monkeypatch.setattr(V, "due_games", lambda gw, run, now: due)
    monkeypatch.setattr(V.open_meteo, "forecast_now", lambda games, now: _wx())
    monkeypatch.setattr(V, "model", lambda: (_fit(), datetime(2025, 1, 6, tzinfo=UTC)))
    monkeypatch.setattr(V.ledger, "code_state", lambda: {"commit": "abc", "branch": "test", "dirty": []})
    monkeypatch.setattr(V, "trial", lambda send: tmp_path)
    monkeypatch.setattr(V.ledger, "datetime", type("T", (), {"now": staticmethod(lambda tz=None: NOW)}), raising=False)
    run = V.wind_bets(now=NOW, send=False, gateway=Gw())
    files = list(run.folder.glob("*.parquet"))
    assert len(files) == 1
    out = pl.read_parquet(files[0])
    assert out["model"].unique().to_list() == ["environment/wind_bet"]
    assert out.filter(c("game_id") == "b_wind")["bet_under"].item() is True
    meta = json.loads((run.folder / "run.json").read_text("utf-8"))
    assert meta["bets"] == 1 and meta["outdoor_without_forecast"] == ["c_nofc"]
