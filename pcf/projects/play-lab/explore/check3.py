"""Version 1.2 property checks: each new knob on and off, one line per setting and rush size."""

from __future__ import annotations

import time
from multiprocessing import Pool

import numpy as np
import sim
import sim3
import check2
from search3 import target

sim.TOP[:] = sim3.TOP  # check2 reads the rushers' top speeds from sim
check2.sim2 = sim3
BASE = dict(lw=0.15, v0=1.2, R=2.5, lr=2.5, k=0.66, d=0.23, ps=0.9)
CASES = dict(off=(0.0, 0.0), bust=(0.1, 0.0), snap=(0.0, 0.15), both=(0.1, 0.15))


def one(job) -> str:
    name, n = job
    t0 = time.time()
    t = target()
    q = np.array(t["throw_q"], np.float32)
    knobs = dict(BASE, bust=CASES[name][0], snap=CASES[name][1])
    o = sim3.run(n, sim3.draws(10000, 3), q, knobs)
    r = sim3.summary(o, (1, 10000), t["scramble"])[0]
    early = o["t_press"] < 2
    free = o["unblocked"][early].mean() if early.any() else 0.0
    m = check2.motion(n, knobs, q, 1500)
    s = check2.step_shift(n, knobs, q)
    return (
        f"{name:5}{n} press {100 * r[0]:.1f} sack {100 * r[1]:.1f} curve "
        f"{np.round(100 * r[2:7], 1)} early unblocked {free:.2f} | over {m['over_speed']:.3f} "
        f"jolt {m['jolt']:.0f} cross {100 * m['cross']:.2f}% closest {m['closest']:.2f} "
        f"step {s[0]:+.2f} {s[1]:+.2f} ({time.time() - t0:.0f}s)"
    )


if __name__ == "__main__":
    with Pool(4) as pool:
        for line in pool.imap(one, [(name, n) for name in CASES for n in (3, 4, 5, 6)]):
            print(line, flush=True)
