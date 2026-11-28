"""Environment (decision 0057): the weather window, the weather parts, the conditions, the
previous-8 means, the walk-forward and its scores, the shuffled-weather null and the code scan."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl
import pytest

from pcf.data.schemas import check_parts
from pcf.data.sources import open_meteo as om
from pcf.data.tables.weather import weather_parts
from pcf.experts.environment import checks as K
from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.experts.environment import steps as S

c = pl.col
K0 = datetime(2024, 11, 3, 18, 0, tzinfo=UTC)


def payload(wind=(5, 10, 20, 30, 40), start=K0 - timedelta(hours=2)):
    times = [(start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(len(wind))]
    return {
        "elevation": 12.0,
        "hourly": {
            "time": times,
            "wind_speed_10m": list(wind),
            "wind_gusts_10m": list(wind),
            "temperature_2m": [40.0] * len(wind),
            "precipitation": [0.0, None, 0.1, 0.1, 0.0],
            "rain": [0.0] * len(wind),
            "snowfall": [0.0] * len(wind),
        },
    }


def test_window_is_the_three_hours_from_kickoff():
    w = om.window_mean(payload(), K0)
    # hours stamped 16:00, 17:00 (before kickoff, outside), 18:00, 19:00, 20:00 (inside)
    assert w["wind"] == pytest.approx(30.0)
    assert w["precip"] == pytest.approx(0.1 * 2 / 3)
    assert w["temp"] == 40.0 and w["elevation"] == 12.0


def test_window_without_hours_is_empty():
    w = om.window_mean({"hourly": {}}, K0)
    assert w["wind"] is None


def _schedule():
    return pl.DataFrame(
        {
            "game_id": ["a", "b", "c", "d"],
            "season": pl.Series([2021, 2023, 2023, 2023], dtype=pl.Int32),
            "kickoff": [K0, K0, K0, K0],
            "roof": ["outdoors", "outdoors", "dome", None],
        }
    ).with_columns(c("kickoff").dt.cast_time_unit("us"))


def _saved(ids, wind):
    n = len(ids)
    return pl.DataFrame(
        {
            "game_id": ids,
            **{v: [float(w) for w in wind] for v in ("wind", "gust")},
            **{v: [50.0] * n for v in ("temp",)},
            **{v: [0.0] * n for v in ("precip", "rain", "snow")},
            "elevation": [10.0] * n,
        }
    )


def test_weather_parts_pick_the_forecast_then_the_stand_in():
    parts = weather_parts(_schedule(), _saved(["a", "b", "d"], [5, 6, 7]), _saved(["b"], [20]))
    wx = parts["weather"].sort("game_id")
    src = dict(zip(wx["game_id"], wx["wx_source"], strict=True))
    assert src == {"a": "observed_stand_in", "b": "forecast", "c": "roof", "d": "observed_stand_in"}
    assert wx.filter(c("game_id") == "b")["wx_wind"].item() == 20.0  # the forecast, not the archive
    assert wx.filter(c("game_id") == "c")["wx_temp"].item() == 70.0  # domes are 70°F and calm
    assert (wx["known_at"] == wx["known_at"].min()).all()  # known at kickoff
    obs = parts["weather_observed"]
    assert set(obs["game_id"]) == {"a", "b", "d"}  # outdoor games only
    assert (obs["known_at"] > K0).all()  # the observed weather is known only after the game


def test_weather_parts_pass_the_table_contract():
    parts = weather_parts(_schedule(), _saved(["a", "b"], [5, 6]), _saved(["b"], [20]))
    check_parts(parts, "game")


def test_conditions_set_domes_calm_and_cold_from_50():
    x = pl.DataFrame(
        {"dome": [False, False, True], "wx_wind": [12.0, 3.0, 9.0], "wx_temp": [30.0, 60.0, 20.0],
         "wx_precip": [0.05, 0.0, 0.3]}
    )  # fmt: skip
    y = D.with_conditions(x)
    assert y["cold"].to_list() == [20.0, 0.0, 0.0]
    assert y["wind"].to_list() == [12.0, 3.0, 0.0]
    assert y["precip"].to_list() == [0.05, 0.0, 0.0]


def test_prior_means_read_only_earlier_games():
    t = pl.DataFrame(
        {
            "game_id": [f"g{i}" for i in range(6)] * 2,
            "team": ["A"] * 6 + ["B"] * 6,
            "opponent": ["B"] * 6 + ["A"] * 6,
            "kickoff": [K0 + timedelta(days=7 * i) for i in range(6)] * 2,
            "runs": [10.0, 20.0, 30.0, 40.0, 50.0, 60.0] + [1.0] * 6,
        }
    )
    p = D.prior_means(t, ["runs"]).filter(c("team") == "A").sort("kickoff")
    assert p["runs_prior"].to_list()[:3] == [None, None, None]  # at least 3 games
    assert p["runs_prior"][3] == pytest.approx(20.0)
    assert p["runs_prior"][5] == pytest.approx(30.0)  # games 1-5, never its own
    assert p["runs_opp"][5] == pytest.approx(1.0)


def _toy(n_seasons=6, per=60, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for s in range(2010, 2010 + n_seasons):
        for i in range(per):
            wind = float(rng.uniform(0, 25))
            rows.append({"game_id": f"{s}_{i}", "season": s, "week": 1 + i % 17, "wind": wind,
                         "month": 9 + i % 4, "dome": False, "close": 45.0,
                         "kickoff": datetime(s, 9, 1, tzinfo=UTC) + timedelta(days=i)})  # fmt: skip
    x = pl.DataFrame(rows)
    return x.with_columns(total=c("close") - 0.3 * c("wind") + pl.Series(rng.normal(0, 3, x.height)))


def test_walk_learns_the_tax_from_earlier_seasons_only():
    x = _toy()
    w = L.walk(x, "total", ["wind"], [2014, 2015], offset="close", tax_cols=["wind"])
    assert set(w["season"]) == {2014, 2015}
    assert (w["train_end"] < datetime(2014, 9, 1, tzinfo=UTC)).sum() == w.filter(c("season") == 2014).height
    base = x.filter(c("season") >= 2014).select("game_id", "season", "week", y=c("total"), mean=c("close"))
    g = L.gain(w, base)
    assert g.share > 0.1 and g.clear()
    # the tax is the wind's contribution, about -0.3 a mph
    j = w.join(x.select("game_id", "wind"), on="game_id")
    slope = np.polyfit(j["wind"].to_numpy(), j["tax"].to_numpy(), 1)[0]
    assert slope == pytest.approx(-0.3, abs=0.08)
    assert (w["tax_se"] > 0).all()


def test_shuffled_conditions_keep_the_mix_and_lose_the_signal():
    x = _toy()
    xs = L.shuffle_conditions(x, ["wind"], seed=3)
    assert xs.columns == x.columns
    for (m,), d in x.group_by("month"):
        assert sorted(d["wind"]) == sorted(xs.filter(c("month") == m)["wind"])
    w = L.walk(xs, "total", ["wind"], [2014, 2015], offset="close")
    base = L.walk(x, "total", [], [2014, 2015], offset="close")  # an intercept: the toy's mean tax
    assert L.gain(w, base).share < 0.05


def test_bands_and_ranges():
    x = L.with_bands(pl.DataFrame({"wind": [5.0, 12.0, 17.0, 25.0], "precip": [0.0, 0.1, 0.0, 0.0]}))
    assert x["wind_10"].to_list() == [0, 1, 0, 0]
    assert x["wind_15"].to_list() == [0, 0, 1, 0]
    assert x["wind_20"].to_list() == [0, 0, 0, 1]
    assert x["wind_x_precip"][1] == pytest.approx(1.2)
    r = pl.DataFrame({"y": np.random.default_rng(1).normal(0, 1, 4000), "mean": 0.0, "sd": 1.0})
    assert L.coverage(r) == pytest.approx(0.8, abs=0.03)


def test_under_record_counts_wins_losses_and_pushes():
    w = pl.DataFrame({"mean": [40.0, 40.0, 40.0, 44.0], "line": [42.0, 42.0, 42.0, 44.0],
                      "y": [30.0, 50.0, 42.0, 10.0]})  # fmt: skip
    r = S.under_record(w, "line")
    assert (r["bets"], r["wins"], r["pushes"]) == (2, 1, 1)


def test_code_scan_is_clean():
    ok, detail = K.gateway_only()
    assert ok, detail
