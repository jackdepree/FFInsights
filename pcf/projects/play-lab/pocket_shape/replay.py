"""RULES_SHAPE7.md step 1: the six reviewed plays (seed 9461, same luck, 3.5 s) under 1.3f, 1.4
and 1.4 with each switch off."""

from __future__ import annotations

import json

import numpy as np
import shape2
import shape6
import shape7
import sim3
import sim6
from real import OUT

DRAWN = (1, 2, 3, 4, 5, 7)  # depths_1.3f.txt
NAMES = ("LE", "LDT", "RDT", "RE")
THROW = 3.5
VERSIONS = {
    "1.3f": shape6.CHANGES,
    "1.4": shape7.CHANGES,
    "1.4 no cost": tuple(c for c in shape7.CHANGES if c != "cost"),
    "1.4 no counter": tuple(c for c in shape7.CHANGES if c != "counter"),
}


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{k: kept[0][k] for k in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    dice = dict(sim3.draws(60, 9461), **shape2.draws(60, 9461))
    for n, i in enumerate(DRAWN, 1):
        dr = {k: v[i - 1 : i] for k, v in dice.items()}
        print(f"Play {n}")
        for label, on in VERSIONS.items():
            o = sim6.run(4, dr, np.array([THROW], np.float32), knobs, on=on, record=True)
            frames = [f for f in o["frames"] if f["t"] <= THROW + 1e-6]
            gap = np.array([np.linalg.norm(f["r"][0, :4] - f["q"][0], axis=-1) for f in frames])
            best = int(gap.min(0).argmin())
            sack = bool(o["sack"][0]) and o["time"][0] <= THROW
            notes = [f"SACK at {o['time'][0]:.2f} s" if sack else "no sack"]
            notes.append(f"closest {NAMES[best]} {gap.min():.1f} yd")
            for r in range(4):
                if o["quick"][0, r]:
                    t = np.array([f["t"] for f in frames])[int(gap[:, r].argmin())]
                    end_y = -frames[-1]["r"][0, r, 1]
                    notes.append(f"snap winner {NAMES[r]}: {gap[:, r].min():.1f} yd at {t:.1f} s, ends {end_y:.1f} deep")
                if o["t_counter"][0, r] <= THROW:
                    notes.append(f"{NAMES[r]} cuts inside at {o['t_counter'][0, r]:.1f} s")
            print(f"  {label:15} " + " | ".join(notes))


if __name__ == "__main__":
    main()
