"""Version 2's switches: version 1 replays exactly, and the movement limits hold with them on.

Run with ``PYTHONPATH=. pytest test_v2.py`` from this folder. No real data is read.
"""

from __future__ import annotations

import hashlib

import numpy as np
import pytest
import sim
import test_sim
from test_sim import CASES, play

test_sim.INPUTS["hole_share"] = 0.5  # only version 2 reads it

# version 1's outputs, taken before any version 2 code (n=2000, seed 3, stand-in inputs)
V1 = {
    ("hitch", True): "587525ddea7a",
    ("hitch", False): "630991f04da3",
    ("out", True): "d51f0b4ec9f1",
    ("out", False): "aa559f8fbd85",
    ("slant", True): "b0854c6620df",
    ("slant", False): "da650b4efdc5",
    ("drag", True): "2d58f969fd36",
    ("drag", False): "8b013f706894",
    ("go", True): "9dc241693bbf",
    ("go", False): "635e6f55812e",
}
ALL = frozenset({"attach", "wait", "hole"})


@pytest.mark.parametrize(("route", "man"), CASES)
def test_version_1_replays(route, man):
    o = play(route, man)
    keys = ("complete", "pick", "broken_up", "sep", "spot", "T")
    got = hashlib.sha1(b"".join(np.asarray(o[k]).tobytes() for k in keys)).hexdigest()[:12]
    assert got == V1[route, man]


@pytest.mark.parametrize("route", sim.ROUTES)
def test_motion_limits(route):
    f = sim.FIXED
    frames = play(route, True, sw=ALL, record=True)["frames"]
    for a, b in zip(frames[:-1], frames[1:], strict=True):
        live = ~b["done"]
        for v in ("vr", "vd"):
            assert np.sqrt((b[v][live] ** 2).sum(-1)).max(initial=0) <= f["top"] + 0.01
            step = np.sqrt(((b[v][live] - a[v][live]) ** 2).sum(-1)).max(initial=0)
            assert step / f["dt"] <= f["jolt"] + 0.01
        gap = np.sqrt(((b["r"] - b["d"]) ** 2).sum(-1))[live]
        assert gap.min(initial=9) > f["body"] - 0.25


@pytest.mark.parametrize("route", sim.ROUTES)
def test_step_halved(route):
    a = play(route, True, n=20000, sw=ALL)
    b = play(route, True, n=20000, sw=ALL, dt=sim.FIXED["dt"] / 2)
    for key in ("complete", "pick", "broken_up"):
        assert abs(a[key].mean() - b[key].mean()) < 0.01, key
    assert abs(a["sep"].mean() - b["sep"].mean()) < 0.15


def test_trailing_defender_never_intercepts():
    o = play("go", True, n=20000, sw=ALL, knobs=dict(pick=0.5, pbu=1.0))
    assert not (o["pick"] & ~o["hip"]).any()
    assert (o["pick"] & o["hip"]).any()


def test_hole_only_moves_the_plays_it_is_on():
    a = play("drag", True, n=5000, sw=ALL - {"hole"})
    b = play("drag", True, n=5000, sw=ALL)
    off = ~b["hole"]
    assert np.array_equal(a["complete"][off], b["complete"][off])
    assert np.allclose(a["sep"][off], b["sep"][off])
