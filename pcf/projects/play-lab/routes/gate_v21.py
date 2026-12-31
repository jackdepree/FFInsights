"""Version 2.1's switches (RULES_V2.md), one at a time on top of version 2, same dice. ``python gate_v21.py``."""

from __future__ import annotations

import json

import numpy as np
import sim
from real import TUNED
from real_v2 import COLS, OUT

N, SEED = 20000, 77
BASE = ("attach", "wait", "hole")
STEPS = {
    "version 2": BASE,
    "+ sit": (*BASE, "sit"),
    "+ stay": (*BASE, "sit", "stay"),
    "+ face": (*BASE, "sit", "stay", "face"),
}
KEY = dict(complete="complete", pick="pick", pbu="broken_up")


def target() -> dict:
    return json.loads((OUT / "tune.json").read_text())


def faults(sw: frozenset, knobs: dict, t: dict, n: int = 4000) -> dict:
    """Off corners' depth over the receiver at arrival; how far a press corner gets past a hitch."""
    dr = sim.draws(n, SEED)
    out = {}
    for r in ("hitch", "out", "slant"):
        o = sim.run(r, True, dr, t, t["cushion"], knobs, sw=sw, record=True)
        off = ~o["press"]
        out[r] = float(np.median((o["end_d"] - o["end_r"])[off, 1]))
        if r == "hitch":
            deep_r = np.max([x["r"][:, 1] for x in o["frames"]], 0)
            deep_d = np.max([x["d"][:, 1] for x in o["frames"]], 0)
            out["press_past"] = float(np.median((deep_d - deep_r)[o["press"]]))
    return out


def measure(sw: frozenset, knobs: dict, t: dict, n: int = N) -> dict:
    dr = sim.draws(n, SEED)
    out = {}
    for r in TUNED:
        o = sim.run(r, True, dr, t, t["cushion"], knobs, sw=sw)
        picked = sim.thrown(o["gap_release"])
        m = {}
        for tag, mask in (("all", np.ones(n, bool)), ("thr", picked)):
            m |= {f"{tag}_{c}": float(o[KEY[c]][mask].mean()) for c in COLS}
            m[f"{tag}_gap"] = float(o["sep"][mask].mean())
        m["look"] = float(o["hip"].mean())
        out[r] = m
    return out


def show(title: str, res: dict) -> None:
    print(title)
    print(
        "  route  | every play: caught picked broken  gap | thrown: caught picked broken  gap | looks"
    )
    for r, m in res.items():
        cells = " | ".join(
            f"{100 * m[t + '_complete']:13.1f} {100 * m[t + '_pick']:6.1f} {100 * m[t + '_pbu']:6.1f}"
            f" {m[t + '_gap']:4.2f}"
            for t in ("all", "thr")
        )
        print(f"  {r:6} | {cells} | {100 * m['look']:5.0f}")
    for t, name in (("all", "every play"), ("thr", "thrown")):
        mean = {
            k: np.mean([m[f"{t}_{k}"] for m in res.values()]) for k in ("gap", "complete", "pbu")
        }
        diff = 100 * (res["slant"][f"{t}_pbu"] - res["out"][f"{t}_pbu"])
        print(
            f"  {name}: gap {mean['gap']:.2f} yd, caught {100 * mean['complete']:.1f}%, broken up"
            f" {100 * mean['pbu']:.1f}%, slant minus quick out breakups {diff:+.1f}"
        )


def main() -> None:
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
    sets = dict(defaults=sim.KNOBS, closest=json.loads((OUT / "closest.json").read_text()))
    for name, knobs in sets.items():
        for step, sw in STEPS.items():
            sw = frozenset(sw)
            show(f"\n{name} knobs, {step}", measure(sw, knobs, t))
            f = faults(sw, knobs, t)
            print(
                f"  off corner over receiver at arrival, yd: hitch {f['hitch']:.1f}, out {f['out']:.1f},"
                f" slant {f['slant']:.1f} | press past hitch {f['press_past']:.1f}"
            )


if __name__ == "__main__":
    main()
