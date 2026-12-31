"""Play 5 of the 1.4 page (draw 6 of seed 1404): why the free left tackle's sack did not come.
A trace, no change."""

from __future__ import annotations

import json

import numpy as np
import page7
import shape2
import sim3
import sim6
from real import OUT

NAMES = ("LE", "LDT", "RDT", "RE")


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{k: kept[0][k] for k in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    dice = dict(sim3.draws(page7.N_DRAWN, page7.SEED), **shape2.draws(page7.N_DRAWN, page7.SEED))
    one = {k: v[5:6] for k, v in dice.items()}
    o = sim6.run(4, one, np.array([page7.THROW], np.float32), knobs, on=page7.ON, record=True)
    print(f"sack reach 0.9 yd | one tackle try succeeds with chance ps = {knobs['ps']:.2f} | pressure circle {knobs['R']:.2f} yd")
    print("   t | " + " | ".join(f"{n}: to QB, speed, free, missed" for n in NAMES[1:2]) + " | QB speed")
    last = None
    for f in o["frames"]:
        t = f["t"]
        if t > page7.THROW + 1e-6:
            break
        d = float(np.linalg.norm(f["r"][0, 1] - np.ravel(f["q"])[:2]))
        state = (bool(f["free"][0, 1]), bool(f["missed"][0, 1]))
        if int(round(t * 100)) % 20 == 0 or state != last or d < 1.2:
            print(
                f"{t:4.2f} | {d:4.2f} yd {np.linalg.norm(f['v'][0, 1]):4.1f} yd/s free {state[0]!s:5} missed {state[1]!s:5}"
                f" | {np.linalg.norm(f['v'][0, -1]):.1f}"
            )
        last = state
    print("tackle try missed at", np.round(o["t_miss"][0][:4], 2), "| sack", bool(o["sack"][0]), "at", round(float(o["time"][0]), 2))


if __name__ == "__main__":
    main()
