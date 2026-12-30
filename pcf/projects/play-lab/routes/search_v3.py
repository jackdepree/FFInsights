"""Round three's search (RULES_V3.md): nine knobs, ten switches, thrown plays. ``python search_v3.py``.

A planted setting is searched for first; the real search then reuses the same screen."""

from __future__ import annotations

import json
import time
from multiprocessing import Pool

import numpy as np
import sim
from real import TUNED
from real_v2 import COLS, OUT
from search_v2 import KEEP_BAR, KEY, NAMES

SW = frozenset(
    {"attach", "wait", "hole", "sit", "stay", "face", "spot", "turn", "lane", "settle"}
)
DIR = OUT / "v3"
RANGES = sim.RANGES_V3
# settings, plays, seed, block
STAGES = dict(screen=(1200, 600, 5, 20), refine=(600, 1500, 6, 10), keep=(80, 8000, 7, 2))
PLANT_KEEP, WORKERS = 20, 3
NEAR, MOST = 0.75, 30  # kept: within NEAR bars of the best, at most MOST


def evaluate(args) -> np.ndarray:
    block, n, seed = args
    t = json.loads((OUT / "tune.json").read_text())
    m = len(block)
    dr = sim.draws(n, seed)
    big = {k: np.concatenate([v] * m) for k, v in dr.items()}
    knobs = {name: np.repeat(block[:, i], n) for i, name in enumerate(RANGES)}
    cols = []
    for r in TUNED:
        o = sim.run(r, True, big, t, t["cushion"], knobs, sw=SW)
        mask = sim.thrown(o["gap_release"].reshape(m, n)) & ~o["batted"].reshape(m, n)
        cols += [(o[KEY[c]].reshape(m, n) & mask).sum(1) / mask.sum(1) for c in COLS]
    return np.stack(cols, 1)


def misses(rows: np.ndarray, goal: np.ndarray) -> np.ndarray:
    tol = json.loads((OUT / "tune.json").read_text())["tol"]
    return np.abs(rows - goal) / [tol[k] for k in NAMES]


def score(rows: np.ndarray, goal: np.ndarray) -> np.ndarray:
    m = misses(rows, goal)
    return m.max(1) + 0.2 * m.mean(1)


def sweep(pool, sets: np.ndarray, stage: str, label: str) -> np.ndarray:
    _, n, seed, block = STAGES[stage]
    t0 = time.time()
    rows = np.concatenate(
        pool.map(evaluate, [(sets[i : i + block], n, seed) for i in range(0, len(sets), block)])
    )
    np.save(DIR / f"{label}_{stage}_sets.npy", sets)
    np.save(DIR / f"{label}_{stage}.npy", rows)
    print(f"{label} {stage}: {len(sets)} settings, {time.time() - t0:.0f}s", flush=True)
    return rows


def hunt(pool, goal, sets, rows, lo, hi, label: str, keep: int):
    """Refine around the best of the screen, then re-run the best with many plays."""
    g = np.random.default_rng(41)
    near = sets[np.argsort(score(rows, goal))[:40]]
    n = STAGES["refine"][0]
    new = np.clip(
        near[g.integers(0, len(near), n)] + g.normal(0, 0.07, (n, len(lo))) * (hi - lo), lo, hi
    )
    rows2 = sweep(pool, new, "refine", label)
    every, got = np.concatenate([sets, new]), np.concatenate([rows, rows2])
    ids = np.argsort(score(got, goal))[:keep]
    fine = sweep(pool, every[ids], "keep", label)
    order = np.argsort(score(fine, goal))
    return every[ids][order], fine[order]


def named(x) -> dict:
    return {k: round(float(v), 3) for k, v in zip(RANGES, x, strict=True)}


def report(goal, sets, fine) -> None:
    worst = misses(fine, goal).max(1)
    print("number          goal   lab   miss in bars")
    for name, want, lab, miss in zip(NAMES, goal, fine[0], misses(fine[:1], goal)[0], strict=True):
        print(f"{name:15} {100 * want:5.1f} {100 * lab:5.1f} {miss:6.1f}")
    print("best worst miss", round(float(worst[0]), 2), "| fit", int((worst <= KEEP_BAR).sum()))
    print("best knobs", named(sets[0]))


def main() -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    lo, hi = (np.array(x) for x in zip(*RANGES.values(), strict=True))
    g = np.random.default_rng(40)
    truth = lo + (hi - lo) * (0.15 + 0.7 * np.random.default_rng(99).random(len(lo)))
    with Pool(WORKERS) as pool:
        sets = lo + (hi - lo) * g.random((STAGES["screen"][0], len(lo)))
        rows = sweep(pool, sets, "screen", "all")
        planted = pool.map(evaluate, [(truth[None], 8000, 1234)])[0][0]
        print("\nPLANTED", named(truth))
        ps, pf = hunt(pool, planted, sets, rows, lo, hi, "plant", PLANT_KEEP)
        report(planted, ps, pf)
        print("\nREAL", flush=True)
        t = json.loads((OUT / "tune.json").read_text())
        goal = np.array([t["target"][k] for k in NAMES])
        rs, rf = hunt(pool, goal, sets, rows, lo, hi, "real", STAGES["keep"][0])
    report(goal, rs, rf)
    worst = misses(rf, goal).max(1)
    kept = np.flatnonzero(worst <= worst.min() + NEAR)[:MOST]
    (DIR / "kept.json").write_text(json.dumps([named(rs[i]) for i in kept]))
    (DIR / "best.json").write_text(json.dumps(named(rs[0])))
    diff = 100 * (rf[:, NAMES.index("slant_pbu")] - rf[:, NAMES.index("out_pbu")])
    print(f"\nkept {len(kept)} settings, worst miss {worst[kept].min():.2f} to {worst[kept].max():.2f}")
    print(
        f"slant minus quick out breakups: best {diff[0]:+.1f}, kept median {np.median(diff[kept]):+.1f}"
        f" ({diff[kept].min():+.1f} to {diff[kept].max():+.1f}), real +10.3"
    )
    print("\nknob    kept median   10th to 90th")
    for i, k in enumerate(RANGES):
        v = rs[kept, i]
        print(f"{k:6} {np.median(v):8.2f}      {np.quantile(v, 0.1):.2f} to {np.quantile(v, 0.9):.2f}")
    print("\nnumber          real  kept median  lowest  highest")
    for j, name in enumerate(NAMES):
        v = 100 * rf[kept, j]
        print(f"{name:15} {100 * goal[j]:5.1f} {np.median(v):9.1f} {v.min():9.1f} {v.max():8.1f}")


if __name__ == "__main__":
    main()
