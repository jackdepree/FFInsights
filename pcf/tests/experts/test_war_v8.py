# ruff: noqa: E501
"""war decision 0150: with `VOE_IN_FORECAST` off (version 8) VOE is no input of the forecast; in
both versions the board's VOE column counts one season's plays and the flags agree with its final
`war_season`."""

import ast
from pathlib import Path

import polars as pl
import pytest

from pcf.experts.war import board as B
from pcf.experts.war import ratings as R
from pcf.experts.war import run as X
from pcf.experts.war import split

c = pl.col
WAR = Path(X.__file__).parent


def _calls(node) -> set[str]:
    return {
        f"{n.func.value.id}.{n.func.attr}"
        for n in ast.walk(node)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and isinstance(n.func.value, ast.Name)
    }


def _assigns(tree, name):
    return [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Assign) and [getattr(t, "id", None) for t in n.targets] == [name]
    ]  # fmt: skip


def test_voe_reaches_the_forecast_only_behind_the_setting():
    tree = ast.parse((WAR / "run.py").read_text(encoding="utf-8"))
    column, gated = _assigns(tree, "voe_raw"), _assigns(tree, "V")
    assert len(column) == 1 and len(gated) == 1
    assert {"R.voe", "R.season_chances"} <= _calls(column[0])
    # the forecast's VOE values exist only when the setting is on
    assert isinstance(gated[0].value, ast.IfExp)
    assert gated[0].value.test.id == "VOE_IN_FORECAST" and gated[0].value.orelse.value is None
    inside = {id(n) for a in (column[0], gated[0]) for n in ast.walk(a)}
    for n in ast.walk(tree):
        if id(n) in inside:
            continue
        if isinstance(n, ast.Attribute):
            assert n.attr != "voe", f"f.voe read outside the two allowed places, line {n.lineno}"
            assert not (getattr(n.value, "id", "") == "R" and n.attr == "season_chances")
    used = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Name) and n.id == "voe_raw" and isinstance(n.ctx, ast.Load)
    ]  # fmt: skip
    table = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "ratings_table"
    ]  # fmt: skip
    assert len(used) == 1 and any(used[0] is a for a in table[0].args)


@pytest.mark.parametrize("module", ["gate", "opponent", "project", "priors", "seat", "sizing"])
def test_the_forecasts_other_modules_never_name_voe(module):
    tree = ast.parse((WAR / f"{module}.py").read_text(encoding="utf-8"))
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    text = {
        n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
    }
    assert "voe" not in names and "Pv" not in text and not any(t.startswith("voe/") for t in text)


def test_the_setting_off_leaves_voe_out_of_the_base_and_on_is_the_version_in_use():
    assert X.setting(False) == (["uv0", "std"], 8)
    assert X.setting(True) == (["uv0", "std", "Pv"], 7)
    assert X.VOE_IN_FORECAST and X.setting(True) == (X.BASE, X.VERSION)


def _plays():
    """2020: quarterback q throws 3 (2 to w), back b runs 2. 2019: q throws 10, outside 2020."""
    rows = [(2020, "pass", "q", "w", None)] * 2 + [(2020, "pass", "q", None, None)]
    rows += [(2020, "run", None, None, "b")] * 2 + [(2019, "pass", "q", "w", None)] * 10
    return pl.DataFrame(
        rows,
        schema=["season", "play_type", "passer_player_id", "receiver_player_id", "rusher_player_id"],
        orient="row",
    )  # fmt: skip


def _voe():
    """VOE's saved rows: offense `chances` pooled over three seasons, defense one season's."""
    return pl.DataFrame(
        {
            "gsis_id": ["q", "w", "b", "d", "gone"], "season": [2020] * 5,
            "job": ["qb", "receiver", "back", "rush", "qb"],
            "points": [0.1, 0.2, 0.3, 0.4, 0.5], "chances": [900.0, 500.0, 300.0, 250.0, 40.0],
        }
    )  # fmt: skip


def test_offense_chances_are_one_seasons_plays_and_defense_stays():
    got = dict(R.season_chances(_voe(), _plays()).select("gsis_id", "chances").iter_rows())
    assert got == {"q": 3.0, "w": 2.0, "b": 2.0, "d": 250.0, "gone": 0.0}


def test_the_comparison_columns_total_is_the_rate_times_this_seasons_plays():
    m = pl.DataFrame(
        {"pid": ["q"], "season": [2020], "side": ["o"], "grp": ["QB"], "n": [3], "team": ["T"]}
    )
    x = R.voe(R.season_chances(_voe(), _plays()), m, raw=True)
    assert float((x["v"] * x["n"]).sum()) == pytest.approx(0.1 * 3)


def test_the_flags_are_computed_on_the_split_season_value():
    n = 10
    old = pl.DataFrame(
        {
            "name": [f"p{i}" for i in range(n)], "grp": ["QB"] * n, "team": ["T"] * n,
            "war_forward": [float(i) for i in range(n)], "war_season": [float(i) for i in range(n)],
            "voe_war": [float(i) for i in range(n)],
        }
    )  # fmt: skip
    # the split turns the order round, so the whole-credit values would flag nobody
    new = pl.DataFrame(
        {"name": old["name"], "grp": old["grp"], "team": old["team"],
         "war_split": 0.0, "war_split_repeat": 0.0, "war_split_runs": 0.0,
         "war_split_runs_half": [float(n - i) for i in range(n)]}
    )  # fmt: skip
    got = split.final_board(old, new)
    assert got["flag"].sum() > 0
    assert got.sort("name")["war_season"].to_list() == [float(n - i) for i in range(n)]
    assert got["war_whole"].sum() == sum(range(n))
    assert B.flags(got)["flag"].to_list() == got["flag"].to_list()


def test_a_gap_of_exactly_forty_points_is_flagged():
    n = 5  # percentile gaps come in fifths, and 0.6 - 1.0 is just under 0.4 in floats
    board = pl.DataFrame(
        {"grp": ["QB"] * n, "war_season": [1.0, 2.0, 3.0, 4.0, 5.0], "voe_war": [1.0, 2.0, 5.0, 4.0, 3.0]}
    )  # fmt: skip
    assert B.flags(board)["flag"].to_list() == [False, False, True, False, True]


def test_the_saved_boards_flags_agree_with_its_war_season():
    path = X.FOLDER / X.BOARD
    board = pl.read_csv(path, infer_schema_length=None)
    again = B.flags(board)
    assert again["flag"].to_list() == board["flag"].to_list()
    assert (again["disagree"] - board["disagree"]).abs().max() < 1e-3
