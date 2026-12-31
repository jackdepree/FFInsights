"""The two stuffed-run causes, each alone, on their own seed (RULES_V2_1.md). Run: python stuffed21.py"""

from __future__ import annotations

from multiprocessing import Pool
from statistics import mean

import gate

SEED = 8410
REAL = {7: 16.7, 8: 20.0}


def one(job: tuple) -> dict:
    gate.GATE_SEED = SEED
    return gate.one(job)


if __name__ == "__main__":
    with Pool(4) as pool:
        got = {k: pool.map(one, [(i, k) for i in range(gate.N)], chunksize=20)
               for k in ("none", "only NO_HEAD_ON_FALL", "only SPEED_BREAKS")}
    base = {b: 100 * mean(gate.whole(p["yards"]) <= 0 for p in got["none"] if p["box"] == b) for b in (6, 7, 8)}
    print("2.0 stuffed: " + "  ".join(f"box {b} {v:.1f}%" for b, v in base.items()))
    for label in ("only NO_HEAD_ON_FALL", "only SPEED_BREAKS"):
        s = {b: 100 * mean(gate.whole(p["yards"]) <= 0 for p in got[label] if p["box"] == b) for b in (6, 7, 8)}
        closed = {b: (s[b] - base[b]) / (REAL[b] - base[b]) for b in REAL}
        print(f"{label}: " + "  ".join(f"box {b} {v:.1f}%" for b, v in s.items())
              + "; gap closed " + "  ".join(f"box {b} {v:.0%}" for b, v in closed.items())
              + f"  -> {'PASS' if min(closed.values()) >= 1 / 3 else 'FAIL'}")
