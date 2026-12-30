"""Version 2.1's search (RULES_V2.md): version 2's, six switches on, every play counted or thrown plays only.
``python search_v21.py all`` or ``python search_v21.py thrown``."""

from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool

import numpy as np
import sim
from real import TUNED
from real_v2 import COLS, OUT
from search_v2 import KEEP_BAR, KEY, NAMES, STAGES, WORKERS, misses, score, target

SW = frozenset({"attach", "wait", "hole", "sit", "stay", "face"})
DIR = OUT / "v21"


def evaluate(args) -> np.ndarray:
    mode, block, n, seed = args
    t, m = target(), len(block)
    dr = sim.draws(n, seed)
    big = {k: np.concatenate([v] * m) for k, v in dr.items()}
    knobs = {name: np.repeat(block[:, i], n) for i, name in enumerate(sim.RANGES)}
    cols = []
    for r in TUNED:
        o = sim.run(r, True, big, t, t["cushion"], knobs, sw=SW)
        mask = np.ones((m, n), bool)
        if mode == "thrown":
            mask = sim.thrown(o["gap_release"].reshape(m, n))
        cols += [(o[KEY[c]].reshape(m, n) & mask).sum(1) / mask.sum(1) for c in COLS]
    return np.stack(cols, 1)


def sweep(pool, mode: str, sets: np.ndarray, stage: str) -> np.ndarray:
    _, n, seed, block = STAGES[stage]
    t0 = time.time()
    jobs = [(mode, sets[i : i + block], n, seed) for i in range(0, len(sets), block)]
    rows = np.concatenate(pool.map(evaluate, jobs))
    np.save(DIR / f"{mode}_{stage}_sets.npy", sets)
    np.save(DIR / f"{mode}_{stage}.npy", rows)
    best = misses(rows).max(1)
    print(
        f"{stage}: {len(sets)} settings, {time.time() - t0:.0f}s, closest worst miss {best.min():.2f} bars,"
        f" fit {int((best <= KEEP_BAR).sum())}",
        flush=True,
    )
    return rows


def main() -> None:
    mode = sys.argv[1]
    assert mode in ("all", "thrown")
    DIR.mkdir(parents=True, exist_ok=True)
    lo, hi = (np.array(x) for x in zip(*sim.RANGES.values(), strict=True))
    g = np.random.default_rng(41)
    print(f"plays counted: {mode}")
    with Pool(WORKERS) as pool:
        sets = lo + (hi - lo) * g.random((STAGES["screen"][0], len(lo)))
        rows = sweep(pool, mode, sets, "screen")
        near = sets[np.argsort(score(rows))[:40]]
        n = STAGES["refine"][0]
        new = np.clip(
            near[g.integers(0, len(near), n)] + g.normal(0, 0.07, (n, len(lo))) * (hi - lo), lo, hi
        )
        rows2 = sweep(pool, mode, new, "refine")
        every, got = np.concatenate([sets, new]), np.concatenate([rows, rows2])
        ids = np.argsort(score(got))[: STAGES["keep"][0]]
        fine = sweep(pool, mode, every[ids], "keep")
    worst = misses(fine).max(1)
    i = int(score(fine).argmin())
    best = dict(zip(sim.RANGES, every[ids][i].tolist(), strict=True))
    (DIR / f"{mode}_closest.json").write_text(json.dumps(best))
    t = target()
    print(
        "kept",
        int((worst <= KEEP_BAR).sum()),
        "| closest knobs",
        {k: round(float(v), 2) for k, v in best.items()},
    )
    print("number          real   lab   miss in bars")
    for name, lab, miss in zip(NAMES, fine[i], misses(fine)[i], strict=True):
        print(f"{name:15} {100 * t['target'][name]:5.1f} {100 * lab:5.1f} {miss:6.1f}")
    print("worst miss", round(float(worst[i]), 2))
    diff = 100 * (fine[i][NAMES.index("slant_pbu")] - fine[i][NAMES.index("out_pbu")])
    print(f"slant minus quick out breakups {diff:+.1f} points (real +10.3)")


if __name__ == "__main__":
    main()
