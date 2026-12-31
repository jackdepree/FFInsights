"""Pocket 1.0's switches: off is 1.8; the late die frees blocked men; the unblocked first try
has its own chance.

Run from this folder with PYTHONPATH=../explore;.
"""

from __future__ import annotations

import numpy as np
import shape10
import shape11
import sim6

Q = np.full(1, 8.0, np.float32)
PLAYS = 1000
KNOBS = {"bust": 0.2, "ps": 0.6, "lr": 1e-6, "late": 0.15, "psf": 0.9}


def _run(on, throw=8.0, **over):
    q = np.full(1, throw, np.float32)
    return sim6.run(4, shape11.draws(PLAYS, 7), q, {**KNOBS, **over}, on=on)


def test_switches_off_or_idle_reproduce_1_8():
    a = _run(shape10.CHANGES)
    b = _run((*shape10.CHANGES, "late", "headon"), late=0.0, psf=0.6)
    for key in ("sack", "time", "t_win"):
        np.testing.assert_array_equal(a[key], b[key])


def test_late_die_frees_blocked_men_only_after_2_5_s():
    a, b = _run(shape10.CHANGES), _run((*shape10.CHANGES, "late"))
    new = np.isfinite(b["t_win"]) & ~np.isfinite(a["t_win"])
    assert new.sum() > 100
    assert b["t_win"][new].min() >= 2.5 - 1e-4
    assert b["pressure"].mean() > a["pressure"].mean()


def test_head_on_chance_only_moves_plays_with_an_unblocked_man():
    a = _run((*shape10.CHANGES, "headon"), 2.4, psf=0.45, lr=2.0)
    b = _run((*shape10.CHANGES, "headon"), 2.4, psf=0.95, lr=2.0)
    none = ~a["loose0"][:, :4].any(1)
    np.testing.assert_array_equal(a["sack"][none], b["sack"][none])
    assert b["sack"][~none].mean() > a["sack"][~none].mean()


def test_five_rushers_run_with_every_switch():
    o = sim6.run(5, shape11.draws(200, 7), Q, KNOBS, on=shape11.CHANGES)
    assert 0 < o["pressure"].mean() <= 1
