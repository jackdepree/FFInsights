"""Pocket 1.0's search (RULES_SHAPE11.md): 1,000 combinations of the 1.2 search's settings with
new ``late``, ``psf`` and ``bust``. ``python search11.py screen <worker> <workers>``, then
``fake``, ``plantfine <worker> <workers>``,
``plant``, ``fine <worker> <workers>`` and ``report``. Each combination is saved as it
finishes, so a stopped run carries on. ``holdout`` plays the kept ones with five rushers."""

from __future__ import annotations

import json
import sys

import numpy as np
import polars as pl
import real
import refit10
import search3
import shape11
import sim3
import sim6

N = 1000
NAMES = ("lw", "v0", "R", "lr", "k", "d", "ps", "bust", "snap", "late", "psf")
STORE = real.OUT.parent / "play_lab_next" / "search11"
FIT = ("pressure", "sack", "under 2 s", "2-2.5", "2.5-3", "3-4", "4+", "sack time 10th", "50th", "90th")
PLANT = 99


def combos() -> np.ndarray:
    base = np.load(real.OUT / "keep3_sets.npy")
    g = np.random.default_rng(111)
    c = np.empty((N, len(NAMES)))
    c[:, :9] = base[np.arange(N) % len(base)]
    c[:, 9] = np.exp(g.uniform(np.log(0.01), np.log(0.4), N))
    c[:, 10] = g.uniform(0.4, 0.95, N)
    c[:, 7] = g.uniform(0.02, 0.35, N)
    return c


def play(rushers: int, knobs: np.ndarray, n: int, seed: int, q: np.ndarray, **kw) -> dict:
    return sim6.run(rushers, shape11.draws(n, seed), q, dict(zip(NAMES, map(float, knobs), strict=True)), on=shape11.CHANGES, **kw)


def ten(o: dict, scramble: list) -> np.ndarray:
    seven = sim3.summary(o, (1, len(o["sack"])), scramble)[0, :7]
    times = np.percentile(o["time"][o["sack"]], (10, 50, 90)) if o["sack"].any() else [99.0] * 3
    return np.concatenate([seven, times])


def run(stage: str, ids: np.ndarray) -> None:
    STORE.mkdir(parents=True, exist_ok=True)
    n, seed, _ = refit10.STAGES[stage]
    t, c = refit10.target(), combos()
    q = np.array(t["throw_q"], np.float32)
    for i in ids:
        path = STORE / f"{stage}_{i}.npy"
        if not path.exists():
            np.save(path, ten(play(4, c[i], n, seed, q), t["scramble"]))


def screen_rows() -> np.ndarray:
    return np.array([np.load(STORE / f"screen_{i}.npy") for i in range(N)])


def misses(rows: np.ndarray, want: np.ndarray | None = None) -> np.ndarray:
    t = refit10.target()
    want = np.array(t["target"] + t["times"]) if want is None else want
    return np.abs(rows - want) / np.array(t["tol"] + t["times_tol"])


def worst(rows: np.ndarray, want: np.ndarray | None = None) -> np.ndarray:
    return np.where(rows[:, 2] > 0.02, misses(rows, want).max(1), np.inf)


def best80(want: np.ndarray | None = None) -> np.ndarray:
    w = worst(screen_rows(), want)
    order = np.argsort(w, kind="stable")[:80]
    return order[w[order] <= 2.6]


def keep(ids: np.ndarray, rows: np.ndarray, want: np.ndarray | None = None) -> np.ndarray:
    """RULES_SHAPE11: within 2.0 bars and within 0.5 of the best; over 30, the 30 lowest."""
    w = worst(rows, want)
    ok = w <= min(2.0, w.min() + 0.5)
    return ids[ok][np.argsort(w[ok], kind="stable")][:30]


def first_plant(rows: np.ndarray) -> int:
    ok = (rows[:, 1] > 0.06) & (rows[:, 1] < 0.10) & (rows[:, 0] > 0.24) & (rows[:, 0] < 0.34)
    return int(np.flatnonzero(ok)[0])


def fake() -> None:
    t = refit10.target()
    first = first_plant(screen_rows())
    got = ten(play(4, combos()[first], 10_000, PLANT, np.array(t["throw_q"], np.float32)), t["scramble"])
    np.save(STORE / "fake.npy", got)


def plant() -> None:
    first, want = first_plant(screen_rows()), np.load(STORE / "fake.npy")
    ids = best80(want)
    fine = np.array([np.load(STORE / f"fine_{i}.npy") for i in ids])
    kept = keep(ids, fine, want) if len(ids) else []
    print("planted combination", first, "| kept", len(kept), "| it is kept:", first in list(kept))
    print("its knobs", dict(zip(NAMES, np.round(combos()[first], 3).tolist(), strict=True)))
    print("the fake numbers", np.round(want, 3).tolist())


def report() -> None:
    rows, c, t = screen_rows(), combos(), refit10.target()
    w, miss = worst(rows), misses(rows)
    print(f"screen: {N} run, {int((w <= 2.6).sum())} within 2.6 bars on all ten")
    print("  within 2.6, per number:", dict(zip(FIT, (miss <= 2.6).sum(0).tolist(), strict=True)))
    ids = best80()
    if not len(ids):
        drop = [int(((np.delete(miss, k, 1) <= 2.6).all(1) & (rows[:, 2] > 0.02)).sum()) for k in range(10)]
        print("  would pass the screen with that one number dropped:", dict(zip(FIT, drop, strict=True)))
        b = int(np.argmin(w))
        show(b, rows[b], c[b], miss[b])
        return
    fine = np.array([np.load(STORE / f"fine_{i}.npy") for i in ids])
    fw, fm = worst(fine), misses(fine)
    print(f"fine: {len(ids)} run, {int((fw <= 2.0).sum())} within 2.0 bars on all ten")
    print("  within 2.0, per number:", dict(zip(FIT, (fm <= 2.0).sum(0).tolist(), strict=True)))
    drop = [int(((np.delete(fm, k, 1) <= 2.0).all(1) & (fine[:, 2] > 0.02)).sum()) for k in range(10)]
    print("  would pass with that one number dropped:", dict(zip(FIT, drop, strict=True)))
    b = int(np.argmin(fw))
    show(int(ids[b]), fine[b], c[ids[b]], fm[b])
    kept = keep(ids, fine)
    print("kept:", len(kept))
    if len(kept):
        at = np.searchsorted(np.sort(ids), kept)
        rk = fine[np.argsort(ids)][at]
        for name, lo, mid, hi in zip(FIT, rk.min(0), np.median(rk, 0), rk.max(0), strict=True):
            print(f"  {name:15} {lo:.3f} {mid:.3f} {hi:.3f}")
        for name, lo, mid, hi in zip(NAMES, c[kept].min(0), np.median(c[kept], 0), c[kept].max(0), strict=True):
            print(f"  knob {name:5} {lo:.3f} {mid:.3f} {hi:.3f}")
        out = dict(names=NAMES, ids=kept.tolist(), knobs=c[kept].tolist(), rows=rk.tolist(), target=t["target"] + t["times"])
        with open("pocket_1.0.json", "w", newline="\r\n") as f:
            json.dump(out, f)


def show(i: int, row: np.ndarray, knobs: np.ndarray, miss: np.ndarray) -> None:
    print("  nearest, combination", i, dict(zip(NAMES, np.round(knobs, 3).tolist(), strict=True)))
    print("  its seven:", np.round(100 * row[:7], 1).tolist(), "| sack times:", np.round(row[7:], 2).tolist())
    print("  its misses in bars:", dict(zip(FIT, np.round(miss, 1).tolist(), strict=True)))


def holdout() -> None:
    """The two numbers never used to choose: five-rusher pressure and sack rate."""
    behind = pl.col("throw") & (pl.col("air") < 0).fill_null(False)
    frames = {s: real.dropbacks(s).filter((pl.col("rushers") == 5) & ~behind) for s in real.MAIN}
    five = search3.four_man(frames)
    out = json.loads(open("pocket_1.0.json").read())
    q = np.array(five["throw_q"], np.float32)
    got = np.array([ten(play(5, k, 10_000, 13, q), five["scramble"])[:2] for k in np.array(out["knobs"])])
    for j, name in enumerate(("pressure", "sack")):
        print(f"five rushers {name}: real {100 * five['target'][j]:.1f} | kept, low, middle, high",
              np.round(100 * np.array([got[:, j].min(), np.median(got[:, j]), got[:, j].max()]), 1).tolist())


if __name__ == "__main__":
    what = sys.argv[1]
    if what in ("screen", "fine", "plantfine"):
        if what == "screen":
            ids = np.arange(N)
        else:
            ids = best80(np.load(STORE / "fake.npy") if what == "plantfine" else None)
        run("screen" if what == "screen" else "fine", ids[int(sys.argv[2]) :: int(sys.argv[3])])
    else:
        {"fake": fake, "plant": plant, "report": report, "holdout": holdout}[what]()
