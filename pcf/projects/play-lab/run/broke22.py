"""How often "breaks free" is true with a box defender within 2 yd of the back (counted only). Run: python broke22.py"""

from __future__ import annotations

from math import hypot
from multiprocessing import Pool

import gate
import world
from back import run_play
from world import FRONT, draws


def one(i: int) -> tuple | None:
    for name, value in gate.ON.items():
        setattr(world, name, value)
    seen: list = []

    def watch(play, _):
        if play.broke_free and not play.end:
            back = play.men["RB"]
            near = [m for n, m in play.men.items()
                    if (n in FRONT or n in play.backers) and hypot(back.x - m.x, back.y - m.y) <= 2.0]
            seen.append((bool(near), any(not m.on for m in near), back.y))

    run, box = gate.mix(i)
    run_play(run, box, draws(gate.GATE_SEED, i), "smart", watch)
    if not seen:
        return None
    return box, seen[0][0], seen[0][1], any(s[0] for s in seen), any(s[1] for s in seen), seen[0][2]


if __name__ == "__main__":
    with Pool(4) as pool:
        got = [r for r in pool.map(one, range(gate.N), chunksize=20) if r]
    print(f"{gate.N} plays, seed {gate.GATE_SEED}; 'breaks free' turns true on {len(got)} ({len(got) / gate.N:.0%}); "
          f"back's depth then, median {sorted(r[5] for r in got)[len(got) // 2]:.1f} yd")
    for label, k in (("when it turns true, box defender within 2 yd", 1), ("... of them unblocked", 2),
                     ("at any time while true, within 2 yd", 3), ("... unblocked", 4)):
        print(f"  {label:48} {sum(r[k] for r in got) / len(got):5.0%} of those  "
              + "  ".join(f"box {b} {sum(r[k] for r in got if r[0] == b) / sum(r[0] == b for r in got):.0%}" for b in (6, 7, 8)))
