"""Does the quarterback's choice move pressured balls from 2.5-3 s into 2-2.5 s? The two closest
1.9 settings, switch on and off on the same dice (20,000 plays). ``python trace_early.py``."""

import numpy as np
import refit10
import search12
import shape11
import shape12
import sim6

EDGES = [0, 2.0, 2.5, 3.0, 4.0, 99]
BINS = ["<2", "2-2.5", "2.5-3", "3-4", "4+"]
c, t = search12.combos(), refit10.target()
q = np.array(t["throw_q"], np.float32)
for i in (116, 774):
    knobs = dict(zip(search12.NAMES, map(float, c[i]), strict=True))
    dr = shape12.draws(20_000, 14)
    off = sim6.run(4, dr, q, knobs, on=shape11.CHANGES)
    on = sim6.run(4, dr, q, knobs, on=shape12.CHANGES)
    print(f"\ncombination {i} (hot {knobs['hot']:.2f} s, lr {knobs['lr']:.2f})")
    for name, o in (("off", off), ("on", on)):
        out = ~o["sack"]
        b = np.digitize(o["time"], EDGES) - 1
        hot = np.bincount(b[out & o["pressure"]], minlength=5)
        calm = np.bincount(b[out & ~o["pressure"]], minlength=5)
        print(f"  {name:3} pressured balls {hot.tolist()} | clean {calm.tolist()} | pressured share {np.round(100 * hot / np.maximum(hot + calm, 1), 1).tolist()}")
    both = off["pressure"] & on["pressure"] & ~off["sack"] & ~on["sack"]
    a, z = np.digitize(off["time"][both], EDGES) - 1, np.digitize(on["time"][both], EDGES) - 1
    for k in (1, 2):
        m = a == k
        print(f"  balls at {BINS[k]} with it off ({m.sum()}): with it on {dict(zip(BINS, np.bincount(z[m], minlength=5).tolist(), strict=True))}")
    m = z == 1
    print(f"  balls at 2-2.5 with it on ({m.sum()}): came from {dict(zip(BINS, np.bincount(a[m], minlength=5).tolist(), strict=True))}")
