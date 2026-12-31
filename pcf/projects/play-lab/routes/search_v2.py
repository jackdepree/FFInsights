"""The one search of version 2 (RULES_V2.md): six knobs on twelve man-coverage numbers. ``python search_v2.py``."""

from __future__ import annotations

import json
import time
from multiprocessing import Pool

import numpy as np
import sim
from real import TUNED
from real_v2 import COLS, OUT

SW = frozenset({"attach", "wait", "hole"})
KEEP_BAR = 2.0
STAGES = dict(
    screen=(500, 600, 5, 20), refine=(400, 1500, 6, 10), keep=(40, 8000, 7, 2)
)  # settings, plays, seed, block
KEY = dict(complete="complete", pick="pick", pbu="broken_up")
NAMES = [f"{r}_{c}" for r in TUNED for c in COLS]
WORKERS = 3


def target() -> dict:
    return json.loads((OUT / "tune.json").read_text())


def evaluate(args) -> np.ndarray:
    block, n, seed = args
    t, m = target(), len(block)
    dr = sim.draws(n, seed)
    big = {k: np.concatenate([v] * m) for k, v in dr.items()}
    knobs = {name: np.repeat(block[:, i], n) for i, name in enumerate(sim.RANGES)}
    cols = []
    for r in TUNED:
        o = sim.run(r, True, big, t, t["cushion"], knobs, sw=SW)
        cols += [o[KEY[c]].reshape(m, n).mean(1) for c in COLS]
    return np.stack(cols, 1)


def misses(rows: np.ndarray) -> np.ndarray:
    t = target()
    return np.abs(rows - [t["target"][k] for k in NAMES]) / [t["tol"][k] for k in NAMES]


def score(rows: np.ndarray) -> np.ndarray:
    m = misses(rows)
    return m.max(1) + 0.2 * m.mean(1)


def sweep(pool, sets, stage: str) -> np.ndarray:
    _, n, seed, block = STAGES[stage]
    t0 = time.time()
    rows = np.concatenate(
        pool.map(evaluate, [(sets[i : i + block], n, seed) for i in range(0, len(sets), block)])
    )
    np.save(OUT / f"{stage}_sets.npy", sets)
    np.save(OUT / f"{stage}.npy", rows)
    best = misses(rows).max(1)
    print(
        f"{stage}: {len(sets)} settings, {time.time() - t0:.0f}s, closest worst miss {best.min():.2f} bars,"
        f" fit {int((best <= KEEP_BAR).sum())}",
        flush=True,
    )
    return rows


def main() -> None:
    lo, hi = (np.array(x) for x in zip(*sim.RANGES.values(), strict=True))
    g = np.random.default_rng(41)
    with Pool(WORKERS) as pool:
        sets = lo + (hi - lo) * g.random((STAGES["screen"][0], len(lo)))
        rows = sweep(pool, sets, "screen")
        near = sets[np.argsort(score(rows))[:40]]
        n = STAGES["refine"][0]
        new = np.clip(
            near[g.integers(0, len(near), n)] + g.normal(0, 0.07, (n, len(lo))) * (hi - lo), lo, hi
        )
        rows2 = sweep(pool, new, "refine")
        every, got = np.concatenate([sets, new]), np.concatenate([rows, rows2])
        ids = np.argsort(score(got))[: STAGES["keep"][0]]
        fine = sweep(pool, every[ids], "keep")
    worst = misses(fine).max(1)
    i = int(score(fine).argmin())
    kept = [dict(zip(sim.RANGES, s.tolist(), strict=True)) for s in every[ids][worst <= KEEP_BAR]]
    (OUT / "kept.json").write_text(json.dumps(kept))
    (OUT / "closest.json").write_text(
        json.dumps(dict(zip(sim.RANGES, every[ids][i].tolist(), strict=True)))
    )
    t = target()
    print(
        "kept",
        len(kept),
        "| closest knobs",
        {k: round(float(v), 2) for k, v in zip(sim.RANGES, every[ids][i], strict=True)},
    )
    print("number          real   lab   miss in bars")
    for name, lab, miss in zip(NAMES, fine[i], misses(fine)[i], strict=True):
        print(f"{name:15} {100 * t['target'][name]:5.1f} {100 * lab:5.1f} {miss:6.1f}")
    print("worst miss", round(float(worst[i]), 2))


if __name__ == "__main__":
    main()
