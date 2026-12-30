"""Run version 4 and set it beside the fitted and compared real numbers. ``python run_v4.py``."""

from __future__ import annotations

import json
import time
from pathlib import Path

import full
import numpy as np
from real_v4 import FITTED, LABELS

HERE = Path(__file__).parent
N, SEED, BLOCK = 20000, 77, 5000
KEYS = ("complete", "pick", "broken_up", "route", "air", "T", "by", "catchable", "room", "concept")


def run(man: bool, data: dict, n: int = N, seed: int = SEED, knobs: dict | None = None) -> dict:
    parts = []
    for i in range(0, n, BLOCK):
        o = full.play(full.draws(BLOCK, seed + i), man, data, knobs)
        parts.append({k: o[k] for k in KEYS})
    return {k: np.concatenate([p[k] for p in parts]) for k in KEYS}


def main() -> None:
    data = full.inputs()
    print("combinations called:", "  ".join(f"{c} {100 * w:.0f}%" for c, w in zip(full.CONCEPTS, data["weights"], strict=True)))
    t0 = time.time()
    full.play(full.draws(5000, 1), True, data)
    print(f"5,000 plays of Cover 1: {time.time() - t0:.1f} s on one process")
    res = {"man": run(True, data), "zone": run(False, data)}
    share_man = data["man_share"]
    misses, cells = [], {}
    print("\ncaught / picked / broken up, lab then real; * = catch rate off by more than 8 points")
    for r in FITTED + ("angle", "post", "corner"):
        line = f"{r:8}"
        for cov, o in res.items():
            k = o["route"] == full.NAMES.index(r)
            lab = {c: float(o[c][k].mean()) for c in ("complete", "pick", "broken_up")}
            cells[f"{r}_{cov}"] = dict(n=int(k.sum()), **lab)
            line += f" | {cov:4} {100 * lab['complete']:4.1f}/{100 * lab['pick']:3.1f}/{100 * lab['broken_up']:4.1f}"
            real = data["cell"].get(f"{r}_{cov}")
            if r in FITTED:
                off = 100 * (lab["complete"] - real["complete"])
                mark = "*" if abs(off) > 8 else " "
                line += f" vs {100 * real['complete']:4.1f}/{100 * real['pick']:3.1f}/{100 * real['pbu']:4.1f}{mark}"
                if abs(off) > 8:
                    misses.append(f"{r} {cov} caught {off:+.0f}")
        print(line + ("" if r in FITTED else "   (lab only, or not judged)"))
    print(f"\ncatch rate misses over 8 points: {len(misses)} of {2 * len(FITTED)}: " + "; ".join(misses))

    weight = {"man": share_man, "zone": 1 - share_man}

    def pooled(r, key):
        parts = [(weight[c] * (o["route"] == full.NAMES.index(r)).mean(), o[key][o["route"] == full.NAMES.index(r)].mean()) for c, o in res.items()]
        return sum(w * v for w, v in parts) / sum(w for w, _ in parts)

    pbu = {r: 100 * pooled(r, "broken_up") for r in ("slant", "drag", "out")}
    print("broken up, coverages pooled at the real share: " + "  ".join(f"{r} {v:.1f}" for r, v in pbu.items()))
    overall = sum(weight[c] * o["complete"].mean() for c, o in res.items())
    real_n = {k: v["n"] for k, v in data["cell"].items()}
    real_all = sum(data["cell"][k]["complete"] * n for k, n in real_n.items()) / sum(real_n.values())
    print(f"catch rate over all throws: lab {100 * overall:.1f}, real (these routes, post and corner out) {100 * real_all:.1f}")
    print("zone minus man, all throws:", f"{100 * (res['zone']['complete'].mean() - res['man']['complete'].mean()):+.1f} points")

    print("\nshare of targets, median depth (yd), median time to throw (s): lab / real")
    good = dict(share=0, air=0, time=0)
    for r in LABELS:
        share = sum(weight[c] * (o["route"] == full.NAMES.index(r)).mean() for c, o in res.items())
        ks = {c: o["route"] == full.NAMES.index(r) for c, o in res.items()}
        air = float(np.median(np.concatenate([res[c]["air"][ks[c]] for c in res])))
        tt = float(np.median(np.concatenate([res[c]["T"][ks[c]] for c in res])))
        print(f"{r:8} {100 * share:5.1f} / {100 * data['mix'][r]:4.1f}   {air:5.1f} / {data['air'][r]:3.0f}   {tt:4.2f} / {data['time'][r]:.2f}")
        if r in FITTED:
            good["share"] += abs(100 * (share - data["mix"][r])) <= 5
            good["air"] += abs(air - data["air"][r]) <= 2
            good["time"] += abs(tt - data["time"][r]) <= 0.4
    print(f"of the 8 fitted routes: share within 5 points {good['share']}, depth within 2 yd {good['air']}, time within 0.4 s {good['time']}")
    print("\nwho gets a hand on it (share of broken up and picked):")
    for cov, o in res.items():
        by = o["by"][o["broken_up"] | o["pick"]]
        print(f"  {cov:4} " + "  ".join(f"{d} {100 * (by == i).mean():.0f}" for i, d in enumerate(full.DEF)))
    for cov, o in res.items():
        print(f"  {cov}: uncatchable {100 * (~o['catchable']).mean():.1f}%, median room at the throw {np.median(o['room']):.1f} yd")
    # not a search: one other setting, the placement error round three's kept settings chose
    err = float(np.median([k["err"] for k in json.loads((HERE / "kept_v3.json").read_text())]))
    alt = {c: run(c == "man", data, knobs=dict(err=err)) for c in ("man", "zone")}
    off = []
    for r in FITTED:
        for c, o in alt.items():
            v = 100 * (o["complete"][o["route"] == full.NAMES.index(r)].mean() - data["cell"][f"{r}_{c}"]["complete"])
            if abs(v) > 8:
                off.append(f"{r} {c} {v:+.0f}")
    total = sum(weight[c] * o["complete"].mean() for c, o in alt.items())
    print(f"\nplacement error at {err:.2f} (default 0.60): catch rate {100 * total:.1f}; over 8 points: {len(off)} of 16: " + "; ".join(off))

    (HERE / "lab_v4.json").write_text(json.dumps(dict(cells=cells, pbu=pbu, misses=misses), indent=1), newline="\n")


if __name__ == "__main__":
    main()
