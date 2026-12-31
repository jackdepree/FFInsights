"""What each version 2 switch does to the plays (RULES_V2.md): off against on, same dice. ``python gate_v2.py STEP``."""

from __future__ import annotations

import json
import sys

import numpy as np
import sim
from real import TUNED
from real_v2 import COLS, OUT

N, SEED = 20000, 77
# version 1's closest setting and its defaults
CLOSEST = OUT.parent / "keep_sets.npy"
STEPS = {
    "0": (),
    "1": ("attach",),
    "2": ("attach", "wait"),
    "3": ("attach", "wait", "hole"),
}
KEY = dict(complete="complete", pick="pick", pbu="broken_up")


def target() -> dict:
    return json.loads((OUT / "tune.json").read_text())


def settings() -> dict:
    from search import misses

    rows = np.load(OUT.parent / "keep_rows.npy")
    closest = np.load(CLOSEST)[misses(rows).max(1).argmin()]
    return dict(defaults=sim.KNOBS, closest=dict(zip(sim.RANGES, closest.tolist(), strict=True)))


def measure(sw: frozenset, knobs: dict, t: dict, n: int = N) -> dict:
    dr = sim.draws(n, SEED)
    out = {}
    for r in TUNED:
        o = sim.run(r, True, dr, t, t["cushion"], knobs, sw=sw)
        m = {c: float(o[KEY[c]].mean()) for c in COLS}
        m |= dict(
            gap=float(o["sep"].mean()),
            near=float((o["sep"] < 1.5).mean()),
            miss=float((~o["catchable"]).mean()),
            air=float(np.median(o["air"])),
            throw=float(np.median(o["T"])),
        )
        for extra in ("hip", "press"):
            if extra in o:
                m[extra] = float(o[extra].mean())
        out[r] = m
    return out


def show(title: str, res: dict, t: dict) -> None:
    print(title)
    print(
        "  route   caught  picked  broken  | gap yd  under1.5  out of reach | throw s  air yd  hip  press"
    )
    for r, m in res.items():
        print(
            f"  {r:6} {100 * m['complete']:6.1f} {100 * m['pick']:7.1f} {100 * m['pbu']:7.1f}  |"
            f" {m['gap']:6.2f} {100 * m['near']:8.1f} {100 * m['miss']:12.1f} | {m['throw']:6.2f} {m['air']:7.1f}"
            f" {100 * m.get('hip', float('nan')):4.0f} {100 * m.get('press', float('nan')):5.0f}"
        )
    mean = {k: np.mean([m[k] for m in res.values()]) for k in ("gap", "near", "pbu")}
    print(
        f"  average: gap {mean['gap']:.2f} yd, within 1.5 yd {100 * mean['near']:.1f}%, broken up {100 * mean['pbu']:.1f}%"
    )


def main() -> None:
    step = sys.argv[1]
    t = target()
    print(
        "real:",
        "  ".join(
            f"{r} {100 * t['target'][r + '_complete']:.1f}/{100 * t['target'][r + '_pick']:.1f}/"
            f"{100 * t['target'][r + '_pbu']:.1f}"
            for r in TUNED
        ),
        "(caught/picked/broken up)",
    )
    prev = str(int(step) - 1)
    for name, k in settings().items():
        for s in (prev, step):
            show(
                f"\n{name} knobs, switches {STEPS[s] or 'none'}",
                measure(frozenset(STEPS[s]), k, t),
                t,
            )


if __name__ == "__main__":
    main()
