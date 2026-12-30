"""Version 4.1: each switch alone, then all four, on the same luck (RULES_V41.md). ``python run_v41.py``."""

from __future__ import annotations

import json
from pathlib import Path

import full
import numpy as np
from real_v4 import FITTED

HERE = Path(__file__).parent
N, SEED, BLOCK = 10000, 77, 5000  # per coverage
KEYS = ("complete", "pick", "broken_up", "route", "air", "T", "catchable", "away")


def run(man: bool, data: dict, sw: frozenset, far: float | None) -> dict:
    parts = []
    for i in range(0, N, BLOCK):
        o = full.play(full.draws(BLOCK, SEED + i), man, data, sw=sw, far=far)
        parts.append({k: o[k] for k in KEYS})
    return {k: np.concatenate([p[k] for p in parts]) for k in KEYS}


def score(data: dict, sw: frozenset, far: float | None) -> dict:
    res = {"man": run(True, data, sw, far), "zone": run(False, data, sw, far)}
    w = {"man": data["man_share"], "zone": 1 - data["man_share"]}
    for o in res.values():  # a throwaway has no receiver, so it is in no route's rate
        keep = ~o["away"]
        o["thrown"] = {k: v[keep] for k, v in o.items() if k in KEYS}
    cells, rate = {}, {}
    for r in FITTED:
        for c, o in res.items():
            t = o["thrown"]
            k = t["route"] == full.NAMES.index(r)
            cells[f"{r}_{c}"] = 100 * float(t["complete"][k].mean()) if k.any() else np.nan
            rate[f"{r}_{c}"] = int(k.sum())
    pbu = {}
    for r in ("slant", "drag", "out"):
        parts = []
        for c, o in res.items():
            t = o["thrown"]
            k = t["route"] == full.NAMES.index(r)
            parts.append((w[c] * k.mean(), t["broken_up"][k].mean()))
        pbu[r] = 100 * float(sum(a * b for a, b in parts) / sum(a for a, _ in parts))

    def pooled(f):
        return 100 * float(sum(w[c] * f(o) for c, o in res.items()))

    off = {k: v - 100 * data["cell"][k]["complete"] for k, v in cells.items()}
    return dict(
        cells=cells,
        n=rate,
        off=off,
        within=int(sum(abs(v) <= 8 for v in off.values())),
        go=[off["go_man"], off["go_zone"]],
        pbu=pbu,
        catch=pooled(lambda o: o["thrown"]["complete"].mean()),
        pick=pooled(lambda o: o["thrown"]["pick"].mean()),
        deep=pooled(lambda o: (o["thrown"]["air"] > 45).mean()),
        away=pooled(lambda o: o["away"].mean()),
        lost=pooled(lambda o: (~o["thrown"]["catchable"]).mean()),
    )


def line(name: str, s: dict) -> str:
    return (
        f"{name:14} {s['within']:2}/16   go {s['go'][0]:+4.0f} {s['go'][1]:+4.0f}   "
        f"broken up slant/drag/out {s['pbu']['slant']:4.1f}/{s['pbu']['drag']:4.1f}/{s['pbu']['out']:4.1f}   "
        f"caught {s['catch']:4.1f}  picked {s['pick']:3.1f}  >45yd {s['deep']:4.1f}  away {s['away']:3.1f}  "
        f"out of reach {s['lost']:4.1f}"
    )


def main() -> None:
    data = full.inputs()
    real_n = sum(v["n"] for k, v in data["cell"].items() if k.split("_")[0] in FITTED)
    real = {
        k: sum(v[k] * v["n"] for c, v in data["cell"].items() if c.split("_")[0] in FITTED) / real_n
        for k in ("complete", "pick")
    }
    print(f"real: caught {100 * real['complete']:.1f}  picked {100 * real['pick']:.1f}")
    plan = {"version 4": frozenset()} | {k: frozenset({k}) for k in ("top", "end", "miss", "lean")}
    plan["all four"] = full.ALL
    out = {}
    for name, sw in plan.items():
        out[name] = score(data, sw, None)
        print(line(name, out[name]), flush=True)
    three = score(data, frozenset({"top", "end", "miss"}), np.inf)
    drop = three["deep"] < 1
    print(f"40-yard rule: top+end+miss without it throw {three['deep']:.2f}% past 45 yd -> {'removed' if drop else 'kept'}")
    out["final"] = score(data, full.ALL, np.inf) if drop else out["all four"]
    print(line("final", out["final"]))
    f = out["final"]
    print("\nfinal, by route: lab caught % (lab minus real)")
    for r in FITTED:
        print(f"  {r:8}" + "".join(f" | {c:4} {f['cells'][f'{r}_{c}']:5.1f} ({f['off'][f'{r}_{c}']:+4.0f}) n {f['n'][f'{r}_{c}']}" for c in ("man", "zone")))
    bars = dict(
        cells=f["within"] >= 12,
        go=max(abs(v) for v in f["go"]) <= 15,
        slant=f["pbu"]["slant"] > max(f["pbu"]["drag"], f["pbu"]["out"]),
    )
    print("\nbars:", "  ".join(f"{k} {'MET' if v else 'MISSED'}" for k, v in bars.items()))
    out["bars"] = bars
    out["rule_removed"] = bool(drop)
    (HERE / "lab_v41.json").write_text(json.dumps(out, indent=1), newline="\n")


if __name__ == "__main__":
    main()
