"""Version 1.2: the 20 closest settings with each new knob switched off (../RULES_V3.md)."""

from __future__ import annotations

from multiprocessing import Pool

import numpy as np
import search3 as s
from real import OUT

CASES = dict(as_is=(), bust_off=("bust",), snap_off=("snap",), both_off=("bust", "snap"))


def closest(n: int = 20) -> np.ndarray:
    """The re-run settings with quick pressure, nearest first."""
    rows, sets = np.load(OUT / "keep3_rows.npy"), np.load(OUT / "keep3_sets.npy")
    worst = np.where(rows[:, 2] > s.QUICK, s.misses(rows).max(1), np.inf)
    return sets[worst.argsort()[:n]]


def main() -> None:
    near = closest()
    names = list(s.RANGES)
    jobs = []
    for off in CASES.values():
        sets = near.copy()
        for knob in off:
            sets[:, names.index(knob)] = 0.0
        jobs += [(sets[i : i + 1], 10000, 12, (4, 5, 6)) for i in range(len(sets))]
    with Pool(4) as pool:
        rows = np.concatenate(list(pool.imap(s.evaluate, jobs)))
    rows = rows.reshape(len(CASES), len(near), -1)
    np.save(OUT / "off3.npy", rows)
    for case, r in zip(CASES, rows, strict=True):
        miss = s.misses(r).max(1)
        fit = (miss <= s.KEEP_BAR) & (r[:, 2] > s.QUICK)
        print(
            f"{case:9} closest: under-2.0 {100 * r[0, 2]:.1f}% worst miss {miss[0]:.1f} | "
            f"20 closest: under-2.0 median {100 * np.median(r[:, 2]):.1f}%, worst miss median "
            f"{np.median(miss):.1f}, still fit {int(fit.sum())}/{len(r)}"
        )
        print("   closest numbers", np.round(r[0], 3).tolist(), flush=True)


if __name__ == "__main__":
    main()
