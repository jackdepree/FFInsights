"""RULES_SHAPE8.md step 1: the six plays of the 1.4 page with the same luck, before and after."""

from __future__ import annotations

import json

import numpy as np
import shape2
import shape8
import sim3
import sim6
from real import OUT

NAMES = ("LE", "LDT", "RDT", "RE")
DRAWS = (1, 2, 3, 4, 6, 8)


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{k: kept[0][k] for k in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    dice = dict(sim3.draws(40_000, 1404), **shape2.draws(40_000, 1404))
    for n, i in enumerate(DRAWS, 1):
        one = {k: v[i - 1 : i] for k, v in dice.items()}
        print(f"Play {n}")
        for label, on in (("1.4", shape8.BEFORE), ("1.6", shape8.CHANGES)):
            o = sim6.run(4, one, np.array([3.5], np.float32), knobs, on=on, record=True)
            f = [x for x in o["frames"] if x["t"] <= min(3.5, o["time"][0]) + 1e-6]
            d = np.array([np.linalg.norm(x["r"][0, :4] - np.ravel(x["q"])[:2], axis=-1) for x in f])
            j = int(d.min(0).argmin())
            end = f"SACK at {o['time'][0]:.2f} s" if o["sack"][0] and o["time"][0] <= 3.5 else "no sack"
            loose = [NAMES[k] for k in range(4) if o["loose0"][0, k]]
            print(f"  {label}  {end:15} | closest {NAMES[j]} {d[:, j].min():.1f} yd | unblocked: {', '.join(loose) or '-'}")


if __name__ == "__main__":
    main()
