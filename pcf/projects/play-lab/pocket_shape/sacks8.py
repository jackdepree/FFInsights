"""RULES_SHAPE8.md step 2: four-man sacks under real 2023-2024 throw times, the gate's ten
settings, 1.4 (before) and 1.6, with the unblocked plays and the time bins."""

from __future__ import annotations

import json

import numpy as np
import polars as pl
import real
import shape2
import shape8
import sim3
import sim6

PLAYS = 10_000


def main() -> None:
    main_ = pl.concat([real.dropbacks(s).filter(pl.col("rushers") == 4) for s in real.MAIN])
    q = np.asarray(real.clock(main_), np.float32)
    rate = 100 * real.arrays(main_)["sack"].astype(float).mean()
    print(f"real four-man sack rate {rate:.1f}% | real sack times (Commanders 2024) 2.4, 3.2, 4.7 s")
    kept = json.loads((real.OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())[::20][:10]
    dr = dict(sim3.draws(PLAYS, 11), **shape2.draws(PLAYS, 11))
    for label, on in (("1.4 (before)", shape8.BEFORE), ("1.6", shape8.CHANGES)):
        rows = []
        for s in kept:
            o = sim6.run(4, dr, q, {k: s[k] for k in ("bust", "R", "d", "ps")}, on=on)
            sack, end = o["sack"], o["time"]
            loose = o["loose0"][:, :4].any(1)
            bins = [100 * (sack & (end >= a) & (end < b)).mean() for a, b in ((0, 2.4), (2.4, 3.2), (3.2, 4.7), (4.7, 99))]
            rows.append(
                [100 * sack.mean(), *np.percentile(end[sack], (10, 50, 90)), 100 * loose.mean(),
                 100 * sack[loose].mean(), 100 * sack[~loose].mean(), *bins, 100 * o["pressure"].mean()]
            )
        r = np.array(rows)
        m = np.median(r, 0)
        print(
            f"{label:12} sack {m[0]:.1f}% (settings {r[:, 0].min():.1f} to {r[:, 0].max():.1f}) | sack time 10/50/90 "
            f"{m[1]:.2f}, {m[2]:.2f}, {m[3]:.2f} s | unblocked man in {m[4]:.1f}% of plays, sacked {m[5]:.1f}% of those, "
            f"{m[6]:.1f}% of the rest | sacks before 2.4 {m[7]:.1f}, 2.4-3.2 {m[8]:.1f}, 3.2-4.7 {m[9]:.1f}, later "
            f"{m[10]:.1f} (% of dropbacks) | pressure {m[11]:.1f}%",
            flush=True,
        )


if __name__ == "__main__":
    main()
