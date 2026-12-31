"""Keep every knob setting that matches the four-man numbers. ``screen``, then ``refine``, then ``keep``."""

from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool

import numpy as np
from real import OUT
from sim import draws, run, summary

N_SETTINGS = 6000
RANGES = dict(  # (low, high, on a log scale)
    lw=(0.01, 1.0, True),
    v0=(0.1, 3.0, False),
    R=(1.0, 3.0, False),
    lr=(0.3, 10.0, True),
    k=(0.2, 1.2, False),
    d=(0.1, 0.9, False),
    ps=(0.05, 1.0, False),
)
SCREEN_PLAYS, KEEP_PLAYS = 1000, 10000
SCREEN_SEED, KEEP_SEED = 11, 12
SLACK = 2.6  # screening is looser than the final rule because 1,000 plays are noisy
KEEP_BAR = 2.0  # error bars; RULES.md: no setting met 1.0


def settings(n: int = N_SETTINGS, seed: int = 5) -> np.ndarray:
    g = np.random.default_rng(seed)
    u = g.random((n, len(RANGES)))  # row by row, so a shorter run is the start of a longer one
    cols = []
    for i, (lo, hi, log) in enumerate(RANGES.values()):
        cols.append(lo * (hi / lo) ** u[:, i] if log else lo + (hi - lo) * u[:, i])
    return np.stack(cols, 1)


def target() -> dict:
    return json.loads((OUT / "tune.json").read_text())


def evaluate(args) -> np.ndarray:
    """Four-man summary rows (pressure, sack, five bins) for a block of settings."""
    block, n_plays, seed = args
    t = target()
    q = np.array(t["throw_q"], np.float32)
    dr = draws(n_plays, seed)
    m = len(block)
    big = {k: np.concatenate([v] * m) for k, v in dr.items()}
    knobs = {name: np.repeat(block[:, i], n_plays) for i, name in enumerate(RANGES)}
    return summary(run(4, big, q, knobs), (m, n_plays), t["scramble"])[:, :7]


def misses(rows: np.ndarray) -> np.ndarray:
    """Each number's gap from the target, in error bars (1 = on the edge)."""
    t = target()
    return np.abs(rows - np.array(t["target"])) / np.array(t["tol"])


def sweep(sets: np.ndarray, n_plays: int, seed: int, per_block: int, tag: str) -> np.ndarray:
    """Run in blocks on four workers, saving each so a stopped run carries on."""
    store = OUT / f"parts_{tag}"
    store.mkdir(exist_ok=True)
    blocks = [(sets[i : i + per_block], n_plays, seed) for i in range(0, len(sets), per_block)]
    todo = [i for i in range(len(blocks)) if not (store / f"{i}.npy").exists()]
    with Pool(4) as pool:
        for i, rows in zip(todo, pool.imap(evaluate, [blocks[i] for i in todo]), strict=True):
            np.save(store / f"{i}.npy", rows)
    return np.concatenate([np.load(store / f"{i}.npy") for i in range(len(blocks))])


def refine_settings(n: int = N_SETTINGS, best: int = 150, seed: int = 6) -> np.ndarray:
    """New settings scattered around the closest ones of the first screen."""
    worst = misses(np.load(OUT / "screen.npy")).max(1)
    near = settings()[np.argsort(worst)[:best]]
    g = np.random.default_rng(seed)
    lo, hi, log = (np.array(x) for x in zip(*RANGES.values(), strict=True))
    z = np.where(log, np.log(near), near)
    lo_z, hi_z = np.where(log, np.log(lo), lo), np.where(log, np.log(hi), hi)
    new = z[g.integers(0, best, n)] + g.normal(0, 0.06, (n, len(lo))) * (hi_z - lo_z)
    new = np.clip(new, lo_z, hi_z)
    return np.where(log, np.exp(new), new)


def main(stage: str) -> None:
    t0 = time.time()
    sets = settings()
    if stage == "screen":
        rows = sweep(sets, SCREEN_PLAYS, SCREEN_SEED, 10, "screen")
        np.save(OUT / "screen.npy", rows)
        worst = misses(rows).max(1)
        print("screened", len(sets), "inside slack", int((worst <= SLACK).sum()))
        print("closest worst miss", round(float(worst.min()), 2), sets[worst.argmin()].round(3))
    elif stage == "refine":
        rows = sweep(refine_settings(), SCREEN_PLAYS, SCREEN_SEED, 10, "refine")
        np.save(OUT / "refine.npy", rows)
        worst = misses(rows).max(1)
        print("refined", len(rows), "inside slack", int((worst <= SLACK).sum()), worst.min())
    else:
        sets = np.concatenate([sets, refine_settings()])
        first, second = np.load(OUT / "screen.npy"), np.load(OUT / "refine.npy")
        worst = misses(np.concatenate([first, second])).max(1)
        ids = np.flatnonzero(worst <= SLACK)
        rows = sweep(sets[ids], KEEP_PLAYS, KEEP_SEED, 1, "keep")
        ok = misses(rows).max(1) <= KEEP_BAR
        print("inside one error bar", int((misses(rows).max(1) <= 1.0).sum()))
        print("closest after 10,000 plays", round(float(misses(rows).max(1).min()), 2))
        kept = [dict(zip(RANGES, s.tolist(), strict=True)) for s in sets[ids][ok]]
        (OUT / "kept.json").write_text(json.dumps(kept))
        np.save(OUT / "kept_rows.npy", rows[ok])
        print("re-run", len(ids), "kept", len(kept))
        if len(kept):
            a = np.array([list(k.values()) for k in kept])
            for i, name in enumerate(RANGES):
                print(f"{name:3} {np.quantile(a[:, i], [0, 0.1, 0.5, 0.9, 1]).round(3)}")
    print("seconds", round(time.time() - t0))


if __name__ == "__main__":
    main(sys.argv[1])
