"""VOE version 4: a targeted pass is paid once, half to each man, and nothing else moves."""

from __future__ import annotations

import polars as pl
import pytest
from polars.testing import assert_frame_equal

from pcf.experts.voe import half_each as H
from pcf.experts.voe import values as V

c = pl.col


def _plays() -> pl.DataFrame:
    """A completion, an interception, a sack, a throwaway and a run."""
    return pl.DataFrame(
        {
            "season": [2020] * 5,
            "pass": [1.0, 1.0, 1.0, 1.0, 0.0],
            "sack": [0.0, 0.0, 1.0, 0.0, 0.0],
            "passer_player_id": ["q", "q", "q", "q", None],
            "receiver_player_id": ["r", "r", None, None, None],
            "rusher_player_id": [None, None, None, None, "q"],
            "sresid": [2.0, -4.0, -1.5, -0.5, 1.0],
        }
    )


def test_the_two_halves_are_the_play_once():
    x = H.credit(_plays())
    two = x.filter(H.targeted())
    assert two.height == 2  # the interception is shared like any throw
    assert (two["qb_credit"] + two["receiver_credit"]).to_list() == two["sresid"].to_list()
    assert two["qb_credit"].to_list() == [1.0, -2.0]


def test_sacks_and_unnamed_targets_stay_the_passers():
    x = H.credit(_plays()).filter(~H.targeted())
    assert x["qb_credit"].to_list() == [-1.5, -0.5]
    assert x["receiver_credit"].null_count() == 2


def test_tables_hold_the_shared_sums_and_the_old_counts():
    p = _plays()
    t = H.pass_tables(p)
    assert t["qb"]["x"].to_list() == [1.0 - 2.0 - 1.5 - 0.5]
    assert t["qb"]["n"].to_list() == [4]
    assert t["receiver"]["x"].to_list() == [-1.0]
    assert t["receiver"]["n"].to_list() == [2]


def test_a_receivers_value_is_half_and_the_old_functions_are_untouched():
    p = _plays()
    before = p.clone()
    old = V.epa_xn(p.filter(c("pass") == 1), "receiver_player_id", "sresid")
    new = H.pass_tables(p)["receiver"]
    half = V.value(new, V.K["receiver"], True).sort("season")["v"]
    whole = V.value(old, V.K["receiver"], True).sort("season")["v"]
    assert half.to_list() == pytest.approx([v / 2 for v in whole.to_list()])
    assert_frame_equal(p, before)
    assert V.K == {"qb": 200.0, "back": 100.0, "receiver": 60.0, "rush": 300.0,
                   "cover": 300.0, "run_d": 300.0}  # fmt: skip
