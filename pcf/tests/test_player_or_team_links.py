"""The pieces of projects/player-or-team/links that could go wrong silently: the weights and their
draws, the three calls, team-mates without the player, pairing and centring, the noise correction."""

import sys
from pathlib import Path

import numpy as np
import polars as pl
import pytest

PCF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PCF / "projects" / "player-or-team" / "links"))

import links_build as L  # noqa: E402
import links_stats as S  # noqa: E402


def frame(n=60, seed=0):
    rng = np.random.default_rng(seed)
    a, b = rng.normal(size=n), rng.normal(size=n)
    return pl.DataFrame({
        "gsis_id": [f"p{i // 2}" for i in range(n)], "season": [2018 + i % 2 for i in range(n)],
        "a": a, "b": b, "y": 0.5 * a + 0.2 * b + rng.normal(size=n),
    })  # fmt: skip


def test_weights_are_the_standardised_regression_and_one_draw_of_everyone_gives_them():
    f = frame()
    fit = S.Fitter(f)
    point, boot = fit.slopes(("a", "b"), "y")
    z = S.zscore(f.select("a", "b", "y").to_numpy())
    want = np.linalg.lstsq(np.column_stack([np.ones(f.height), z[:, :2]]), z[:, 2], rcond=None)[0][1:]
    assert point == pytest.approx(want)
    fit.w = np.ones((1, fit.m.shape[0]))
    assert fit.slopes(("a", "b"), "y")[1][0] == pytest.approx(want)
    value, draws = fit.part([(1, S.Fit("y", ("a", "b"), S.diff("a", "b")))])
    assert value == pytest.approx(want[0] - want[1]) and draws[0] == pytest.approx(value)


def test_plain_correlation_and_no_noise_means_no_correction():
    f = frame()
    fit = S.Fitter(f)
    r, _ = fit.corr("a", "y")
    assert r == pytest.approx(np.corrcoef(f["a"], f["y"])[0, 1])
    point, _ = fit.corrected(("a", "b"), "y", np.ones(2))
    assert point == pytest.approx(fit.slopes(("a", "b"), "y")[0])
    # less reliable predictors can only be corrected upwards when they are unrelated to each other
    assert abs(fit.corrected(("a", "b"), "y", np.array([0.5, 1.0]))[0][0]) > abs(point[0])


def test_calls_and_the_two_part_rule():
    assert S.call(0.01, 0.2, 0.0) == "held"
    assert S.call(-0.3, -0.01, 0.0) == "failed"
    assert S.call(-0.1, 0.04, 0.85) == "failed"
    assert S.call(-0.1, 0.04, 0.5) == "unclear"
    assert S.overall(["held", "held"]) == "held"
    assert S.overall(["held", "unclear"]) == "unclear"
    assert S.overall(["held", "failed"]) == "failed"


def test_team_mates_leave_the_player_out_and_are_centred_by_position():
    weeks = pl.DataFrame({
        "gsis_id": ["me", "wr", "te", "rb"], "season": [2020] * 4, "team": ["AAA"] * 4,
        "position": ["WR", "WR", "TE", "RB"], "cush": [20.0, 7.0, 9.0, 99.0], "tg": [10, 6, 2, 5],
    })  # fmt: skip
    means = pl.DataFrame({"group": ["WR", "TE"], "season": [2020, 2020], "m_cushion": [6.0, 7.0]})
    who = pl.DataFrame({"gsis_id": ["me"], "season": [2020], "team": ["AAA"]})
    got = L.team_mates(weeks, means, who, "cushion")["b"].item()
    assert got == pytest.approx((1.0 * 6 + 2.0 * 2) / 8)  # not the player, not the running back


def test_pairs_centre_each_season_and_keep_moves():
    rows = [("a", 2020, "AAA", 5.0), ("a", 2021, "BBB", 9.0), ("b", 2020, "AAA", 3.0), ("b", 2021, "AAA", 7.0)]
    s = pl.DataFrame(rows, schema=["gsis_id", "season", "team", "v"], orient="row")
    s = s.with_columns(group=pl.lit("WR"), ok=pl.lit(True))
    p = L.paired(s, ["v"], ["v"]).sort("gsis_id")
    assert p["x_v"].to_list() == [1.0, -1.0] and p["y_v"].to_list() == [1.0, -1.0]
    assert p["moved"].to_list() == [True, False]


def test_a_receiver_with_no_targets_stays_in_target_share_rows():
    s = pl.DataFrame({
        "gsis_id": ["z", "z"], "season": [2020, 2021], "team": ["AAA", "AAA"], "position": ["WR", "WR"],
        "floor": [250, 250], "rprr": [0.0, 0.0], "tprr": [0.0, 0.0], "share": [0.0, 0.0],
    })  # fmt: skip
    assert L.catch_rows(s, {"WR": "WR"}).height == 1
    assert L.catch_rows(s.with_columns(floor=pl.lit(150)), {"WR": "WR"}).height == 0
