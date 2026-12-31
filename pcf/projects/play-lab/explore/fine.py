"""The forecasts at half the time step, beside the scored ones (they changed once rushers were 5 or 6).

A check made after the test numbers were opened. It scores nothing and changes no setting.
"""

from __future__ import annotations

import json
from multiprocessing import Pool

import numpy as np
import sim
from forecast import PLAYS, SEED, gaps, kept_settings, plain, throws
from real import OUT


def one(knobs):
    sc = json.loads((OUT / "tune.json").read_text())["scramble"]
    dr, q = sim.draws(PLAYS, SEED), throws()
    return [
        [
            sim.summary(sim.run(n, dr, q, knobs, dt=dt), scramble=sc)[0, :7]
            for n in (3, 4, 5, 6)
        ]
        for dt in (0.025, 0.0125)
    ]


def main() -> None:
    test = json.loads((OUT / "test.json").read_text())
    with Pool(4) as pool:
        res = np.array(pool.map(one, kept_settings(), chunksize=1))  # setting, dt, size, number
    np.save(OUT / "fine.npy", res)
    real = {n: np.array(test[str(n)]["real"]) for n in (3, 4, 5, 6)}
    weights = {n: real[n][7:] for n in real}
    for d, dt in enumerate((0.025, 0.0125)):
        mid = np.median(res[:, d], 0)
        print(f"\nstep {dt} s: percent (pressure, sack, five time bins)")
        for i, n in enumerate((3, 4, 5, 6)):
            print(f"  {n}: {np.round(100 * mid[i], 1)}")
        pred = {n: mid[i] for i, n in enumerate((3, 4, 5, 6))}
        print("  average gaps sim", np.round(100 * gaps(pred, real, weights), 2))
        for name in plain(3):
            p = {n: plain(n)[name] for n in (3, 4, 5, 6)}
            print("  average gaps", name, np.round(100 * gaps(p, real, weights), 2))


if __name__ == "__main__":
    main()
