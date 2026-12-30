"""Version 4.2: each new switch on top of 4.1, then all, on the same luck; then a fresh seed
(RULES_V42.md). ``python run_v42.py``."""

from __future__ import annotations

import json
from pathlib import Path

import full
import numpy as np
import run_v41
from real_v4 import FITTED

HERE = Path(__file__).parent
SAME, FRESH = 77, 90077
BASE = full.ALL  # 4.1
PLAN = {
    "4.1": BASE,
    "sit for end": (BASE - {"end"}) | {"sit"},
    "read": BASE | {"read"},
    "check": BASE | {"check"},
    "turn": BASE | {"turn"},
    "4.2": full.V42,
}


def score(data: dict, sw: frozenset, seed: int) -> dict:
    run_v41.SEED = seed
    out = run_v41.score(data, sw, np.inf)
    w = {True: data["man_share"], False: 1 - data["man_share"]}
    deep, time, short = 0.0, [], {}
    for man, weight in w.items():
        o = run_v41.run(man, data, sw, np.inf)
        keep = ~o["away"]
        deep += weight * float((o["air"][keep] >= 20).mean())
        time.append(o["T"])
        for r in full.NAMES:
            short[r] = short.get(r, 0) + weight * float((o["route"][keep] == full.NAMES.index(r)).mean())
    out.update(deep20=100 * deep, time=float(np.median(np.concatenate(time))), share={r: 100 * v for r, v in short.items()})
    return out


def loops(data: dict, sw: frozenset, seed: int, n: int = 2000) -> dict:
    """Share of defender paths that turn more than 270 degrees one way while moving."""
    out = {}
    for man in (True, False):
        o = full.play(full.draws(n, seed), man, data, sw=sw, far=np.inf, record=True)
        pos = np.stack([f["d"] for f in o["frames"]])
        done = np.stack([f["done"] for f in o["frames"]])
        v = np.diff(pos, axis=0) / full.DT
        speed = np.linalg.norm(v, axis=-1)
        turn = np.angle(np.exp(1j * np.diff(np.arctan2(v[..., 1], v[..., 0]), axis=0)))
        on = (speed[1:] > 2) & (speed[:-1] > 2) & ~done[2:][..., None]
        cum = np.cumsum(np.where(on, turn, 0), axis=0)
        out["man" if man else "zone"] = 100 * float((cum.max(0) - cum.min(0) > np.radians(270)).mean())
    return out


def line(name: str, s: dict) -> str:
    return (
        f"{name:12} 20+ {s['deep20']:4.1f}%  {s['within']:2}/16  go {s['go'][0]:+4.0f} {s['go'][1]:+4.0f}  "
        f"s/d/o {s['pbu']['slant']:4.1f}/{s['pbu']['drag']:4.1f}/{s['pbu']['out']:4.1f}  caught {s['catch']:4.1f}  "
        f"picked {s['pick']:3.1f}  thrown away {s['away']:4.1f}  throw {s['time']:.2f}s  loops man {s['loops']['man']:.1f} zone {s['loops']['zone']:.1f}"
    )


def main() -> None:
    data = full.inputs()
    real20 = 100 * data_real20()
    print(f"real: 20+ yd {real20:.1f}%  thrown away {100 * json.loads((HERE / 'real_v41.json').read_text())['away']:.1f}%  caught 67.1  picked 2.0")
    out = {}
    print(f"\nsame luck (seed {SAME}), each switch on 4.1:")
    for name, sw in PLAN.items():
        out[name] = score(data, sw, SAME)
        out[name]["loops"] = loops(data, sw, SAME)
        print(line(name, out[name]), flush=True)
    print(f"\nfresh seed ({FRESH}), the verdict:")
    f = out["fresh"] = score(data, full.V42, FRESH)
    f["loops"] = loops(data, full.V42, FRESH)
    print(line("4.2 fresh", f))
    print("\nby route, fresh: lab caught % (lab minus real), share of targets %")
    for r in FITTED:
        print(f"  {r:8}" + "".join(f" | {c:4} {f['cells'][f'{r}_{c}']:5.1f} ({f['off'][f'{r}_{c}']:+4.0f}) n {f['n'][f'{r}_{c}']:5}" for c in ("man", "zone")) + f" | share {f['share'][r]:4.1f} real {100 * data['mix'][r]:4.1f}")
    bars = dict(
        deep=abs(f["deep20"] - real20) <= 5,
        cells=f["within"] >= 12,
        go=max(abs(v) for v in f["go"]) <= 15,
        slant=f["pbu"]["slant"] > max(f["pbu"]["drag"], f["pbu"]["out"]),
    )
    print("\nbars (fresh):", "  ".join(f"{k} {'MET' if v else 'MISSED'}" for k, v in bars.items()))
    out["bars"] = bars
    (HERE / "lab_v42.json").write_text(json.dumps(out, indent=1), newline="\n")


def data_real20() -> float:
    return json.loads((HERE / "need_v42.json").read_text())["real"][-1]


if __name__ == "__main__":
    main()
