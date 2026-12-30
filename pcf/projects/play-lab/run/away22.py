"""Free box defenders running away from the back (version 2.2 trace). Read-only on the play.
Run: python away22.py [seed]. A spell: not locked with a blocker, after the handoff, over 1 yd/s, heading more
than 90 degrees off the back, for more than 0.5 s without a break."""

from __future__ import annotations

import sys
from collections import Counter
from math import hypot
from multiprocessing import Pool

import gate
import world
from back import run_play
from world import DT, FRONT, T_HANDOFF, draws

N = 2000
POS = dict(NT="nose/def tackle", DT="nose/def tackle", LE="end", RE="end", LLB="linebacker", MLB="linebacker",
           RLB="linebacker", SS="box safety")


def one(job: tuple) -> dict:
    i, seed, switches = job
    for name, value in {**gate.ON, **switches}.items():
        setattr(world, name, value)
    spell: Counter = Counter()
    found: dict = {}
    freed: set = set()

    def watch(play, _):
        if play.t < T_HANDOFF or play.end:
            return
        back = play.men["RB"]
        for n, m in play.men.items():
            if n not in POS or m.on:
                spell[n] = 0
                continue
            freed.add(n)
            away = m.speed > 1.0 and m.vx * (back.x - m.x) + m.vy * (back.y - m.y) < 0 and play.t >= m.cool
            spell[n] = spell[n] + 1 if away else 0
            if spell[n] * DT > 0.5 and n not in found:
                seen = play.lost.get(n)
                stale = n in play.blind and (seen is None or hypot(seen[0] - back.x, seen[1] - back.y) > 3.0)
                found[n] = "old sight of the back" if stale else "kicked end stays home" if (
                    n in play.unblocked_snap and back.y < 0 and hypot(back.x - m.x, back.y - m.y) > 4.0) else "other"

    run, box = gate.mix(i)
    run_play(run, box, draws(seed, i), "smart", watch)
    return dict(box=box, freed=list(freed), found=found)


def table(label: str, rows: list) -> None:
    print(f"\n{label}: {len(rows)} plays. Share of plays with such a man, by box:  " + "  ".join(
        f"{b}: {sum(bool(p['found']) for p in rows if p['box'] == b) / sum(p['box'] == b for p in rows):.1%}" for b in (6, 7, 8)))
    print(f"  {'position':16} {'box 6':>7} {'box 7':>7} {'box 8':>7}   (share of free men at that position)")
    for pos in dict.fromkeys(POS.values()):
        out = []
        for b in (6, 7, 8):
            free = [(p, n) for p in rows if p["box"] == b for n in p["freed"] if POS[n] == pos]
            out.append(f"{sum(n in p['found'] for p, n in free) / len(free):7.1%}" if free else f"{'-':>7}")
        print(f"  {pos:16} " + " ".join(out))
    why = Counter(v for p in rows for v in p["found"].values())
    print("  why: " + ", ".join(f"{k} {v / sum(why.values()):.0%}" for k, v in why.most_common()) if why else "  none")


if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 8420
    with Pool(4) as pool:
        for label, switches in (("2.2", {}), ("2.1", {"SEES_FREE": False}), ("2.0", gate.NONE)):
            table(label, pool.map(one, [(i, seed, switches) for i in range(N)], chunksize=20))
