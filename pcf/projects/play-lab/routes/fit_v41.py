"""Fit the pass's spread to real incompletions nobody touched, by depth (RULES_V41.md, switch `miss`).

``python fit_v41.py``: writes miss_v41.json. It prints only the untouched share, never a catch rate."""

from __future__ import annotations

import json
from pathlib import Path

import full
import numpy as np

HERE = Path(__file__).parent
N = 10000


def lab(data: dict, a: float, b: float, dr: dict, sw: frozenset = full.ALL) -> list[tuple[float, int]]:
    """The lab's share nobody touched, by depth band, at the real man share."""
    d = dict(data, miss=dict(a=a, b=b))
    air, free, w = [], [], []
    for man, weight in ((True, data["man_share"]), (False, 1 - data["man_share"])):
        o = full.play(dr, man, d, sw=sw, far=np.inf if sw != full.ALL else None)
        k = ~o["away"]
        air.append(o["air"][k])
        free.append((~o["complete"] & ~o["broken_up"] & ~o["pick"])[k])
        w.append(np.full(k.sum(), weight))
    air, free, w = (np.concatenate(x) for x in (air, free, w))
    out = []
    for band in json.loads((HERE / "real_v41.json").read_text())["bands"]:
        m = (air >= band["lo"]) & (air < band["hi"])
        out.append((float(np.average(free[m], weights=w[m])) if m.any() else np.nan, int(m.sum())))
    return out


def main() -> None:
    bands = json.loads((HERE / "real_v41.json").read_text())["bands"]
    real = np.array([b["untouched"] for b in bands])
    weight = np.array([b["n"] for b in bands], float)
    data = full.inputs()
    data.setdefault("miss", dict(a=0.6, b=0.02))
    dr = full.draws(N, 401)

    def cost(a, b):
        got = np.array([v for v, _ in lab(data, a, b, dr)])
        ok = np.isfinite(got)
        return float(np.average((got[ok] - real[ok]) ** 2, weights=weight[ok]))

    seen: dict = {}

    def at(a, b):
        key = (round(a, 3), round(b, 4))
        if key not in seen:
            seen[key] = cost(*key)
        return seen[key], *key

    best = min(at(a, b) for a in (0.4, 0.7, 1.0) for b in (0.05, 0.085, 0.12, 0.16))
    for step_a, step_b in ((0.15, 0.015), (0.07, 0.007)):
        while True:  # walk until no neighbour is better
            _, a0, b0 = best
            new = min(at(a0 + i * step_a, max(b0 + j * step_b, 0)) for i in (-1, 0, 1) for j in (-1, 0, 1))
            if new[0] >= best[0]:
                break
            best = new
    print(f"{len(seen)} settings tried")
    _, a, b = best
    (HERE / "miss_v41.json").write_text(json.dumps(dict(a=round(a, 3), b=round(b, 4))), newline="\n")
    print(f"spread = {a:.2f} + {b:.4f} x depth (yd, each direction)")
    print("depth band      real  lab (all four switches)   lab throws")
    for band, (got, n) in zip(bands, lab(data, a, b, dr), strict=True):
        print(f"  {band['lo']:4} to {band['hi']:3}   {100 * band['untouched']:5.1f}  {100 * got:5.1f}   {n}")


if __name__ == "__main__":
    main()
