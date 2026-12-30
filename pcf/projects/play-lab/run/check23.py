"""Version 2.3 on the lab now and the four kept settings, with the switch off and on (RULES_V2_3.md).
Run: python check23.py"""

from __future__ import annotations

import json
from math import floor
from multiprocessing import Pool
from pathlib import Path
from statistics import mean, median

import gate
import search
import world
from back import run_play
from world import draws

N, SEED = 1000, 8503


def one(job: tuple) -> dict:
    setting, wide = job
    search.apply(setting)
    world.SIX_WIDTH = float(wide)
    rows: dict = {6: [], 7: [], 8: []}
    short: list = []
    for i in range(3 * N):
        run, box = gate.mix(i)
        play, _ = run_play(run, box, draws(SEED, i), "smart")
        y = floor(play.yards + 0.5)
        rows[box].append(y)
        if y <= 4 and play.end.startswith("tackle"):
            short.append(gate.GROUP[play.end.split(":")[1]])
    return dict(
        mean={b: mean(r) for b, r in rows.items()}, med={b: median(r) for b, r in rows.items()},
        stuffed={b: 100 * mean(y <= 0 for y in r) for b, r in rows.items()},
        five={b: 100 * mean(y >= 5 for y in r) for b, r in rows.items()},
        short={g: 100 * short.count(g) / len(short) for g in gate.SHORT},
    )


if __name__ == "__main__":
    kept = json.loads(Path(__file__).with_name("search_kept.json").read_text())
    sets = {"lab now": search.NOW} | {f"set {k}": kept["settings"][str(k)] for k in kept["kept"]}
    with Pool(4) as pool:
        got = pool.map(one, [(s, w) for s in sets.values() for w in (False, True)], chunksize=1)
    print(f"seed {SEED}, {N} plays a box. Real: mean 4.86 / 4.61 / 4.26, stuffed 14.5 / 16.7 / 20.0, 5+ 40 / 36 / 31, box cost 0.26")
    print(f"{'':16}{'mean yards 6/7/8':>20}{'cost 6-7':>9}{'7-8':>6}{'a man':>7}{'bar':>6}{'stuffed 6/7/8':>18}{'bar':>6}{'5+ 6/7/8':>14}{'5+':>6}"
          f"{'med':>8}{'short tackles line/LB/CB/S':>28}")
    for i, name in enumerate(sets):
        off, on = got[2 * i], got[2 * i + 1]
        for label, r in (("2.2", off), ("2.3", on)):
            d1, d2 = r["mean"][6] - r["mean"][7], r["mean"][7] - r["mean"][8]
            cost = (45 * d1 + 40 * d2) / 85
            broke = [b for b in (6, 7, 8) if abs(off["stuffed"][b] - search.REAL[f"stuffed{b}"]) <= 5
                     and abs(on["stuffed"][b] - search.REAL[f"stuffed{b}"]) > 5]
            five = sum(search.WEIGHT[b] * r["five"][b] for b in (6, 7, 8))
            print(f"{name + ' ' + label:16}" + f"{r['mean'][6]:8.2f}{r['mean'][7]:6.2f}{r['mean'][8]:6.2f}{d1:9.2f}{d2:6.2f}{cost:7.2f}"
                  f"{('met' if cost <= 0.8 else 'miss') if label == '2.3' else '':>6}"
                  + f"{r['stuffed'][6]:7.1f}{r['stuffed'][7]:6.1f}{r['stuffed'][8]:6.1f}"
                  + f"{(('holds' if not broke else 'breaks ' + str(broke)) if label == '2.3' else ''):>6}"
                  + f"{r['five'][6]:6.0f}{r['five'][7]:4.0f}{r['five'][8]:4.0f}{five:6.1f}"
                  + f"  {r['med'][6]:.0f}/{r['med'][7]:.0f}/{r['med'][8]:.0f}"
                  + "".join(f"{r['short'][g]:7.1f}" for g in gate.SHORT))
