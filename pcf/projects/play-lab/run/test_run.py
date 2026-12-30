"""Checks on the running-play lab: who blocks whom, speeds, shared dice and what the back can see."""

from __future__ import annotations

from math import hypot

import pytest
from back import KINDS, Back, run_play
from world import Play, assignments, draws


@pytest.mark.parametrize(("box", "free"), [(6, 0), (7, 1), (8, 2)])
@pytest.mark.parametrize("run", ["zone", "gap"])
def test_box_count_leaves_free_men(run, box, free):
    play = Play(run, box, draws(1, 0))
    assert len(play.unblocked) == free
    take, climb = assignments(run, box)
    assert set(take.values()) | set(climb.values()) <= set(play.men)


@pytest.mark.parametrize("kind", KINDS)
def test_nobody_beats_his_top_speed_and_play_ends(kind):
    def check(play, _):
        for m in play.men.values():
            assert m.speed <= m.top + 0.01, m.name

    for i in range(5):
        play, _ = run_play(("zone", "gap")[i % 2], 6 + i % 3, draws(2, i), kind, check)
        assert play.end and play.yards is not None


def test_same_dice_same_play_and_same_blocking_before_the_handoff():
    a, _ = run_play("zone", 7, draws(3, 0))
    b, _ = run_play("zone", 7, draws(3, 0))
    assert (a.end, a.yards) == (b.end, b.yards)
    seen = {}
    for kind in KINDS:
        rows = []
        run_play("gap", 8, draws(3, 1), kind,
                 lambda p, _, rows=rows: rows.append([(m.x, m.y) for m in p.men.values()]) if p.t <= 1.0 else None)
        seen[kind] = rows
    assert all(seen[k] == seen["smart"] for k in KINDS)


def test_hidden_and_behind_men_are_not_seen():
    play = Play("zone", 7, draws(4, 0))
    rb, c, mlb = play.men["RB"], play.men["C"], play.men["MLB"]
    for i, m in enumerate(play.men.values()):
        m.x, m.y = 20.0 + i, 20.0
    rb.x, rb.y = 0.0, -5.0
    c.x, c.y = 0.0, -2.0
    mlb.x, mlb.y = 0.0, 3.0  # straight behind the centre
    play.men["LE"].x, play.men["LE"].y = 0.0, -12.0  # behind the back
    back, oracle = Back("smart"), Back("all")
    back.see(play)
    oracle.see(play)
    assert "MLB" not in back.memory and "LE" not in back.memory and "C" in back.memory
    assert "MLB" in oracle.memory and "LE" in oracle.memory
    mlb.x = 2.0  # steps out
    back.see(play)
    mlb.x = 0.0  # and hides again: he stays where he was last seen
    back.see(play)
    assert hypot(back.memory["MLB"][0] - 2.0, back.memory["MLB"][1] - 3.0) < 1e-9
