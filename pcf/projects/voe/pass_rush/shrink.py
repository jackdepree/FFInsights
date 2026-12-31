"""RULES.md's sensitivity, after the choice: the chosen version at shrink 150, 300 and 600 on A
(movers), against v4 as shipped (300). It can't change the choice."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

g = core.games()
inf = core.info(g)
rat = {"v4": core.values(g, inf, "v4", "plain"), **{f"plain_{k}": core.values(g, inf, "plain", "plain", k=k) for k in (150, 300, 600)}}
x = core.pairs(g, rat)
x = x.filter(core.c("mover"))
t = core.score(x, [f"z_{n}" for n in rat], ["y_hs", "y_pfr"], None)
print(f"A, movers, {x.height} rows")
for n in rat:
    line = f"  {n:10s} r {core.iv(t['z_' + n])}"
    print(line if n == "v4" else f"{line}; less v4 {core.iv(t['z_' + n] - t['z_v4'])}")
