"""Play 2 of the 1.8 page (drawn number 2, throw at 3.4 s): the left tackle's try and after."""

from __future__ import annotations

import json

import numpy as np
import real
import shape2
import shape10
import sim3
import sim6


def main() -> None:
    kept = json.loads((real.OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{n: kept[0][n] for n in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    dice = dict(sim3.draws(4000, 1808), **shape2.draws(4000, 1808))
    o = sim6.run(4, {n: v[1:2] for n, v in dice.items()}, np.array([3.4], np.float32), knobs, on=shape10.CHANGES, record=True)
    print(f"reach {sim6.FIXED['sack']} yd | chance a try gets him {knobs['ps']:.2f}")
    print("   t | LDT to QB | QB speed | LDT speed | QB x, depth | LDT x, depth | recovering")
    for f in o["frames"]:
        k = round(f["t"] / 0.05)
        if f["t"] < 1.6 - 1e-6 or f["t"] > 3.65 or k % 2:
            continue
        q, r = np.ravel(f["q"])[:2], f["r"][0, 1]
        v = f["v"][0]
        print(f"{f['t']:4.2f} | {np.linalg.norm(r - q):9.2f} | {np.linalg.norm(v[-1]):8.1f} | {np.linalg.norm(v[1]):9.1f} | "
              f"{q[0]:5.1f} {-q[1]:5.1f} | {r[0]:5.1f} {-r[1]:5.1f} | {'yes' if f['cool'][0, 1] else ''}")


if __name__ == "__main__":
    main()
