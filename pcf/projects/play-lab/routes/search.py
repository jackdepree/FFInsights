"""Tune the six knobs on the eight man-coverage numbers (RULES.md). ``screen``, ``refine``, ``keep``.

Two processes, saved in parts so a stopped run carries on.
"""

from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool

import numpy as np
import sim
from real import OUT, TUNED

KEEP_BAR = 2.0
ROUNDS = dict(screen=(4000, 600, 41), refine=(2500, 1500, 42))  # settings, plays, seed
PER_BLOCK = 25
NAMES = [f"{r}_{c}" for r in TUNED for c in ("complete", "pick")]


def target() -> dict:
    return json.loads((OUT / "tune.json").read_text())


def evaluate(args) -> np.ndarray:
    """Per setting: the eight tuned numbers."""
    block, n_plays, seed = args
    t = target()
    m = len(block)
    dr = sim.draws(n_plays, seed)
    big = {k: np.concatenate([v] * m) for k, v in dr.items()}
    knobs = {name: np.repeat(block[:, i], n_plays) for i, name in enumerate(sim.RANGES)}
    cols = []
    for r in TUNED:
        o = sim.run(r, True, big, t, t["cushion"], knobs)
        cols += [o[c].reshape(m, n_plays).mean(1) for c in ("complete", "pick")]
    return np.stack(cols, 1)


def misses(rows: np.ndarray) -> np.ndarray:
    t = target()
    goal = np.array([t["target"][k] for k in NAMES])
    tol = np.array([t["tol"][k] for k in NAMES])
    return np.abs(rows - goal) / tol


def score(rows: np.ndarray) -> np.ndarray:
    miss = misses(rows)
    return miss.max(1) + 0.2 * miss.mean(1)


def ranges():
    return (np.array(x) for x in zip(*sim.RANGES.values(), strict=True))


def settings(stage: str) -> np.ndarray:
    n, _, seed = ROUNDS[stage]
    lo, hi = ranges()
    g = np.random.default_rng(seed)
    if stage == "screen":
        return lo + (hi - lo) * g.random((n, len(lo)))
    sets, rows = np.load(OUT / "screen_sets.npy"), np.load(OUT / "screen.npy")
    near = sets[np.argsort(score(rows))[:120]]
    new = near[g.integers(0, len(near), n)] + g.normal(0, 0.07, (n, len(lo))) * (hi - lo)
    return np.clip(new, lo, hi)


def sweep(sets, n_plays, seed, per_block, tag) -> np.ndarray:
    store = OUT / f"parts_{tag}"
    store.mkdir(exist_ok=True, parents=True)
    blocks = [(sets[i : i + per_block], n_plays, seed) for i in range(0, len(sets), per_block)]
    todo = [i for i in range(len(blocks)) if not (store / f"{i}.npy").exists()]
    print(tag, "parts to run", len(todo), "of", len(blocks), flush=True)
    t0 = time.time()
    with Pool(2) as pool:
        for done, (i, rows) in enumerate(
            zip(todo, pool.imap(evaluate, [blocks[i] for i in todo]), strict=True), 1
        ):
            np.save(store / f"{i}.npy", rows)
            if done % max(1, len(todo) // 10) == 0:
                print(tag, done, "of", len(todo), f"{time.time() - t0:.0f}s", flush=True)
    return np.concatenate([np.load(store / f"{i}.npy") for i in range(len(blocks))])


def report(rows, sets) -> None:
    miss = misses(rows)
    w = miss.max(1)
    i = w.argmin()
    print("tried", len(rows), "| fit", int((w <= KEEP_BAR).sum()), "| closest worst miss", w[i].round(2))
    print(" knobs", dict(zip(sim.RANGES, sets[i].round(3).tolist(), strict=True)))
    print(" numbers", dict(zip(NAMES, (100 * rows[i]).round(1).tolist(), strict=True)), flush=True)


def search(stage: str) -> None:
    if stage in ROUNDS:
        sets = settings(stage)
        _, n_plays, _ = ROUNDS[stage]
        rows = sweep(sets, n_plays, 5 if stage == "screen" else 6, PER_BLOCK, stage)
        np.save(OUT / f"{stage}_sets.npy", sets)
        np.save(OUT / f"{stage}.npy", rows)
        report(rows, sets)
        return
    sets = np.concatenate([np.load(OUT / f"{a}_sets.npy") for a in ROUNDS])
    rows = np.concatenate([np.load(OUT / f"{a}.npy") for a in ROUNDS])
    ids = np.argsort(score(rows))[:300]
    fine = sweep(sets[ids], 10000, 7, 2, "keep")
    report(fine, sets[ids])
    fit = misses(fine).max(1) <= KEEP_BAR
    kept = [dict(zip(sim.RANGES, s.tolist(), strict=True)) for s in sets[ids][fit]]
    (OUT / "kept.json").write_text(json.dumps(kept))
    np.save(OUT / "keep_rows.npy", fine)
    np.save(OUT / "keep_sets.npy", sets[ids])
    print("kept", len(kept))


if __name__ == "__main__":
    search(sys.argv[1])
