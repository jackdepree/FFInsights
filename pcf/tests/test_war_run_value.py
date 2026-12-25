# ruff: noqa: E501
"""The pieces of projects/war/run_value that could go wrong silently: the success standard, the
expected rate using earlier seasons only, the settings chosen from earlier pairs only, the sign of
the plus-minus, and the absence slope. All on made-up rows."""

import sys
from pathlib import Path

import numpy as np
import polars as pl

PCF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PCF / "projects" / "war" / "run_value"))

import rv_causal as C  # noqa: E402
import rv_lib as L  # noqa: E402


def test_success_standard_by_down():
    x = pl.DataFrame(
        {
            "y": [4.0, 3.0, 5.0, 4.0, 9.0, 10.0],
            "d": [1, 1, 2, 2, 3, 4],
            "t": [10, 10, 10, 10, 10, 10],
        }
    )
    got = x.select(L.success(pl.col("y"), pl.col("d"), pl.col("t")))["y"].to_list()
    assert got == [1, 0, 1, 0, 0, 1]


def _plays(seasons, n=800, seed=0, rate=None):
    rng = np.random.default_rng(seed)
    rows = []
    for s in seasons:
        p = (rate or {}).get(s, 0.5)
        rows.append(pl.DataFrame({"season": [s] * n, "down": rng.integers(1, 4, n), "ydstogo": rng.integers(1, 11, n),
                                  "yardline_100": rng.integers(1, 99, n), "succ": (rng.random(n) < p).astype(float)}))  # fmt: skip
    return pl.concat(rows)


def test_expected_success_reads_earlier_seasons_only():
    a = L.expected_success(_plays((2016, 2017, 2018), rate={2016: 0.5, 2017: 0.5, 2018: 0.5}))
    b = L.expected_success(_plays((2016, 2017, 2018), rate={2016: 0.5, 2017: 0.5, 2018: 0.9}))
    for s in (2016, 2017):
        assert np.allclose(
            a.filter(pl.col("season") == s)["x_succ"], b.filter(pl.col("season") == s)["x_succ"]
        )
    # 2018's own outcomes don't move its expectation either
    assert np.allclose(
        a.filter(pl.col("season") == 2018)["x_succ"], b.filter(pl.col("season") == 2018)["x_succ"]
    )


def test_settings_come_from_earlier_pairs_only():
    g = pl.DataFrame(
        {
            "h": [0, 0, 1, 1, 1, 1],
            "lam": [500, 1000, 500, 1000, 500, 1000],
            "t": [2016, 2016, 2016, 2016, 2020, 2020],
            "sse": [2.0, 1.0, 1.0, 2.0, 100.0, 0.0],
        }
    )
    assert L.choose(g, 2016) == (1, 1000)  # 2016's own odd and even weeks
    assert L.choose(g, 2020) == (1, 500)  # the pair predicting 2021 is not earlier than 2020
    assert L.choose(g, 2021) == (1, 1000)


def test_defender_who_stops_runs_gets_a_positive_value():
    rng = np.random.default_rng(1)
    n = 4000
    with_him = rng.random(n) < 0.5
    y = rng.normal(0, 0.1, n) - 0.3 * with_him  # the offense does worse with him on
    plays = pl.DataFrame(
        {"game_id": ["g"] * n, "play_id": np.arange(n), "season": [2020] * n, "succ_oe": y}
    )
    on = pl.concat(
        [
            plays.filter(pl.Series(with_him))
            .select("game_id", "play_id", "season")
            .with_columns(pid=pl.lit("stopper"), side=pl.lit("d")),
            plays.select("game_id", "play_id", "season").with_columns(
                pid=pl.lit("back"), side=pl.lit("o")
            ),
        ]
    )
    v = dict(
        zip(
            *L.fit(plays, on, [2020], "succ_oe", 100)[["pid", "value"]]
            .to_dict(as_series=False)
            .values(),
            strict=True,
        )
    )
    assert v["stopper"] > 0.2


def test_absence_slope_is_one_when_the_value_is_right():
    teams, weeks, worth = 8, 16, 0.05
    rng = np.random.default_rng(2)
    rows, idx, cost = [], [], []
    for t in range(teams):
        out = rng.choice(weeks, 3, replace=False)
        for w in range(weeks):
            rows.append({"team": f"T{t}", "tsi": t, "uvg": (0.1 - worth if w in out else 0.1)})
            if w in out:
                idx.append(t * weeks + w)
                cost.append(worth)
    st = C.Stats(pl.DataFrame(rows))
    assert abs(C.slope(st.slope_sums(np.array(idx), np.array(cost)).sum(0)) - 1) < 1e-9
    assert C.level(st.level_sums(np.array(idx)).sum(0)) < 0
