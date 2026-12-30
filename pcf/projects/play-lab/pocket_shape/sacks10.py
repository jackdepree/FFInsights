"""RULES_SHAPE10.md step 1: four-man sacks under real 2023-2024 throw times, the gate's ten
settings, 1.7 (before) and 1.8, by time and by who made them."""

from __future__ import annotations

import json

import numpy as np
import polars as pl
import real
import shape2
import shape10
import sim3
import sim6

PLAYS = 10_000
BINS = ((0, 2.4), (2.4, 3.2), (3.2, 4.7), (4.7, 99))


def main() -> None:
    main_ = pl.concat([real.dropbacks(s).filter(pl.col("rushers") == 4) for s in real.MAIN])
    q = np.asarray(real.clock(main_), np.float32)
    kept = json.loads((real.OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())[::20][:10]
    dr = dict(sim3.draws(PLAYS, 11), **shape2.draws(PLAYS, 11))
    print("% of dropbacks, middle of ten settings. Real, about: 6.3 = 0.6 before 2.4 s, 2.5, 2.5, 0.6 later | pressure 29")
    for label, on in (("1.7 (before)", shape10.BEFORE), ("1.8", shape10.CHANGES)):
        rows = []
        for s in kept:
            o = sim6.run(4, dr, q, {k: s[k] for k in ("bust", "R", "d", "ps")}, on=on)
            sack, end, by = o["sack"], o["time"], np.maximum(o["sack_by"], 0)
            at = np.arange(PLAYS)
            loose = sack & o["loose0"][at, by]
            quick = sack & o["quick"][at, by] & ~loose
            who = [100 * m.mean() for m in (loose, quick, sack & ~loose & ~quick)]
            bins = [100 * (sack & (end >= a) & (end < b)).mean() for a, b in BINS]
            by_bin = [100 * (m & (end >= a) & (end < b)).mean() for m in (loose, quick, sack & ~loose & ~quick) for a, b in BINS]
            rows.append([100 * sack.mean(), *bins, *who, 100 * o["pressure"].mean(), *by_bin])
        r = np.array(rows)
        m = np.median(r, 0)
        print(
            f"{label:12} sack {m[0]:.1f}% (settings {r[:, 0].min():.1f} to {r[:, 0].max():.1f}) | before 2.4 {m[1]:.1f}, 2.4-3.2 "
            f"{m[2]:.1f}, 3.2-4.7 {m[3]:.1f}, later {m[4]:.1f} | by unblocked {m[5]:.1f}, snap winner {m[6]:.1f}, other {m[7]:.1f} | pressure {m[8]:.1f}",
            flush=True,
        )
        for k, name in enumerate(("unblocked", "snap winner", "other")):
            print(f"    {name:11}: " + ", ".join(f"{m[9 + 4 * k + j]:.2f}" for j in range(4)))


if __name__ == "__main__":
    main()
