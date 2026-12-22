"""Night batch N25: the VOE recreation and team labels don't depend on row order (F908)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import polars as pl
from polars.testing import assert_frame_equal

from pcf.experts.voe import line, run, values

c = pl.col
FIRST_LOOK = Path(__file__).resolve().parents[3] / "projects" / "voe" / "explore" / "first_look.py"


def _first_look():
    spec = importlib.util.spec_from_file_location("voe_first_look", FIRST_LOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _on_field(seasons=(2016, 2017, 2018), games=8, plays=60, seed=0) -> pl.DataFrame:
    """22 players a play; two receivers share a position label, as on real depth charts."""
    rng = np.random.default_rng(seed)
    labels = ["QB", "RB", "WR", "WR", "TE", "LT", "LG", "C", "RG", "RT", "FB"]
    group = {"QB": "QB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE"}
    rows = []
    for s in seasons:
        for g in range(games):
            for p in range(plays):
                resid = float(rng.normal())
                for side in ("offense", "defense"):
                    for i, lab in enumerate(labels):
                        rows.append(
                            (f"{s}_{g:02d}", p, s, g + 1, f"{side[0]}{i}_{rng.integers(3)}",
                             group.get(lab, "OL"), resid if side == "offense" else -resid, side,
                             lab, resid, "pass" if p % 2 else "run")
                        )  # fmt: skip
    cols = ["game_id", "play_id", "season", "week", "gsis_id", "group", "y", "side",
            "position_label", "resid", "play_type"]  # fmt: skip
    return pl.DataFrame(rows, schema=cols, orient="row")


def test_recreation_is_the_same_for_any_row_order():
    fl = _first_look()
    fl.SEASONS = [2016, 2017, 2018]
    on = _on_field()
    keys = ["game_id", "play_id", "side", "position_label"]
    cols = [*keys, "gsis_id", "rating", "exp_voe", "real_voe"]
    a = fl.recreation(on).select(cols).sort(keys)
    b = fl.recreation(on.sample(fraction=1.0, shuffle=True, seed=5)).select(cols).sort(keys)
    assert_frame_equal(a, b, rel_tol=1e-9, abs_tol=1e-9)


def _tied() -> pl.DataFrame:
    """Twenty players, each with as many plays for one team as for the other."""
    ids = [f"p{i}" for i in range(20)]
    return pl.DataFrame(
        {"gsis_id": ids * 2, "season": [2020] * 40, "team": ["ZZZ"] * 20 + ["AAA"] * 20}
    )


def test_a_tied_player_gets_the_same_team_every_time():
    t = _tied()
    for seed in range(5):
        shuffled = t.sample(fraction=1.0, shuffle=True, seed=seed)
        assert set(run.main_team(shuffled)["team"]) == {"AAA"}
        assert set(line.team_of(shuffled)["team"]) == {"AAA"}


def test_a_tied_player_gets_the_same_group():
    on = pl.DataFrame(
        {
            "gsis_id": ["a", "a"],
            "season": [2020, 2020],
            "group": ["WR", "RB"],
            "side": ["offense"] * 2,
        }
    )
    assert values.player_info(on)["group"].to_list() == ["RB"]
    assert values.player_info(on.reverse())["group"].to_list() == ["RB"]
