# ruff: noqa: E501
"""war's readers, lineup weights and tests, on small synthetic rows."""

import numpy as np
import polars as pl
import pytest

from pcf.experts.war import board as B
from pcf.experts.war import data as D
from pcf.experts.war import gate as T
from pcf.experts.war import project as P
from pcf.experts.war import ratings as R

c = pl.col


def test_no_season_after_the_last_is_read():
    with pytest.raises(ValueError, match="vault"):
        D.frames([2025])


def test_a_touch_rate_is_the_mean_over_replacement_times_touches_a_play():
    plays = pl.DataFrame(
        {
            "season": [2020] * 120, "week": [1] * 120, "game_id": ["g"] * 120,
            "play_id": list(range(120)), "qb_dropback": [1] * 120,
            "epa": [0.3] * 60 + [0.1] * 60,
            "passer_player_id": ["a"] * 60 + ["b"] * 60,
            "rusher_player_id": [None] * 120, "receiver_player_id": [None] * 120,
        },
        schema_overrides={"rusher_player_id": pl.String, "receiver_player_id": pl.String},
    )  # fmt: skip
    m = pl.DataFrame(
        {
            "pid": ["a", "b"],
            "season": [2020, 2020],
            "side": ["o", "o"],
            "grp": ["QB", "QB"],
            "n": [120, 60],
        }
    )
    got = {p: r for p, _, _, r in R.touch(plays, m).iter_rows()}
    # replacement is the 25th percentile of 0.3 and 0.1 (the lower one)
    assert got["a"] == pytest.approx((0.3 - 0.1) * 60 / 120)
    assert got["b"] == pytest.approx(0.0)


def _played():
    """Two games a season for one team: x plays all snaps in 2020, half in 2021's game 1."""
    rows = []
    for season, games in ((2020, ["a1", "a2"]), (2021, ["b1", "b2"])):
        for week, g in enumerate(games, 1):
            x = 60 if season == 2020 else (30 if week == 1 else 45)
            rows += [("x", "T", g, season, week, "o", x), ("y", "T", g, season, week, "o", 60)]
    return pl.DataFrame(
        rows, schema=["pid", "team", "game_id", "season", "week", "side", "snaps"], orient="row"
    )


def _units():
    return pl.DataFrame(
        {"team": ["T"] * 4, "game_id": ["a1", "a2", "b1", "b2"], "side": ["o"] * 4,
         "season": [2020, 2020, 2021, 2021], "week": [1, 2, 1, 2]}
    )  # fmt: skip


def test_a_share_comes_from_earlier_games_and_week_one_from_last_season():
    played = _played()
    rows = played.select(P.LINEUP)
    w = (
        P.weigh(rows, played, _units())
        .filter((c("pid") == "x") & (c("season") == 2021))
        .sort("week")
    )
    assert w["w"].to_list() == pytest.approx([1.0, 0.5])


def test_deleting_the_game_and_after_leaves_its_weights_alone():
    played, units = _played(), _units()
    rows = played.select(P.LINEUP).filter((c("season") == 2021) & (c("week") == 2))
    full = P.weigh(rows, played, units).sort("pid")
    cut = P.weigh(rows, played.filter(~((c("season") == 2021) & (c("week") >= 2))), units).sort(
        "pid"
    )
    assert full["w"].to_list() == pytest.approx(cut["w"].to_list())


def test_a_projection_sums_rates_by_weight_and_counts_the_unrated_as_zero():
    weights = pl.DataFrame(
        {
            "pid": ["x", "z"],
            "team": ["T", "T"],
            "game_id": ["b1", "b1"],
            "season": [2021, 2021],
            "week": [1, 1],
            "side": ["o", "o"],
            "w": [0.5, 1.0],
        }
    )
    rates = pl.DataFrame({"pid": ["x"], "season": [2020], "side": ["o"], "g": [0.2]})
    assert P.project(weights, rates, "g", "p")["p"].to_list() == pytest.approx([0.1])


def _units_with_signal(n=600, effect=0.5, seed=0):
    rng = np.random.default_rng(seed)
    x, noise = rng.normal(size=n), rng.normal(size=n)
    return pl.DataFrame(
        {"team": [f"t{i % 30}" for i in range(n)], "season": [2020 + i % 2 for i in range(n)], "week": [i % 18 for i in range(n)],
         "side": ["o" if i % 2 else "d" for i in range(n)], "base": rng.normal(size=n), "x": x, "uvg": effect * x + noise}
    )  # fmt: skip


def test_the_partial_r_finds_a_planted_column_and_not_a_shuffled_one():
    d = _units_with_signal()
    r, lo, hi = T.partial(d, ["base"], "x", nb=200)
    assert lo > 0.3 and lo <= r <= hi
    assert abs(T.partial(T.shuffled(d, "x", 1), ["base"], "x", nb=0)[0]) < 0.1
    nothing = _units_with_signal(effect=0.0)
    assert T.partial(T.planted(nothing, "x", 0.3), ["base"], "x", nb=0)[0] > 0.2


def test_walk_forward_fits_only_earlier_seasons():
    d = _units_with_signal()
    got = T.walk_forward(d, ["x"], (2020, 2021), min_rows=50)
    assert (
        got.filter(c("season") == 2020)["pred"].null_count()
        == got.filter(c("season") == 2020).height
    )
    changed = d.with_columns(uvg=pl.when(c("season") == 2021).then(0.0).otherwise(c("uvg")))
    again = T.walk_forward(changed, ["x"], (2021,), min_rows=50)
    assert got.filter(c("season") == 2021)["pred"].to_list() == pytest.approx(
        again.filter(c("season") == 2021)["pred"].to_list()
    )


def test_the_plus_minus_gives_the_offense_and_the_defense_their_signs():
    rng = np.random.default_rng(0)
    plays, on = [], []
    for i in range(600):
        good = i % 2 == 0
        plays.append(("g", i, 2020, (0.5 if good else 0.0) + rng.normal(0, 0.1)))
        on.append(("g", i, 2020, "star" if good else "other", "o"))
        on.append(("g", i, 2020, "d1", "d"))
    p = pl.DataFrame(plays, schema=["game_id", "play_id", "season", "epa"], orient="row")
    o = pl.DataFrame(on, schema=["game_id", "play_id", "season", "pid", "side"], orient="row")
    v = {pid: val for pid, _, val, _ in R.plus_minus(p, o, [2020], lam=1).iter_rows()}
    assert v["star"] > v["other"]


def test_points_a_win_costs_is_the_slope_of_wins_on_point_difference():
    games = pl.DataFrame(
        {"team": ["a"] * 4 + ["b"] * 4, "season": [2020] * 8, "game_type": ["REG"] * 8,
         "margin": [10, 10, 10, 10, -10, -10, -10, -10]}
    )  # fmt: skip
    # 4 wins at +40 and 0 at -40: 20 points a win
    assert B.points_per_win(games, 2021) == pytest.approx(20.0)
