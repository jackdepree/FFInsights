"""Free defenders ahead of the back at 5, 10 and 20 yards (version 1.9). Run: python count19.py"""

from __future__ import annotations

from collections import Counter
from multiprocessing import Pool

import gate
import world
from back import run_play
from world import draws

SEED, N, DEPTHS = 31338, 1500, (5, 10, 20)


def one(job: tuple) -> tuple:
    i, off = job
    for name, value in {**gate.ON, **gate.OFF.get(off, {})}.items():
        setattr(world, name, value)
    seen: dict = {}

    def watch(play, _):
        back = play.men["RB"]
        for d in DEPTHS:
            if back.y >= d and d not in seen:
                seen[d] = sum(not m.offense and not m.on and m.y > back.y for m in play.men.values())

    run, box = gate.mix(i)
    play, _ = run_play(run, box, draws(SEED, i), "smart", watch)
    return seen, play.yards >= 30


if __name__ == "__main__":
    with Pool(4) as pool:
        for label, off in (("1.9", ""), ("1.8", "v18")):
            got = pool.map(one, [(i, off) for i in range(N)], chunksize=20)
            print(f"{label}: {sum(g for _, g in got)} of {N} plays went 30+ (all boxes equal)")
            for d in DEPTHS:
                c = Counter(min(s[d], 2) for s, _ in got if d in s)
                n = sum(c.values())
                print(f"  at {d:2} yd: {n:4} plays; free men ahead: none {c[0] / n:.0%}, one {c[1] / n:.0%}, two or more {c[2] / n:.0%}")
