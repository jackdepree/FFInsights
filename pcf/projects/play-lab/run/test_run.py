"""Checks on the running-play lab: who blocks whom, speeds, shared dice and what the back can see."""

from __future__ import annotations

from math import hypot

import pytest
from back import KINDS, Back, run_play
from gate import plays
import world
from world import MIN_HOLD, T_HANDOFF, Play, assignments, draws


@pytest.mark.parametrize("extras", [0, 1, 2])
@pytest.mark.parametrize("box", [6, 7, 8])
@pytest.mark.parametrize("run", ["zone", "gap"])
def test_the_box_men_left_over_are_box_minus_blockers(run, box, extras):
    if extras > 1 and box < 8:
        return
    take, climb = assignments(run, box, extras)
    men = world.lineup(box, extras)
    assert set(take) <= set(men) and set(take.values()) | set(climb.values()) <= set(men)
    boxed = {n for n in men if n in ("LE", "NT", "DT", "RE", "LLB", "MLB", "RLB", "SS")}
    left = boxed - set(take.values()) - set(climb.values())
    assert len(boxed) == box and len(left) == max(0, box - 6 - extras)
    assert left <= {"LE", "SS"}


def test_a_man_left_over_stands_until_after_the_handoff():
    play = Play("zone", 7, {**draws(1, 1), "bodies": 1.0})  # no extra blocker: the end is left
    assert "LE" not in play.assigned
    play.t = 0.9
    assert play._defense("LE") == (0.0, 0.0)
    play.t = 1.2
    assert play._defense("LE") != (0.0, 0.0)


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
                 lambda p, _, rows=rows: rows.append([(m.x, m.y) for m in p.men.values()]) if p.t <= T_HANDOFF else None)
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


def test_a_blind_linebacker_still_steps_and_the_deep_safety_comes_down(monkeypatch):
    monkeypatch.setattr(world, "SEES_FREE", False)  # the sight rule itself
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


def test_four_processes_give_the_same_plays_as_one():
    assert plays(workers=4, n=60) == plays(workers=1, n=60)


@pytest.mark.parametrize("box", [6, 7, 8])
def test_eleven_a_side_whoever_is_on_the_field(box):
    for u in (0.99, 0.5, 0.0):
        play = Play("zone", box, {**draws(8, 0), "bodies": u})
        assert sum(m.offense for m in play.men.values()) == 11
        assert sum(not m.offense for m in play.men.values()) == 11
        assert play.take["WR"] == "RCB" and len(play.backers) == box - 4


def test_a_corner_reads_late_then_stays_outside_the_back():
    play = Play("zone", 7, draws(8, 1))
    corner = play.men["RCB"]
    play.t = 0.3
    assert play._defense("RCB") == (0.0, 1.0)
    play.t = 1.5
    play._defense("RCB")
    assert corner.goal[0] >= 7.0 and corner.goal[0] > play.men["RB"].x


def test_the_quarterback_meets_the_back_at_the_handoff():
    for run in ("zone", "gap"):
        gap: list = []

        def watch(play, _, gap=gap):
            if play.t == T_HANDOFF:
                rb, qb = play.men["RB"], play.men["QB"]
                gap.append(hypot(rb.x - qb.x, rb.y - qb.y))

        run_play(run, 7, draws(9, 0), "smart", watch)
        assert gap and gap[0] < 1.2, gap


def test_linebackers_step_downhill_before_the_handoff():
    play, _ = Play("zone", 7, draws(9, 1)), None
    play.t = 0.6
    for n in ("LLB", "MLB", "RLB"):
        assert play._defense(n)[1] == -3.0


def test_the_double_team_is_left_by_one_second():
    for i in range(20):
        play, _ = run_play("zone", 7, draws(9, i))
        assert play.climbed == set(play.climb) or play.t < 1.0, (i, play.climbed)


def test_a_linebacker_who_sees_the_back_shades_toward_him(monkeypatch):
    monkeypatch.setattr(world, "EYES", True)
    play = Play("zone", 7, draws(9, 1))
    play.t = 0.6
    play.men["RB"].x, play.men["RB"].y = 10.0, -2.0  # out where he can be seen
    vx, vy = play._defense("RLB")
    assert vx > 1.0 and vy == -3.0


def test_a_deep_safety_stays_deep_while_the_back_is_behind_the_line(monkeypatch):
    monkeypatch.setattr(world, "LAST_LINE", True)
    play = Play("zone", 7, draws(9, 2))
    play.t = 1.0
    play.men["RB"].y = -3.0
    play._defense("FS")
    assert play.men["FS"].goal[1] >= world.SAFE_DEPTH


def test_the_last_man_stays_in_front_and_goes_when_the_back_is_near():
    play = Play("zone", 7, draws(9, 3))
    play.t = 1.5
    back, safety = play.men["RB"], play.men["FS"]
    back.x, back.y, back.vx, back.vy = 0.0, 2.0, 0.0, 9.0
    safety.x, safety.y = 2.0, 5.0
    for name, m in play.men.items():
        if not m.offense and name != "FS":
            m.x, m.y = 20.0, -5.0  # nobody else near
    assert play._last() == "FS"
    vx, vy = play._last_man("FS")
    assert vy > 0 and vx < 0  # giving ground and coming square
    assert (vx**2 + vy**2) ** 0.5 <= world.CONTROL * safety.top + 1e-6
    helper = play.men["MLB"]
    helper.x, helper.y = 1.0, 2.0  # beside the back, but the last man is 10 yd off
    safety.y = 12.0
    assert play._last_man("FS") is not None
    safety.y = 6.5  # within 6 yd: now the help counts
    assert play._last_man("FS") is None
    helper.x = 20.0
    safety.y = 4.0
    assert play._last_man("FS") is None


def test_a_run_that_reaches_five_yards_takes_a_real_gain():
    assert world.real_gain(0.0) == 5 and world.real_gain(0.999999) == world.GAIN_YARDS[-1]
    for i in range(40):
        play, _ = run_play("zone", 6, draws(9, i), "smart")
        if play.end == "drawn":
            assert play.men["RB"].y >= world.HAND_AT and play.yards == world.real_gain(play.dice["finish"])
            return
    raise AssertionError("no play reached 5 yards")


def test_the_free_safety_stays_off_the_ball_until_the_back_breaks_free():
    play = Play("zone", 7, draws(9, 3))
    play.t = 2.0
    back, safety = play.men["RB"], play.men["FS"]
    back.x, back.y, back.vx, back.vy = 0.0, 2.0, 0.0, 0.0
    safety.x, safety.y = 0.0, 8.0
    assert not play._broke()
    assert play._creep(safety)[1] > 0  # closer than his spot: he gives ground
    assert abs(safety.goal[1] - (2.0 + world.CUSHION_ONE)) < 1e-6
    for name, m in play.men.items():
        if not m.offense and name != "FS":
            m.y = -3.0  # the front seven are all behind him
    assert play._broke() and play._creep(safety) is None


def test_a_man_in_front_stops_the_back_where_he_is(monkeypatch):
    for seed in range(60):
        play, _ = run_play("zone", 8, draws(9, seed), "smart")
        if not play.end.startswith("tackle") or play.shoulder:
            continue
        back, man = play.men["RB"], play.men[play.end.split(":")[1]]
        assert play.yards >= back.y - 1e-9 and (man.y <= back.y or play.yards == back.y)


def test_a_free_man_sees_the_back_and_a_blocked_one_need_not(monkeypatch):
    play = Play("zone", 7, draws(9, 3))
    play.t = 2.0
    back, tackle = play.men["RB"], play.men["NT"]
    back.x, back.y, back.vx, back.vy = 6.0, 1.0, 4.0, 4.0
    monkeypatch.setattr(play, "_clear", lambda *a: False)
    play.lost["NT"] = (0.0, -7.0, 0.0, 0.0)
    tackle.on = []
    assert play._sees_back(tackle) == (6.0, 1.0, 4.0, 4.0)
    play.lost["NT"] = (0.0, -7.0, 0.0, 0.0)
    tackle.on = ["C"]
    assert play._sees_back(tackle) == (0.0, -7.0, 0.0, 0.0)


def test_a_swap_of_nothing_changes_nothing():
    import search
    import swap

    zero = {m: 0.0 for m in world.LINEMEN}
    for i in range(24):
        assert swap.replay(search.NOW, 5, i) == swap.replay(search.NOW, 5, i, add=zero)


def test_a_swap_moves_no_other_dice():
    import swap

    a, b = swap.dice_for(5, 3), swap.dice_for(5, 3, {"LG": 1.0})
    assert abs(b["strength"]["LG"] - a["strength"]["LG"] - 1.0) < 1e-12
    b["strength"]["LG"] = a["strength"]["LG"]
    assert a == b


def test_strength_for_a_man_off_the_field_changes_no_play():
    import search
    import swap

    for i in range(0, 24, 3):  # boxes of 6: there is no middle linebacker
        assert swap.replay(search.NOW, 5, i) == swap.replay(search.NOW, 5, i, add={"MLB": 3.0})


def test_six_width_moves_only_the_box_of_six_linebackers(monkeypatch):
    narrow = world.lineup(6)
    assert narrow["RLB"][0] == 1.8
    monkeypatch.setattr(world, "SIX_WIDTH", 0.5)
    half = world.lineup(6)
    assert half["RLB"] == (pytest.approx(2.6), 4.5, "lb") and half["LLB"][0] == pytest.approx(-2.4)
    assert {n for n in half if half[n] != narrow[n]} == {"LLB", "RLB"}
    monkeypatch.setattr(world, "SIX_WIDTH", 1.0)
    assert world.lineup(6)["RLB"] == world.lineup(7)["RLB"]


def test_a_man_who_misses_the_play_makes_no_free_tackle(monkeypatch):
    monkeypatch.setattr(world, "MISS_P", 1.0)
    for i in range(30):
        play, _ = run_play("zone", 7, world.draws(5, i))
        assert not play.lunges and all(held for _, _, held in play.broken)
