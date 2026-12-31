"""The CEO's marks on the 1.4 page's plays 4 and 6 (edge rushers too deep, inside push too
little), measured before and after 1.6. Nothing is changed."""

from __future__ import annotations

import json

import numpy as np
import shape2
import shape8
import sim3
import sim6
from real import OUT


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{k: kept[0][k] for k in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    dice = dict(sim3.draws(40_000, 1404), **shape2.draws(40_000, 1404))
    for page, draw in ((4, 4), (6, 8)):
        one = {k: v[draw - 1 : draw] for k, v in dice.items()}
        for label, on in (("1.4", shape8.BEFORE), ("1.6", shape8.CHANGES)):
            o = sim6.run(4, one, np.array([3.5], np.float32), knobs, on=on, record=True)
            f = [x for x in o["frames"] if x["t"] <= 3.5 + 1e-6]
            qb = np.array([np.ravel(x["q"])[:2] for x in f])
            r = np.array([x["r"][0, :4] for x in f])
            b = np.array([x["b"][0, 1:4] for x in f])
            behind = qb[:, None, 1] - r[..., 1]
            print(
                f"1.4 page play {page}, {label}: left end {behind[:, 0].max():.1f} yd behind the QB at most, right end "
                f"{behind[:, 3].max():.1f} | LG, C, RG pushed back by 3.5 s: "
                + ", ".join(f"{-x:.1f}" for x in b[-1, :, 1])
                + f" yd behind the line, QB at {-qb[-1, 1]:.1f}"
            )


if __name__ == "__main__":
    main()
