"""Why nothing fits, and how much the throws a quarterback passes up could matter. ``python diagnose_v2.py``.

Fitting targets only: nothing held back is read.
"""

from __future__ import annotations

import json

import numpy as np
import sim
from real import TUNED
from real_v2 import COLS, OUT
from search_v2 import KEEP_BAR, KEY, NAMES, SW, misses, target

N, SEED = 40000, 91


def main() -> None:
    sets, rows = (
        np.concatenate([np.load(OUT / f"{a}{b}.npy") for a in ("screen", "refine")])
        for b in ("_sets", "")
    )
    miss = misses(rows)
    print(f"Of {len(rows)} searched settings, within two bars with one number left out:")
    print(
        " ", {n: int((np.delete(miss, i, 1).max(1) <= KEEP_BAR).sum()) for i, n in enumerate(NAMES)}
    )
    for j, c in enumerate(COLS):
        print(f"  the four {KEY[c]} numbers alone: {int((miss[:, j::3].max(1) <= KEEP_BAR).sum())}")
    # could this search find a fit that is there? plant one of its own settings as the target
    tol = np.array([target()["tol"][k] for k in NAMES])
    close = np.argsort(miss.max(1))[:200]
    found = [
        int(((np.abs(np.delete(rows, i, 0) - rows[i]) / tol).max(1) <= KEEP_BAR).sum())
        for i in close
    ]
    print(
        f"  planted: {np.mean(np.array(found) > 0):.0%} of 200 planted targets have a fit, median {np.median(found):.0f}"
    )

    t = target()
    knobs = json.loads((OUT / "closest.json").read_text())
    dr = sim.draws(N, SEED)
    print("\nclosest setting, all throws / with the most tightly covered quarter removed")
    print(
        "route   caught        picked      broken up     | gap yd  under1.5  out of reach  press  hip"
    )
    for r in TUNED:
        o = sim.run(r, True, dr, t, t["cushion"], knobs, sw=SW)
        open_ = o["sep"] >= np.quantile(o["sep"], 0.25)
        cells = "  ".join(
            f"{100 * o[KEY[c]].mean():5.1f}/{100 * o[KEY[c]][open_].mean():4.1f}" for c in COLS
        )
        print(
            f"{r:6} {cells}  | {o['sep'].mean():5.2f} {100 * (o['sep'] < 1.5).mean():8.1f}"
            f" {100 * (~o['catchable']).mean():10.1f} {100 * o['press'].mean():8.0f} {100 * o['hip'].mean():4.0f}"
        )
        for name, m in (("press", o["press"]), ("off", ~o["press"])):
            print(
                f"         {name:5} caught {100 * o['complete'][m].mean():4.1f}  broken up {100 * o['broken_up'][m].mean():4.1f}"
                f"  gap {o['sep'][m].mean():.2f}"
            )


if __name__ == "__main__":
    main()
