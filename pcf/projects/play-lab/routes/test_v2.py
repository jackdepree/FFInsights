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
# version 2's man-coverage outputs, taken before any version 2.1 code (same inputs)
V2 = dict(
    hitch="bf331ffb1984",
    out="807e0b619f5f",
    slant="4cbabcc831ab",
    drag="d397472ae7c0",
    go="c50f799429f3",
)
V21 = ALL | {"sit", "stay", "face"}


# version 2.1's, taken before any round-three code
V21_PRINT = dict(
    hitch="f909794f966b",
    out="fe331f741b4e",
    slant="bb8a14a3e879",
    drag="cf860fccda15",
    go="1ee13ece63f3",
)
V3 = V21 | {"spot", "turn", "lane", "settle"}


def fingerprint(o):
    keys = ("complete", "pick", "broken_up", "sep", "spot", "T")
    return hashlib.sha1(b"".join(np.asarray(o[k]).tobytes() for k in keys)).hexdigest()[:12]


@pytest.mark.parametrize(("route", "man"), CASES)
def test_version_1_replays(route, man):
    assert fingerprint(play(route, man)) == V1[route, man]


@pytest.mark.parametrize("route", sim.ROUTES)
def test_version_2_replays(route):
    assert fingerprint(play(route, True, sw=ALL)) == V2[route]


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


@pytest.mark.parametrize("route", sim.ROUTES)
def test_version_21_replays(route):
    assert fingerprint(play(route, True, sw=V21)) == V21_PRINT[route]


@pytest.mark.parametrize("route", sim.ROUTES)
def test_round_three_motion_and_step_halved(route):
    f = sim.FIXED
    frames = play(route, True, sw=V3, record=True)["frames"]
    for a, b in zip(frames[:-1], frames[1:], strict=True):
        live = ~b["done"]
        for v in ("vr", "vd"):
            assert np.sqrt((b[v][live] ** 2).sum(-1)).max(initial=0) <= f["top"] + 0.01
            step = np.sqrt(((b[v][live] - a[v][live]) ** 2).sum(-1)).max(initial=0)
            assert step / f["dt"] <= f["jolt"] + 0.01
    a = play(route, True, n=20000, sw=V3)
    b = play(route, True, n=20000, sw=V3, dt=f["dt"] / 2)
    for key in ("complete", "pick", "broken_up"):
        assert abs(a[key].mean() - b[key].mean()) < 0.012, key


def test_position_knobs_move_the_ball_the_right_way():
    args = dict(n=20000, sw=V3 - {"lane"})
    none = play("slant", True, knobs=dict(edge=0.0), **args)
    full = play("slant", True, knobs=dict(edge=1.0), **args)
    assert full["broken_up"][full["nearer"]].mean() > none["broken_up"][none["nearer"]].mean()
    off = play("slant", True, n=20000, sw=V3, knobs=dict(lane=0.0))
    on = play("slant", True, n=20000, sw=V3, knobs=dict(lane=1.0))
    assert not off["lane_hit"].any() and on["lane_hit"].any()
    assert not (on["complete"] & on["lane_hit"]).any()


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


@pytest.mark.parametrize("route", sim.ROUTES)
def test_version_21_motion_and_trailing(route):
    f = sim.FIXED
    o = play(route, True, sw=V21, record=True)
    for a, b in zip(o["frames"][:-1], o["frames"][1:], strict=True):
        live = ~b["done"]
        for v in ("vr", "vd"):
            assert np.sqrt((b[v][live] ** 2).sum(-1)).max(initial=0) <= f["top"] + 0.01
            step = np.sqrt(((b[v][live] - a[v][live]) ** 2).sum(-1)).max(initial=0)
            assert step / f["dt"] <= f["jolt"] + 0.01
    # whoever looked back was not between the receiver and the line when the ball could be seen
    when = o["T"] + f["see_ball"]
    k = np.ceil(np.maximum(when, o["t_arr"] - f["late_look"]) / f["dt"] - 1e-6).astype(int)
    k = np.minimum(k, len(o["frames"]) - 1)
    rows = np.arange(len(k))
    r = np.stack([x["r"] for x in o["frames"]])[k, rows]
    d = np.stack([x["d"] for x in o["frames"]])[k, rows]
    assert not (o["hip"] & (d[:, 1] - r[:, 1] < -sim.ATTACH["hip_behind"] - 0.3)).any()


def test_thrown_keeps_one_of_each_pair():
    gap = np.random.default_rng(1).random((3, 1000))
    m = sim.thrown(gap)
    assert (m.sum(-1) == 500).all() and (m[:, :500] != m[:, 500:]).all()
    assert gap[m].mean() > gap.mean()


@pytest.mark.parametrize("route", sim.ROUTES)
def test_version_21_step_halved(route):
    a = play(route, True, n=20000, sw=V21)
    b = play(route, True, n=20000, sw=V21, dt=sim.FIXED["dt"] / 2)
    for key in ("complete", "pick", "broken_up"):
        assert abs(a[key].mean() - b[key].mean()) < 0.01, key
    assert abs(a["sep"].mean() - b["sep"].mean()) < 0.15
