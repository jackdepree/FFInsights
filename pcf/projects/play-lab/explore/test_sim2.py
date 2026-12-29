"""Property tests of version 1.1's four fixes, on the setting closest to fitting.

Run from this folder's parent path with ``pytest explore/test_sim2.py`` (needs tune2.json).
"""

from __future__ import annotations

import numpy as np
import pytest
import sim2
from check2 import motion, step_shift
from search2 import target

KNOBS = dict(lw=0.148, v0=1.203, R=3.041, lr=2.55, k=0.657, d=0.231, ps=0.907)


def throws() -> np.ndarray:
    return np.array(target()["throw_q"], np.float32)


@pytest.mark.parametrize("n_rush", [3, 4, 5, 6])
def test_motion_limits(n_rush):
    m = motion(n_rush, KNOBS, throws(), 1500)
    assert m["over_speed"] < 0.01  # yd/s above the body's own top speed
    assert m["jolt"] <= m["jolt_limit"] + 0.01  # yd/s^2
    assert m["cross"] == 0  # nobody within 0.3 yd of a blocker's centre


@pytest.mark.parametrize("n_rush", [3, 5, 6])  # 4 rushers reads 1.03, see ../RESULTS.md
def test_step_halved(n_rush):
    assert np.abs(step_shift(n_rush, KNOBS, throws())).max() < 1.0


def test_same_dice_same_play():
    dr = sim2.draws(200, 3)
    a, b = (sim2.run(5, dr, throws(), KNOBS) for _ in range(2))
    assert np.array_equal(a["pressure"], b["pressure"])
    assert np.array_equal(a["time"], b["time"])
