"""The one look at 2025 weeks 1-16 (RULES.md): `v4` and the chosen version, ratings from 2024.
`PR_NEW=2025 python .../confirm.py <chosen> <base> > .../confirm_2025.txt`.
Dry run first, nothing of 2025 opened: `python .../confirm.py <chosen> <base>` scores 2023 into 2024."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

c = pl.col


def main(chosen: str, base: str) -> None:
    s = core.NEW - 1
    if core.NEW == 2025:
        g = core.build()
        assert g.filter(c("season") == 2025)["week"].max() <= 16
    else:
        g = core.games()
    rat = core.ratings(g, base)
    names = list(dict.fromkeys([chosen, "v4"]))
    x = core.pairs(g, {n: rat[n] for n in names}, seasons=(s,))
    z = [f"z_{n}" for n in names]
    print(f"ratings from {s}, outcomes {s + 1}{' weeks 1-16' if core.NEW == 2025 else ' (dry run)'}")
    for label, d, ys, w in (
        ("A: movers, own rates", x.filter(c("mover")), ["y_hs", "y_pfr"], None),
        ("A for all men", x, ["y_hs", "y_pfr"], None),
        ("B: movers, his new team, on less off", core.team_rows(x.filter(c("mover"))), ["d_press", "d_points"], "w"),
    ):
        t = core.score(d, z, ys, w)
        print(f"\n{label}: {d.height} rows")
        for n, k in zip(names, z, strict=True):
            print(f"  {n:13s} r {core.iv(t[k])}")
        if len(z) > 1:
            print(f"  {names[0]} less v4: {core.iv(t[z[0]] - t[z[1]])}")


if __name__ == "__main__":
    main(*sys.argv[1:])
