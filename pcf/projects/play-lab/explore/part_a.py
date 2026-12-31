"""Part A on the settings closest to fitting (none fits): the four fixes, and where early pressure goes."""

from __future__ import annotations

import json
from multiprocessing import Pool

import numpy as np
import sim2
from check2 import motion, step_shift
from real import OUT
from search2 import RANGES, misses, target


def closest() -> list[dict]:
    """The re-run settings, nearest first."""
    rows, sets = np.load(OUT / "keep2_rows.npy"), np.load(OUT / "keep2_sets.npy")
    order = misses(rows).max(1).argsort()
    return [dict(zip(RANGES, sets[i].tolist(), strict=True)) for i in order]


def one(knobs):
    q = np.array(target()["throw_q"], np.float32)
    res = []
    for n in (3, 4, 5, 6):
        m = motion(n, knobs, q, 1500)
        res.append([*step_shift(n, knobs, q), m["over_speed"], m["jolt"], 100 * m["cross"],
                    m["closest"]])
    return res


def main() -> None:
    sets = closest()
    with Pool(4) as pool:
        res = np.array(pool.map(one, sets))  # setting, size, measure
    np.save(OUT / "part_a.npy", res)
    for i, n in enumerate((3, 4, 5, 6)):
        r = res[:, i]
        print(
            f"{n} rushers: step halved, worst pressure shift {np.abs(r[:, 0]).max():.2f}, sack "
            f"{np.abs(r[:, 1]).max():.2f}; over top speed {r[:, 2].max():.4f} yd/s; worst speed "
            f"change {r[:, 3].max():.1f} yd/s2; plays crossing {r[:, 4].max():.3f}%; closest "
            f"{r[:, 5].min():.2f} yd"
        )
    q = np.array(target()["throw_q"], np.float32)
    best, dr = sets[0], sim2.draws(10000, 21)
    print("closest setting", {k: round(v, 3) for k, v in best.items()})
    before = dict(sim2.FIX2)
    for n in (4, 5):
        o = sim2.run(n, dr, q, best)
        won = o["t_win"][:, :n]
        print(
            f"{n} rushers: share of plays pressured before 1.5 s {100 * (o['t_press'] < 1.5).mean():.2f}%, "
            f"before 2.0 s {100 * (o['t_press'] < 2).mean():.2f}%, before 2.5 s "
            f"{100 * (o['t_press'] < 2.5).mean():.2f}%; a rusher won before 1 s in "
            f"{100 * (won < 1).any(1).mean():.1f}%"
        )
        sim2.FIX2.update(react=0.0, hide=0.0, field=-1.01)
        blind = sim2.run(n, dr, q, best)
        sim2.FIX2.update(before)
        print(
            f"  sight rule changes pressure by "
            f"{100 * (o['pressure'].mean() - blind['pressure'].mean()):+.2f} points"
        )
    rows = np.load(OUT / "keep2_rows.npy")
    w = misses(rows).max(1)
    print(json.dumps(dict(closest_rows=rows[w.argmin()].round(4).tolist(), miss=float(w.min()))))


if __name__ == "__main__":
    main()
