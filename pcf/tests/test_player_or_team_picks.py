"""The pieces of projects/player-or-team/picks that could go wrong silently: main team, mover
label, centering, no 2025 rows, and the three calls."""

import sys
from pathlib import Path

import numpy as np
import polars as pl
import pytest

PCF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PCF / "projects" / "player-or-team" / "picks"))

import analyze as A  # noqa: E402
import build as B  # noqa: E402


def test_main_team_is_most_snaps_not_most_games():
    # two games for AAA with few snaps, one for BBB with many
    games = ["g1", "g2", "g3"]
    roster = pl.DataFrame({"gsis_id": ["p"] * 3, "game_id": games, "season": [2020] * 3,
                           "team": ["AAA", "AAA", "BBB"], "position": ["WR"] * 3})  # fmt: skip
    snaps = pl.DataFrame({"gsis_id": ["p"] * 3, "game_id": games,
                          "offense_snaps": [5.0, 5.0, 60.0],
                          "defense_snaps": [0.0] * 3})  # fmt: skip
    field = pl.DataFrame({"gsis_id": ["p"], "season": [2020], "side": ["offense"],
                          "position": ["WR"]})  # fmt: skip
    data = {"roster": roster, "snaps": snaps, "on_field": field}
    mt = B.main_teams(data, "offense")
    assert mt.row(0, named=True)["team"] == "BBB"
    # only the main team's games count
    assert B.own_games(data, mt, "offense")["game_id"].to_list() == ["g3"]


def seasons_frame(rows):
    names = ["gsis_id", "season", "team", "position", "floor", "adot"]
    return pl.DataFrame(rows, schema=names, orient="row")


def test_mover_label_and_centering_within_position_and_season():
    s = seasons_frame([
        ("a", 2020, "AAA", "WR", 50, 12.0), ("a", 2021, "BBB", "WR", 50, 15.0),
        ("b", 2020, "AAA", "WR", 50, 8.0), ("b", 2021, "AAA", "WR", 50, 9.0),
        ("t", 2020, "AAA", "TE", 50, 6.0), ("t", 2021, "AAA", "TE", 50, 7.0),
        ("low", 2020, "AAA", "WR", 5, 99.0), ("low", 2021, "BBB", "WR", 5, 99.0),
    ])  # fmt: skip
    p = B.pairs(s, "receiver", ["adot"])
    got = {r["gsis_id"]: r for r in p.iter_rows(named=True)}
    assert set(got) == {"a", "b", "t"}  # under the floor: in neither the pairs nor the averages
    assert got["a"]["moved"] and not got["b"]["moved"]
    assert got["a"]["x_adot"] == pytest.approx(2.0) and got["a"]["y_adot"] == pytest.approx(3.0)
    assert got["b"]["x_adot"] == pytest.approx(-2.0)
    assert got["t"]["x_adot"] == pytest.approx(0.0)  # a lone tight end is his own average


def test_outside_linebacker_needs_to_rush_in_the_first_season_only():
    rows = [("r", 2018, "AAA", "OLB", 200, 0.9), ("r", 2019, "AAA", "OLB", 200, 0.1),
            ("d", 2018, "AAA", "OLB", 200, 0.2), ("d", 2019, "AAA", "OLB", 200, 0.9),
            ("e", 2016, "AAA", "DE", 200, 1.0), ("e", 2017, "AAA", "DE", 200, 1.0)]  # fmt: skip
    s = pl.DataFrame(rows, schema=["gsis_id", "season", "team", "position", "floor", "rush_share"],
                     orient="row")  # fmt: skip
    p = B.pairs(s, "rusher", ["rush_share"])
    assert p["gsis_id"].to_list() == ["r"]  # the dropper is out; 2016-17 predate PFR


class Source:
    def __init__(self, season):
        self.season = season

    def part(self, name, part):
        return pl.DataFrame({"season": [2020, self.season]})


def test_a_season_past_2024_stops_the_build():
    assert max(B.SEASONS) == 2024
    with pytest.raises(AssertionError):
        B.part(Source(2025), "play", "pbp")
    assert B.part(Source(2024), "play", "pbp")["season"].to_list() == [2020, 2024]


def test_drawn_sums_give_the_plain_correlation_and_gap_signs():
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(40, 3)), rng.normal(size=(40, 3))
    x[0, 1] = np.nan
    player = np.arange(40) // 2
    s = A.sums(x, y, player, np.unique(player))
    want = [np.corrcoef(x[:, 0], y[:, 0])[0, 1], np.corrcoef(x[1:, 1], y[1:, 1])[0, 1]]
    assert A.corr(s.sum(0))[:2] == pytest.approx(want)
    assert A.boot(np.ones((1, 20)), s)[0] == pytest.approx(A.corr(s.sum(0)))
    r, mine = np.array([0.6, 0.2, 0.2]), np.array([True, False, False])
    assert A.gap(r, mine, "most") == pytest.approx(0.4)
    assert A.gap(r, mine, "least") == pytest.approx(-0.4)


def test_the_three_calls():
    assert A.call(0.1, 0.02, 0.2) == "held"
    assert A.call(-0.1, -0.2, -0.02) == "failed"
    assert A.call(-0.01, -0.1, 0.04) == "failed"  # wrong way, top under 0.05
    assert A.call(-0.01, -0.1, 0.06) == "unclear"
    assert A.call(0.01, -0.02, 0.04) == "unclear"
