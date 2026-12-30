"""RULES_SHAPE7.md step 2: four-man sacks under real 2023-2024 throw times, the gate's ten
settings. Real: sack rate from play-by-play; sack times are the 2024 Commanders' (../RESULTS.md)."""

from __future__ import annotations

import json

import numpy as np
import polars as pl
import real
import shape2
import shape6
import shape7
import sim3
import sim6

PLAYS = 10_000
VERSIONS = {
    "1.3f (before)": shape6.CHANGES,
    "1.4": shape7.CHANGES,
    "1.4 no cost": tuple(c for c in shape7.CHANGES if c != "cost"),
    "1.4 no counter": tuple(c for c in shape7.CHANGES if c != "counter"),
}


def main() -> None:
    main_ = pl.concat([real.dropbacks(s).filter(pl.col("rushers") == 4) for s in real.MAIN])
    q = np.asarray(real.clock(main_), np.float32)
    rate = 100 * real.arrays(main_)["sack"].astype(float).mean()
    print(f"real four-man sack rate {rate:.1f}% | real sack times (Commanders 2024) 2.4, 3.2, 4.7 s")
    kept = json.loads((real.OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())[::20][:10]
    kept = [{k: s[k] for k in ("bust", "R", "d", "ps")} for s in kept]  # the gate's settings
    dr = dict(sim3.draws(PLAYS, 11), **shape2.draws(PLAYS, 11))
    for label, on in VERSIONS.items():
        rows = []
        for s in kept:
            o = sim6.run(4, dr, q, s, on=on)
            sack, snap = o["sack"], o["quick"].any(1)
            pct = np.percentile(o["time"][sack], (10, 50, 90))
            after = sack[snap].mean() if snap.any() else np.nan
            rows.append(
                [100 * sack.mean(), *pct, 100 * snap.mean(), 100 * after, 100 * sack[~snap].mean(),
                 100 * (o["t_counter"] < o["time"][:, None]).any(1).mean(), 100 * o["pressure"].mean()]
            )
        r = np.array(rows)
        m = np.median(r, 0)
        print(
            f"{label:15} sack {m[0]:.1f}% (settings {r[:, 0].min():.1f} to {r[:, 0].max():.1f}) | sack time "
            f"10/50/90 {m[1]:.2f}, {m[2]:.2f}, {m[3]:.2f} s | snap winner in {m[4]:.1f}% of plays, sacked "
            f"{m[5]:.1f}% of those, {m[6]:.1f}% of the rest | counter in {m[7]:.1f}% | pressure {m[8]:.1f}%",
            flush=True,
        )


if __name__ == "__main__":
    main()
