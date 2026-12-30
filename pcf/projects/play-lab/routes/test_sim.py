"""Property tests of the one-on-one lab: movement limits, sight, shared dice, the time step.

Run with ``PYTHONPATH=. pytest test_sim.py`` from this folder. No real data is read.
"""

from __future__ import annotations

import numpy as np
import pytest
import sim

# stand-in inputs, near the real quantiles, so the tests need no data
_AIR = dict(hitch=(4, 10), out=(3, 6), slant=(5, 8), drag=(2, 6), go=(19, 34))
INPUTS = dict(
    times={r: np.linspace(1.5, 3.5, 100).tolist() for r in sim.ROUTES},
    air={r: np.linspace(*_AIR[r], 100).tolist() for r in sim.ROUTES},
)
CUSHION = 6.0
CASES = [(r, m) for r in sim.ROUTES for m in (True, False)]


def play(route, man, n=2000, seed=3, **kw):
    return sim.run(route, man, sim.draws(n, seed), INPUTS, CUSHION, **kw)


@pytest.mark.parametrize(("route", "man"), CASES)
def test_motion_limits(route, man):
    f = sim.FIXED
    frames = play(route, man, record=True)["frames"]
    top = f["top"]
    for a, b in zip(frames[:-1], frames[1:], strict=True):
        live = ~b["done"]
        for v in ("vr", "vd"):
            assert np.sqrt((b[v][live] ** 2).sum(-1)).max(initial=0) <= top + 0.01
            step = np.sqrt(((b[v][live] - a[v][live]) ** 2).sum(-1)).max(initial=0)
            assert step / f["dt"] <= f["jolt"] + 0.01
        gap = np.sqrt(((b["r"] - b["d"]) ** 2).sum(-1))[live]
        assert gap.min(initial=9) > f["body"] - 0.25  # nobody runs through the other


@pytest.mark.parametrize(("route", "man"), CASES)
def test_step_halved(route, man):
    a = play(route, man, n=20000)
    b = play(route, man, n=20000, dt=sim.FIXED["dt"] / 2)
    for key in ("complete", "pick"):
        assert abs(a[key].mean() - b[key].mean()) < 0.01, key
    assert abs(a["sep"].mean() - b["sep"].mean()) < 0.15


@pytest.mark.parametrize("man", [True, False])
def test_defender_cannot_see_a_break_before_it_happens(man):
    """Hitch and go are the same run until the break, so the defender must be too."""
    a = play("hitch", man, record=True)["frames"]
    b = play("go", man, record=True)["frames"]
    early = int(0.5 / sim.FIXED["dt"])  # before the break, and before any ball can have been seen
    for x, y in zip(a[:early], b[:early], strict=True):
        assert np.allclose(x["d"], y["d"], atol=1e-4)


@pytest.mark.parametrize("route", sim.ROUTES)
def test_placement_is_unknown_before_the_throw(route):
    a = play(route, True, record=True, knobs=dict(err=0.1))
    b = play(route, True, record=True, knobs=dict(err=1.8))
    for x, y in zip(a["frames"], b["frames"], strict=False):
        before = x["t"] < a["T"] + sim.FIXED["see_ball"]
        assert np.allclose(x["r"][before], y["r"][before])
        assert np.allclose(x["d"][before], y["d"][before])


def test_same_dice_same_play():
    a, b = play("out", True), play("out", True)
    assert np.array_equal(a["complete"], b["complete"])
    assert np.array_equal(a["sep"], b["sep"])


def test_more_cushion_more_room_on_a_hitch():
    a = play("hitch", True, change=dict(cushion=2.0))
    b = play("hitch", True, change=dict(cushion=-2.0))
    assert a["sep"].mean() > b["sep"].mean()
