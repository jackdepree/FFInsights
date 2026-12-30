"""Checks on the running-play lab: who blocks whom, speeds, shared dice and what the back can see."""

from __future__ import annotations

from math import hypot

import pytest
from back import KINDS, SPEEDS, Back, run_play
from gate import plays
from world import MIN_HOLD, Play, assignments, draws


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


def test_no_block_is_beaten_before_the_minimum_hold():
    for i in range(40):
        first: dict = {}
        seen = [0]

        def watch(play, _, first=first, seen=seen):
            for n, m in play.men.items():
                if not m.offense and m.on:
                    first.setdefault(n, play.t)
            for t, d in play.sheds_log[seen[0] :]:
                assert t - first[d] >= MIN_HOLD - 0.1, (d, t, first[d])
            seen[0] = len(play.sheds_log)

        run_play(("zone", "gap")[i % 2], 6 + i % 3, draws(5, i), "smart", watch)


def test_a_blind_linebacker_still_steps_and_the_deep_safety_comes_down():
    play = Play("zone", 7, draws(6, 0))
    play.t = 1.5
    mlb = play.men["MLB"]
    for k in ("LT", "LG", "C", "RG", "RT"):
        play.men[k].vx = 2.0
    rb = play.men["RB"]
    wall = play.men["NT"]
    wall.x, wall.y = (rb.x + mlb.x) / 2, (rb.y + mlb.y) / 2
    vx, vy = play._defense("MLB")
    assert "MLB" in play.blind and vx > 0 and vy < 0
    assert play._defense("FS")[1] < 0


def test_the_two_speeds_share_the_play_up_to_the_handoff():
    rows = []
    for press in SPEEDS:
        got: list = []
        run_play("gap", 7, draws(7, 1), "smart",
                 lambda p, _, got=got: got.append([(m.x, m.y) for m in p.men.values()]) if p.t <= 1.2 else None, press)
        rows.append(got)
    assert rows[0] == rows[1]


def test_four_processes_give_the_same_plays_as_one():
    assert plays(SPEEDS[1], workers=4, n=60) == plays(SPEEDS[1], workers=1, n=60)


@pytest.mark.parametrize("box", [6, 7, 8])
def test_eleven_a_side_and_every_corner_has_a_receiver(box):
    play = Play("zone", box, draws(8, 0))
    assert sum(m.offense for m in play.men.values()) == 11
    assert sum(not m.offense for m in play.men.values()) == 11
    assert (play.take["WL"], play.take["WR"]) == ("LCB", "RCB")


def test_a_corner_reads_late_then_stays_outside_the_back():
    play = Play("zone", 7, draws(8, 1))
    corner = play.men["RCB"]
    play.t = 0.3
    assert play._defense("RCB") == (0.0, 1.0)
    play.t = 1.5
    play._defense("RCB")
    assert corner.goal[0] >= 7.0 and corner.goal[0] > play.men["RB"].x
