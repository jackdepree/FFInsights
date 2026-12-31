"""Round three's switches (RULES_V3.md), each alone on top of 2.1 and then together. ``python gate_v3.py``."""

from __future__ import annotations

import json

import numpy as np
import sim
from real import TUNED
from real_v2 import COLS, OUT

N, SEED = 20000, 77
BASE = ("attach", "wait", "hole", "sit", "stay", "face")
NEW = ("spot", "turn", "lane", "settle")
STEPS = {"2.1": BASE} | {f"2.1 + {k} alone": (*BASE, k) for k in NEW} | {"all four": (*BASE, *NEW)}
KEY = dict(complete="complete", pick="pick", pbu="broken_up")


def target() -> dict:
    return json.loads((OUT / "tune.json").read_text())


def counted(o: dict) -> np.ndarray:
    """Thrown plays, leaving out balls batted at the line (the real targets leave those out)."""
    return sim.thrown(o["gap_release"]) & ~o.get("batted", np.zeros(len(o["pick"]), bool))


def measure(sw: frozenset, knobs: dict, t: dict, n: int = N) -> dict:
    dr = sim.draws(n, SEED)
    out = {}
    for r in TUNED:
        o = sim.run(r, True, dr, t, t["cushion"], knobs, sw=sw)
        k = counted(o)
        m = {c: float(o[KEY[c]][k].mean()) for c in COLS}
        near = k & o["nearer"] & o["catchable"]
        m |= dict(
            gap=float(o["sep"][k].mean()),
            air=float(np.median(o["air"][k])),
            real_air=float(np.median(t["air"][r])),
            near_share=float(near.sum() / k.sum()),
            near_caught=float(o["complete"][near].mean()),
            lane=float(o["lane_hit"][k].mean()) if "lane_hit" in o else 0.0,
        )
        out[r] = m
    return out


def show(title: str, res: dict) -> None:
    print(title)
    print(
        "  route   caught picked broken  gap yd | depth yd lab/real | defender nearer the ball:"
        " share, caught | in the lane"
    )
    for r, m in res.items():
        print(
            f"  {r:6} {100 * m['complete']:6.1f} {100 * m['pick']:6.1f} {100 * m['pbu']:6.1f} {m['gap']:7.2f} |"
            f" {m['air']:5.1f} / {m['real_air']:.0f} | {100 * m['near_share']:5.1f} {100 * m['near_caught']:5.0f}"
            f" | {100 * m['lane']:5.1f}"
        )
    diff = 100 * (res["slant"]["pbu"] - res["out"]["pbu"])
    print(f"  slant minus quick out breakups {diff:+.1f} points (real +10.3)")


def main() -> None:
    t = target()
    print(
        "real:",
        "  ".join(
            f"{r} {100 * t['target'][r + '_complete']:.1f}/{100 * t['target'][r + '_pick']:.1f}/"
            f"{100 * t['target'][r + '_pbu']:.1f}"
            for r in TUNED
        ),
        "(caught/picked/broken up); thrown plays",
    )
    sets = dict(
        defaults=sim.KNOBS, closest_2_1=json.loads((OUT / "v21/thrown_closest.json").read_text())
    )
    for name, knobs in sets.items():
        for step, sw in STEPS.items():
            show(f"\n{name} knobs, {step}", measure(frozenset(sw), knobs, t), )


if __name__ == "__main__":
    main()
