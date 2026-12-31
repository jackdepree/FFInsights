"""RULES_REFIT.md: which of the 400 settings the 1.2 search re-ran fit the fit's seven four-man
numbers under 1.6. ``python refit.py screen|fine <worker> <workers>``, then ``report``.
Each setting is saved as it finishes, so a stopped run carries on."""

from __future__ import annotations

import json
import sys

import numpy as np
import real
import shape2
import shape8
import sim3
import sim6

NAMES = ("lw", "v0", "R", "lr", "k", "d", "ps", "bust", "snap")
STORE = real.OUT.parent / "play_lab_next" / "refit"
STAGES = dict(screen=(2_000, 11, 2.6), fine=(10_000, 12, 2.0))


def target() -> dict:
    return json.loads((real.OUT / "tune3.json").read_text())


def passing(stage: str, ids: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rows (ten: seven numbers, then sack-time 10th, 50th, 90th) and the worst of seven misses."""
    t = target()
    rows = np.array([np.load(STORE / f"{stage}_{i}.npy") for i in ids])
    miss = np.abs(rows[:, :7] - np.array(t["target"])) / np.array(t["tol"])
    worst = np.where(rows[:, 2] > 0.02, miss.max(1), np.inf)
    return rows, worst


def todo(stage: str) -> np.ndarray:
    n = len(np.load(real.OUT / "keep3_sets.npy"))
    if stage == "screen":
        return np.arange(n)
    _, worst = passing("screen", np.arange(n))
    return np.flatnonzero(worst <= STAGES["screen"][2])


def run(stage: str, worker: int, workers: int) -> None:
    STORE.mkdir(parents=True, exist_ok=True)
    n_plays, seed, _ = STAGES[stage]
    sets = np.load(real.OUT / "keep3_sets.npy")
    t = target()
    q = np.array(t["throw_q"], np.float32)
    dr = dict(sim3.draws(n_plays, seed), **shape2.draws(n_plays, seed))
    for i in todo(stage)[worker::workers]:
        path = STORE / f"{stage}_{i}.npy"
        if path.exists():
            continue
        knobs = {k: float(v) for k, v in zip(NAMES, sets[i], strict=True)}
        o = sim6.run(4, dr, q, knobs, on=shape8.CHANGES)
        seven = sim3.summary(o, (1, n_plays), t["scramble"])[0, :7]
        times = np.percentile(o["time"][o["sack"]], (10, 50, 90)) if o["sack"].any() else [99.0] * 3
        np.save(path, np.concatenate([seven, times]))


def report() -> None:
    t = target()
    sets = np.load(real.OUT / "keep3_sets.npy")
    for stage in STAGES:
        ids = todo(stage)
        if not len(ids):
            print(f"{stage}: no settings to run")
            continue
        rows, worst = passing(stage, ids)
        bar = STAGES[stage][2]
        print(f"{stage}: {len(ids)} run, {int((worst <= bar).sum())} within {bar} bars on all seven")
        miss = np.abs(rows[:, :7] - np.array(t["target"])) / np.array(t["tol"])
        print("  settings within the bar, per number:", (miss <= bar).sum(0).tolist(), "| quick above 2%:", int((rows[:, 2] > 0.02).sum()))
        b = int(np.argmin(np.where(rows[:, 2] > 0.02, miss.max(1), np.inf)))
        print("  nearest:", {k: round(float(v), 3) for k, v in zip(NAMES, sets[ids[b]], strict=True)})
        print("  its seven:", np.round(100 * rows[b, :7], 1).tolist(), "| misses in bars:", np.round(miss[b], 1).tolist())
        print("  its sack times 10/50/90:", np.round(rows[b, 7:], 2).tolist(), "| target:", t["times"])


if __name__ == "__main__":
    if sys.argv[1] == "report":
        report()
    else:
        run(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
