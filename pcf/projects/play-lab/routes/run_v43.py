"""Version 4.3: each new switch on top of 4.2, then all, on the same luck; then a fresh seed
(RULES_V43.md). ``python run_v43.py``."""

from __future__ import annotations

import json
from pathlib import Path

import full
from real_v4 import FITTED
from run_v42 import data_real20, line, loops, score

HERE = Path(__file__).parent
SAME, FRESH = 77, 130077
PLAN = {"4.2": full.V42} | {k: full.V42 | {k} for k in ("mirror", "rally", "cut", "pick")} | {"4.3": full.V43}


def main() -> None:
    data = full.inputs()
    real20 = 100 * data_real20()
    print(f"real: 20+ yd {real20:.1f}%  caught 67.1  picked 2.0  thrown away 4.1%")
    out = {}
    print(f"\nsame luck (seed {SAME}), each switch on 4.2:")
    for name, sw in PLAN.items():
        out[name] = score(data, sw, SAME)
        out[name]["loops"] = loops(data, sw, SAME)
        print(line(name, out[name]), flush=True)
    print(f"\nfresh seed ({FRESH}):")
    f = out["fresh"] = score(data, full.V43, FRESH)
    f["loops"] = loops(data, full.V43, FRESH)
    print(line("4.3 fresh", f))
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
    (HERE / "lab_v43.json").write_text(json.dumps(out, indent=1), newline="\n")


if __name__ == "__main__":
    main()
