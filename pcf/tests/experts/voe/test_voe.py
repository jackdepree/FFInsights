# ruff: noqa: E501
"""VOE's building blocks on tiny synthetic frames: point-in-time, planted signal and its honest twin."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from pcf.experts.voe import coverage, data, line, outcome, rct
from pcf.experts.voe import values as V

c = pl.col


def test_vault_stays_closed():
    with pytest.raises(AssertionError):
        data.build(seasons=(2024, 2025))


def test_value_is_shrunk_and_pooled_with_decay():
    t = pl.DataFrame(
        {"gsis_id": ["a", "a"], "season": [2020, 2021], "x": [10.0, 20.0], "n": [100.0, 100.0]}
    )
    v = V.value(t, 100.0).sort("season")
    assert v["v"].to_list() == [10 / 200, 20 / 200]
    pv = V.value(t, 100.0, pooled=True).filter(c("season") == 2021)
    assert pv["v"][0] == pytest.approx(
        (20 + 0.5 * 10) / (100 + 50 + 100)
    )  # 2021 at weight 1, 2020 at 0.5
    assert V.value(t, 100.0, pooled=True).filter(c("season") == 2022)["v"][0] == pytest.approx(
        (0.5 * 20 + 0.25 * 10) / (50 + 25 + 100)
    )


def _team_world(effect: float, seed: int = 0, n_seasons: int = 8, n_teams: int = 32):
    """Teams whose next-season rate follows a player value (effect) beside last season's rate."""
    rng = np.random.default_rng(seed)
    rows = []
    for team in range(n_teams):
        talent = rng.normal(0, 1)
        for s in range(2016, 2016 + n_seasons):
            rows.append((f"T{team}", s, "offense", talent, rng.normal(0, 1)))
    d = pl.DataFrame(rows, schema=["team", "season", "side", "talent", "noise"], orient="row")
    d = d.with_columns(
        rate=effect * c("talent") + c("noise"),
        roster=c("talent") + 0.3 * pl.Series(rng.normal(0, 1, d.height)),
    )
    tr = d.select("team", "season", "side", "rate", n=pl.lit(100))
    sums = d.select("team", "season", "side", v=c("roster"))
    return tr, sums


def test_roster_change_test_finds_planted_signal_and_not_its_twin():
    tr, sums = _team_world(effect=1.0)
    # roster sums are for the season the rate is measured in (value from the season before: here the same talent)
    s = sums.rename({"v": "x"})
    real = rct.gain(tr, s, "offense", ["x"], seasons=range(2020, 2024))
    assert real.gain > 0.1 and real.lo > 0
    tr0, sums0 = _team_world(effect=0.0)
    twin = rct.gain(tr0, sums0.rename({"v": "x"}), "offense", ["x"], seasons=range(2020, 2024))
    assert twin.lo < 0.05 and not twin.clear() or twin.gain < 0.05  # no signal: no clear gain


def test_shuffled_values_keep_counts_and_groups():
    v = {
        "j": pl.DataFrame(
            {"gsis_id": list("abcd"), "season": [2020] * 4, "v": [1.0, 2.0, 3.0, 4.0]}
        )
    }
    info = pl.DataFrame(
        {"gsis_id": list("abcd"), "season": [2020] * 4, "group": ["DL", "DL", "DB", "DB"]}
    )
    out = rct.shuffled(v, info, 1)["j"]
    assert sorted(out["v"].to_list()) == [1.0, 2.0, 3.0, 4.0]
    for g in ("DL", "DB"):
        assert sorted(out.filter(c("group") == g)["v"].to_list()) == sorted(
            {"DL": [1.0, 2.0], "DB": [3.0, 4.0]}[g]
        )


def test_line_credit_weights_sum_to_one_per_play():
    spots = line.SPOTS
    plays = []
    for i, (gap, loc) in enumerate(
        [("tackle", "left"), ("guard", "right"), (None, "middle"), (None, None)]
    ):
        for sp in spots:
            plays.append((f"g{i}", i, "p", 2020, "T", sp, 0.0, 1.0, gap, loc))
    lm = pl.DataFrame(
        plays,
        schema=[
            "game_id",
            "play_id",
            "gsis_id",
            "season",
            "team",
            "spot",
            "pass",
            "sresid",
            "run_gap",
            "run_location",
        ],
        orient="row",
    )
    lm = lm.with_columns(gsis_id=c("spot"), prim=line.primary(c("run_gap"), c("run_location")))
    for scheme in line.SCHEMES:
        t = line.credited(lm, scheme)
        assert t["n"].sum() == pytest.approx(4.0)  # four plays, one unit of credit each
    p80 = line.credited(lm, "p80").filter(c("gsis_id") == "LT")["n"][0]
    assert p80 == pytest.approx(
        0.8 + 0.05 + 0.05 + 0.2
    )  # off left tackle, then three plays where he is not the primary
    assert lm.filter(c("run_gap") == "tackle")["prim"][0] == "LT"
    assert lm.filter(c("run_location") == "middle")["prim"][0] == "C"


def test_usual_share_is_last_seasons_only():
    p = pl.DataFrame(
        {
            "pass": [1.0] * 4,
            "receiver_player_id": ["r1", "r1", "r2", "r1"],
            "posteam": ["A"] * 4,
            "season": [2019, 2019, 2019, 2020],
        }
    )
    u = coverage.usual_share(p)
    assert sorted(u.filter(c("gsis") == "r1")["season"].to_list()) == [
        2020,
        2021,
    ]  # 2019's share applies from 2020, 2020's from 2021
    assert u.filter((c("gsis") == "r1") & (c("season") == 2020))["u"][0] == pytest.approx(2 / 3)


def test_situation_model_never_sees_the_future():
    rng = np.random.default_rng(0)
    n = 4000
    base = pl.DataFrame(
        {
            "season": rng.integers(2010, 2020, n),
            **{k: rng.normal(size=n) for k in data.SIT},
            "epa": rng.normal(size=n),
        }
    )
    a = outcome.situation(base, "epa", first=2016)
    later = base.with_columns(
        epa=pl.when(c("season") >= 2017).then(c("epa") + 5.0).otherwise(c("epa"))
    )  # a planted shift in 2017
    b = outcome.situation(later, "epa", first=2016)
    x = a.filter(c("season") == 2016)["x_epa"].to_numpy()
    y = b.filter(c("season") == 2016)["x_epa"].to_numpy()
    assert np.allclose(x, y)  # 2016's expectation can't move when only 2017's outcomes change
    assert not np.allclose(
        a.filter(c("season") == 2018)["x_epa"], b.filter(c("season") == 2018)["x_epa"]
    )  # and 2018 does see it
