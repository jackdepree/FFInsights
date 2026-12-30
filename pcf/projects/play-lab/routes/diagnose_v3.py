"""Which of the twelve numbers hold round three back, read off the saved search. ``python diagnose_v3.py``."""

from __future__ import annotations

import itertools
import json

import numpy as np
import sim
from real_v2 import OUT
from search_v2 import NAMES
from search_v3 import DIR, RANGES, SW, misses


def main() -> None:
    t = json.loads((OUT / "tune.json").read_text())
    goal = np.array([t["target"][k] for k in NAMES])
    rows = np.concatenate([np.load(DIR / f"{f}.npy") for f in ("all_screen", "real_refine")])
    m = misses(rows, goal)
    print(f"{len(rows)} settings (screen and refine; 600 and 1,500 plays, so noisier than the re-run)")
    print("closest any setting gets, worst miss in bars, on only some of the numbers:")
    groups = {
        "all twelve": NAMES,
        "catches only": [n for n in NAMES if n.endswith("complete")],
        "breakups only": [n for n in NAMES if n.endswith("pbu")],
        "picks only": [n for n in NAMES if n.endswith("pick")],
    }
    groups |= {f"without {r}": [n for n in NAMES if not n.startswith(r)] for r in ("hitch", "out", "slant", "drag")}
    groups |= {f"{r} alone": [n for n in NAMES if n.startswith(r)] for r in ("hitch", "out", "slant", "drag")}
    groups |= {
        f"{a} + {b}": [n for n in NAMES if n.startswith((a, b))]
        for a, b in itertools.combinations(("hitch", "out", "slant", "drag"), 2)
    }
    for name, keys in groups.items():
        worst = m[:, [NAMES.index(k) for k in keys]].max(1)
        print(f"  {name:14} {worst.min():5.2f}   settings within 2 bars: {int((worst <= 2).sum())}")
    diff = 100 * (rows[:, NAMES.index("slant_pbu")] - rows[:, NAMES.index("out_pbu")])
    broad = rows[:, NAMES.index("slant_pbu")] > 0.08
    print(f"largest slant minus quick out breakups in any setting: {diff.max():+.1f} points (real +10.3)")
    print(f"settings where it is +5 or more: {int((diff >= 5).sum())}, of which slant breakups over 8%: {int((diff[broad] >= 5).sum())}")
    best = json.loads((DIR / "best.json").read_text())
    for k, (lo, hi) in RANGES.items():
        if min(best[k] - lo, hi - best[k]) < 0.02 * (hi - lo):
            print(f"best setting is at the end of the range for {k}: {best[k]}")


if __name__ == "__main__":
    main()


def who() -> None:
    """Who breaks up the lab's slants at the best setting (for the CEO to compare: no real shares here)."""
    t = json.loads((OUT / "tune.json").read_text())
    best = json.loads((DIR / "best.json").read_text())
    o = sim.run("slant", True, sim.draws(20000, 77), t, t["cushion"], best, sw=SW)
    k = sim.thrown(o["gap_release"]) & ~o["batted"] & o["broken_up"]
    lane, corner = o["lane_hit"][k], o["lane_by_corner"][k]
    lb = o["hole_play"][k] & ~lane
    print(f"slant breakups at the best setting, thrown plays (n {int(k.sum())}):")
    for name, mask in (
        ("corner at the catch", ~lane & ~lb),
        ("corner in the lane", corner),
        ("underneath man at the catch", lb),
        ("underneath man in the lane", lane & ~corner),
    ):
        print(f"  {name:28} {100 * mask.mean():5.1f}%")
    every = sim.thrown(o["gap_release"])
    print(f"lab slant throws batted at the line: {100 * o['batted'][every].mean():.1f}%")


if __name__ == "__main__":
    who()
