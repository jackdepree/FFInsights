"""The gate's ten settings on the clock they were fitted on (throws behind the line left out),
against the fit's own four-man sack target. The picture gate has no sack line."""

from __future__ import annotations

import json

import numpy as np
import real
import shape2
import shape8
import sim3
import sim6


def main() -> None:
    t = json.loads((real.OUT / "tune3.json").read_text())
    q = np.asarray(t["throw_q"], np.float32)
    mid, bar = 100 * t["target"][1], 100 * t["tol"][1]
    print(f"fit target: sack {mid:.1f}%, kept if within 2 bars of {bar:.2f}: {mid - 2 * bar:.1f} to {mid + 2 * bar:.1f}%")
    kept = json.loads((real.OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())[::20][:10]
    dr = dict(sim3.draws(10_000, 12), **shape2.draws(10_000, 12))
    for label, on in (("1.4", shape8.BEFORE), ("1.6", shape8.CHANGES)):
        r = [100 * sim6.run(4, dr, q, {k: s[k] for k in ("bust", "R", "d", "ps")}, on=on)["sack"].mean() for s in kept]
        print(f"{label}: sack {np.median(r):.1f}% (settings {min(r):.1f} to {max(r):.1f}), "
              f"{sum(abs(x - mid) <= 2 * bar for x in r)} of 10 inside", flush=True)


if __name__ == "__main__":
    main()
