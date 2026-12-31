"""Why a free linebacker doesn't get home: one change at a time (RULES_BLITZ.md, step 1). Not tuning.

One linebacker is left unblocked in every play of a five-man rush. We time how long he takes to get
within pressure range of the QB, with the throw held back so nothing cuts the play short.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import sim3
import sim4
from search3 import target
from real import OUT

LB, N = 4, 1000
CASES = {
    "as version 1.2 (2.2 wide, 4.5 deep)": {},
    "walked up (2.2 wide, at the line)": dict(start={LB: (2.2, 1.0)}),
    "from depth, off the edge (5.8 wide, 4.5 deep)": dict(start={LB: (5.8, 4.5)}),
    "walked up off the edge (5.8 wide)": dict(start={LB: (5.8, 1.0)}),
    "as 1.2, but no body can stop him": dict(ghost=(LB,)),
}


def forced(n_rush, dr, bust):
    out = np.zeros((len(dr["u_bust"]), sim3.NR), bool)
    out[:, LB] = True
    return out


def main() -> None:
    lane = "--lane" in sys.argv
    loose = "--loose" in sys.argv
    sim4._unblocked = forced
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    q = np.array([8.0], np.float32)
    dr = sim3.draws(N, 3)
    for label, kw in CASES.items():
        med, early, never, swaps = [], [], [], []
        for knobs in [kept[i] for i in range(0, len(kept), 12)]:
            k = {**knobs, "lr": 1e-6, "ps": 0.0}  # play on: no throw, no sack
            o = sim4.run(5, dr, q, k, record=True, lane=lane, loose=loose, **kw)
            swaps.append(o["switches"][:, LB].mean())
            t = np.array([f["t"] for f in o["frames"]])
            near = np.stack(
                [np.linalg.norm(f["r"][:, LB] - f["q"], axis=-1) < k["R"] for f in o["frames"]]
            )
            arrive = np.where(near.any(0), t[near.argmax(0)], np.inf)
            med.append(np.median(arrive))
            early.append((arrive < 2.5).mean())
            never.append(np.isinf(arrive).mean())
        print(
            f"{label:48} median arrival {np.median(med):.2f}s (settings {min(med):.2f}-{max(med):.2f})"
            f" | under 2.5s {100 * np.median(early):3.0f}% | never {100 * np.median(never):3.0f}%"
            f" | lane changes {np.median(swaps):.2f}"
        )


if __name__ == "__main__":
    main()
