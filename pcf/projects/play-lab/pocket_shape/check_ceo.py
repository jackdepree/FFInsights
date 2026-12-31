"""RULES_SHAPE5.md's check: the six 1.3d plays (same luck, held to 4.5 s) under 1.3d and 1.3e,
against the CEO's stay or leave answers (REVIEW_1.3d.md). A check, never tuned to."""

from __future__ import annotations

import json

import numpy as np
import shape2
import shape4
import shape5
import sim3
import sim6
from real import OUT

CEO = ("right", "left", "right", "stay", "stay", "stay")
DRAWN = (1, 3, 4, 5, 6, 8)  # depths_1.3d.txt
THROW = 4.5


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{k: kept[0][k] for k in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    dice = dict(sim3.draws(60, 8353), **shape2.draws(60, 8353))
    for label, on in (("1.3d", shape4.CHANGES), ("1.3e", shape5.CHANGES)):
        hits, cells = 0, []
        for i, said in zip(DRAWN, CEO, strict=True):
            dr = {k: v[i - 1 : i] for k, v in dice.items()}
            o = sim6.run(4, dr, np.array([THROW], np.float32), knobs, on=on, record=True)
            did = "stay"
            if o["t_esc"][0] <= THROW:
                at = [f for f in o["frames"] if f["t"] <= THROW + 1e-6][-1]
                did = "right" if at["q"][0, 0] > 0 else "left"
                did += f" at {o['t_esc'][0]:.1f}s"
            hits += did.split()[0] == said
            cells.append(f"play {len(cells) + 1}: CEO {said}, model {did}")
        print(f"{label}: {hits} of 6 match\n  " + "\n  ".join(cells))


if __name__ == "__main__":
    main()
