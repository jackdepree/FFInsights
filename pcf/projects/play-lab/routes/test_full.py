"""Checks on version 4's rules. ``pytest test_full.py``."""

from __future__ import annotations

import hashlib

import full
import numpy as np
import pytest

DATA = full.inputs()
N = 2000


def go(man, n=N, seed=3, **kw):
    return full.play(full.draws(n, seed), man, DATA, **kw)


def test_the_same_dice_replay_and_a_change_keeps_the_luck():
    a, b = go(True), go(True)
    assert all(np.array_equal(a[k], b[k]) for k in ("complete", "pick", "target", "T"))
    c = go(True, knobs=dict(pbu=0.9))
    assert np.array_equal(a["target"], c["target"]) and np.array_equal(a["spot"], c["spot"])
    assert c["broken_up"].sum() > a["broken_up"].sum()


def test_every_play_ends_once():
    for man in (True, False):
        o = go(man)
        assert o["done"].all()
        ends = o["complete"].astype(int) + o["pick"] + o["broken_up"]
        assert ends.max() <= 1


def test_no_hands_no_breakups():
    o = go(False, knobs=dict(pbu=0.0, lane=0.0, edge=0.0))
    assert not o["broken_up"].any() and not o["pick"].any()


def test_players_stay_on_the_field_and_do_not_stand_inside_each_other():
    o = go(True, n=400, record=True)
    r = np.stack([f["r"] for f in o["frames"]])
    d = np.stack([f["d"] for f in o["frames"]])
    assert np.abs(r[..., 0]).max() <= 26.65 + 0.5
    gap = np.linalg.norm(r[1:, :, :, None] - d[1:, :, None], axis=-1)
    assert np.quantile(gap.min((2, 3)), 0.01) > 0.4
    assert np.isfinite(r).all() and np.isfinite(d).all()


def test_the_pocket_can_set_the_throw_time_and_the_spot():
    base = go(False)
    early = go(False, t_throw=np.full(N, 1.2, np.float32), qb=(3.0, -8.0))
    assert np.allclose(early["T"], 1.2) and np.array_equal(early["t_want"], base["t_want"])
    assert np.median(early["air"]) < np.median(base["air"])


def test_step_halved(monkeypatch):
    a = {man: go(man, n=8000)["complete"].mean() for man in (True, False)}
    monkeypatch.setattr(full, "DT", 0.025)
    monkeypatch.setattr(full, "STEPS", 440)
    for man in (True, False):
        assert abs(go(man, n=8000)["complete"].mean() - a[man]) < 0.02


def test_combinations():
    w = np.array(DATA["weights"])
    assert np.isclose(w.sum(), 1) and w.min() > 0.02
    assert all(len(c[0]) == 5 and sorted(c[1]) == sorted(full.MEN) for c in full.CONCEPTS.values())


PRINT = {True: "6ca1b882f9c4", False: "1b834f16bfba"}  # version 4, before 4.1's code


@pytest.mark.parametrize("man", [True, False])
def test_version_4_replays(man):
    o = go(man, n=1000)
    keys = ("complete", "pick", "broken_up", "target", "spot", "T")
    got = hashlib.sha256(b"".join(np.ascontiguousarray(o[k]).tobytes() for k in keys)).hexdigest()
    assert got[:12] == PRINT[man]


@pytest.mark.parametrize("man", [True, False])
def test_the_four_switches_run_and_keep_the_luck(man):
    for k in sorted(full.ALL):
        o = go(man, n=600, sw=frozenset({k}))
        assert o["done"].all() and np.isfinite(o["end_d"]).all()
        assert not (o["complete"] & o["away"]).any()
    on = go(man, n=600, sw=full.ALL)
    assert np.array_equal(on["concept"], go(man, n=600)["concept"])


def test_passes_miss_more_the_deeper_they_go():
    o = go(False, n=6000, sw=frozenset({"miss"}))
    short, deep = o["air"] < 5, o["air"] > 18
    assert (~o["catchable"])[deep].mean() > (~o["catchable"])[short].mean() + 0.1


PRINT41 = {True: "bca75b90c720", False: "9fbd2c90457a"}  # version 4.1, before 4.2's code


@pytest.mark.parametrize("man", [True, False])
def test_version_41_replays(man):
    o = go(man, n=1000, sw=full.ALL, far=np.inf)
    keys = ("complete", "pick", "broken_up", "target", "spot", "T")
    got = hashlib.sha256(b"".join(np.ascontiguousarray(o[k]).tobytes() for k in keys)).hexdigest()
    assert got[:12] == PRINT41[man]


@pytest.mark.parametrize("man", [True, False])
def test_the_42_switches_run(man):
    for k in ("sit", "read", "check", "turn"):
        o = go(man, n=600, sw=frozenset({k}), far=np.inf)
        assert o["done"].all() and np.isfinite(o["end_d"]).all()
    o = go(man, n=600, sw=full.V42, far=np.inf)
    assert o["done"].all() and (o["T"] <= o["t_want"] + full.DT).all()
    assert not (o["complete"] & o["away"]).any()


def test_a_fast_man_cannot_turn_on_the_spot():
    vel = np.array([[8.0, 0.0]], full.F)
    new = full._turn(vel, np.array([[8.0, 3.0]], full.F))
    assert new[0, 1] <= full.TURN["side"] * full.DT + 1e-4


PRINT42 = {True: "2aee61e2441b", False: "d1f6df3dea1f"}  # version 4.2, before 4.3's code


@pytest.mark.parametrize("man", [True, False])
def test_version_42_replays(man):
    o = go(man, n=1000, sw=full.V42, far=np.inf)
    keys = ("complete", "pick", "broken_up", "target", "spot", "T")
    got = hashlib.sha256(b"".join(np.ascontiguousarray(o[k]).tobytes() for k in keys)).hexdigest()
    assert got[:12] == PRINT42[man]


@pytest.mark.parametrize("man", [True, False])
def test_the_43_switches_run(man):
    for k in ("mirror", "rally", "cut", "qb", "pick"):
        o = go(man, n=600, sw=full.V42 | {k}, far=np.inf)
        assert o["done"].all() and np.isfinite(o["end_d"]).all()


def test_the_choice_between_two_open_men():
    order = np.array([[0, 1, 2, 3, 4]] * 2)
    open_ = np.array([[False, True, False, True, False]] * 2)
    clear = np.array([[0, 2, 0, 4, 0], [0, 2, 0, 9, 0]], full.F)
    assert full.choose(clear, open_, order).tolist() == [1, 3]


def test_a_hard_cut_costs_speed_and_a_straight_run_does_not():
    top, brake = np.array([10.0], full.F), np.array([10.0], full.F)
    vel = np.array([[9.0, 0.0]], full.F)
    cut = full._cut(vel, np.array([[0.0, 9.0]], full.F), vel, top, brake)
    assert cut[0, 0] < 9.0 and cut[0, 1] == 0
    assert np.allclose(full._cut(vel, vel, vel, top, brake), vel)
