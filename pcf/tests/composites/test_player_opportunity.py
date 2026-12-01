"""player-opportunity's package: point-in-time states, FTN's cut, the pull, the ranges and the null."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M

c = pl.col


def _games() -> pl.DataFrame:
    """One player, five team games (gw 0-4); he misses gw 2."""
    return pl.DataFrame(
        {
            "gsis_id": ["p"] * 5,
            "game_id": [f"g{i}" for i in range(5)],
            "gw": [0, 1, 2, 3, 4],
            "season": [2020] * 5,
            "played": [True, True, False, True, True],
            "targets": [2, 4, 0, 6, 8],
            "carries": [1, 1, 0, 1, 1],
            "team_targets": [20, 20, 20, 20, 20],
            "team_carries": [10, 10, 10, 10, 10],
            "snap_share": [0.5, 0.6, 0.0, 0.7, 0.8],
        }
    )


def test_a_state_uses_only_games_played_strictly_before() -> None:
    st = F.states(_games(), alphas=(0.0,)).sort("game_id")
    by = {r["game_id"]: r for r in st.iter_rows(named=True)}
    assert by["g0"]["hist"] is None  # nothing before his first game
    assert by["g1"]["targets_r8"] == pytest.approx(2.0)  # game 0 only, never game 1 itself
    assert by["g2"]["targets_r8"] == pytest.approx(3.0)  # games 0-1
    assert by["g3"]["targets_r8"] == pytest.approx(3.0)  # the missed game adds nothing
    assert by["g4"]["targets_r8"] == pytest.approx(4.0)  # games 0, 1, 3
    assert by["g4"]["snap_last"] == pytest.approx(0.7)


def test_the_state_does_not_move_when_a_later_game_changes() -> None:
    g = _games()
    a = F.states(g, alphas=(0.0, 0.2)).sort("game_id")
    b = F.states(g.with_columns(targets=pl.when(c("gw") == 4).then(99).otherwise(c("targets"))), alphas=(0.0, 0.2)).sort("game_id")
    assert a.equals(b)


def test_ftn_cut_keeps_the_last_two_weeks_out() -> None:
    tg = pl.DataFrame({"season": [2022] * 4 + [2023] * 3, "week": [1, 2, 3, 4, 1, 2, 3]})
    w = F.ftn_cut(tg).sort("gw")
    assert w["cut"].to_list() == [0, 0, 0, 1, 4, 4, 4]
    assert (w["cut"] <= w["gw"]).all()


def test_the_pull_starts_at_the_mean_and_moves_with_snaps() -> None:
    d = pl.DataFrame({"pos": ["WR", "WR", "WR"], "num": [0.0, 5.0, 500.0], "den": [0.0, 10.0, 1000.0]})
    out = M.pulled(d, "num", "den", {"WR": (0.2, 10.0)}, "rate")["rate"].to_list()
    assert out[0] == pytest.approx(0.2)  # no snaps: the position's rate
    assert out[1] == pytest.approx(0.2 + 10 / 20 * (0.5 - 0.2))
    assert abs(out[2] - 0.5) < 0.01  # many snaps: his own rate


def test_ranges_mix_a_point_at_zero_for_not_playing() -> None:
    m = np.array([3.0, 3.0])
    q_play = M.quantiles(M.cdf(m, 0.0))
    q_out = M.quantiles(M.cdf(m, 0.0, np.array([1.0, 0.0])))
    assert q_play[0, 1] == 3.0  # Poisson(3)'s median
    assert q_out[0].tolist() == q_play[0].tolist()  # sure to play: no change
    assert q_out[1].tolist() == [0.0, 0.0, 0.0]  # sure to miss: all at zero


def test_ranges_cover_eighty_percent_when_the_model_is_right() -> None:
    rng = np.random.default_rng(0)
    m = rng.uniform(1, 8, 20_000)
    phi = 0.3
    r = 1 / phi
    y = rng.negative_binomial(r, r / (r + m)).astype(float)
    assert M.dispersion(y, m) == pytest.approx(phi, abs=0.03)
    inc, rnd = M.coverage(M.cdf(m, phi), y, seed=1)
    assert rnd == pytest.approx(0.8, abs=0.01)  # the randomized PIT is exact
    assert inc >= rnd  # counting ties at a bound only adds


def test_shuffle_within_is_repeatable_and_stays_in_its_group() -> None:
    d = pl.DataFrame({"g": [1, 1, 1, 2, 2, 2], "x": [1.0, 2.0, 3.0, 10.0, 20.0, 30.0], "k": list(range(6))})
    a = M.shuffle_within(d, ["x"], ["g"], seed=3)
    b = M.shuffle_within(d, ["x"], ["g"], seed=3)
    assert a.equals(b)
    assert a.columns == d.columns
    assert a["k"].to_list() == d["k"].to_list()
    for g, xs in ((1, {1.0, 2.0, 3.0}), (2, {10.0, 20.0, 30.0})):
        assert set(a.filter(c("g") == g)["x"].to_list()) == xs


def test_gain_is_zero_for_equal_errors_and_positive_when_better() -> None:
    e = np.ones(100)
    cl = np.repeat(np.arange(10), 10)
    g, lo, hi = M.gain(e, e, cl, seed=0)
    assert g == 0 and lo == 0 and hi == 0
    g, lo, _ = M.gain(0.5 * e, e, cl, seed=0)
    assert g == pytest.approx(0.5) and lo > 0
