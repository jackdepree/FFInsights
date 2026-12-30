"""Linebacker fill, measured for version 2.1, no change. Run: python fill21.py  (gate seed; page play 2 of v2.0 too)."""

from __future__ import annotations

from math import hypot
from multiprocessing import Pool
from statistics import median

import gate
import world
from back import run_play
from world import draws


def one(job: tuple) -> dict:
    i, seed, none = job
    for name, value in {**gate.ON, **(gate.NONE if none else {})}.items():
        setattr(world, name, value)
    seen: dict = {"first": {}, "at_hand": {}, "line": {}}

    def watch(play, _):
        for n in ("LLB", "MLB", "RLB"):
            if n not in play.men:
                continue
            m = play.men[n]
            if n not in seen["first"] and m.vy < -0.5:
                seen["first"][n] = play.t
            if abs(play.t - world.T_HANDOFF) < 1e-6:
                seen["at_hand"][n] = m.y
            if play.line_time is not None and n not in seen["line"]:
                seen["line"][n] = (play.line_time, m.y, bool(m.on))

    run, box = gate.mix(i)
    play, _ = run_play(run, box, draws(seed, i), "smart", watch)
    return dict(run=run, box=box, **seen)


def show(label: str, rows: list) -> None:
    first = [t for p in rows for t in p["first"].values()]
    hand = [y for p in rows for y in p["at_hand"].values()]
    line = [v for p in rows for v in p["line"].values()]
    print(f"{label}: first step downhill {median(first):.2f} s; depth at the handoff {median(hand):.1f} yd (start 4.5); "
          f"when the back crosses the line: t {median(v[0] for v in line):.2f} s, depth {median(v[1] for v in line):.1f} yd, "
          f"blocked {sum(v[2] for v in line) / len(line):.0%}")


if __name__ == "__main__":
    with Pool(4) as pool:
        for none, label in ((False, "2.1"), (True, "2.0")):
            rows = pool.map(one, [(i, gate.GATE_SEED, none) for i in range(gate.N)], chunksize=20)
            show(f"{label}, all plays", rows)
            show(f"{label}, gap runs against 7", [p for p in rows if p["run"] == "gap" and p["box"] == 7])
    show("2.0, the play graded too slow (page seed 8311, play 2)", [one((1, 8311, True))])
