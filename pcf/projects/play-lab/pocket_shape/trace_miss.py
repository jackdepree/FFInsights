"""Why the free end in 1.0-first's plays 3 and 5 never sacked him: every try he made, and every
moment he was within reach. ``python trace_miss.py``."""

from __future__ import annotations

import json

import numpy as np
import page11
import polars as pl
import real
import shape12
import sim
import sim6

frozen = json.loads(open("pocket_1.0-first.json").read())
knobs = dict(zip(frozen["names"], frozen["knobs"][frozen["ids"].index(frozen["middle"])], strict=True))
dice = shape12.draws(page11.N_DRAWN, page11.SEED)
four = pl.concat([real.dropbacks(y).filter(pl.col("rushers") == 4) for y in real.MAIN])
clock = np.asarray(real.clock(four), np.float32)
throws = np.clip(np.random.default_rng(page11.SEED).choice(clock, page11.N_DRAWN), *page11.THROWS).astype(np.float32)
for play, i in ((3, 11), (5, 48)):
    dr = {k: v[i : i + 1] for k, v in dice.items()}
    o = sim6.run(4, dr, throws[i : i + 1], knobs, on=shape12.CHANGES, record=True)
    print(f"\nPlay {play}: ends {float(o['time'][0]):.2f} s, sack {bool(o['sack'][0])} | reach {sim.FIXED['sack']} yd | psf {knobs['psf']:.3f} ps {knobs['ps']:.3f}")
    print(f"  first try's die {float(dr['u_sack'][0, 0]) if 'u_sack' in dr else float('nan'):.3f}")
    was = False
    close = 0.0
    prev = None
    for f in o["frames"]:
        d = float(np.linalg.norm(f["r"][0, 0] - f["q"][0]))
        inside = d < sim.FIXED["sack"]
        close += inside * sim.FIXED["dt"]
        state = (bool(f["missed"][0, 0]), bool(f["free"][0, 0]))
        if inside != was or state != prev:
            print(f"  t {f['t']:.2f}  distance {d:.2f}  within reach {inside}  down after a miss {state[0]}  free {state[1]}")
        was, prev = inside, state
    print(f"  time within reach: {close:.2f} s | first miss at {float(o['miss_at'][0, 0]):.2f} s, last miss at {float(o['t_miss'][0, 0]):.2f} s")
