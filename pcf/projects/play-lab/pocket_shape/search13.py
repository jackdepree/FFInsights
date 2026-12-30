"""The last pocket search and the freeze (RULES_FREEZE.md). ``python search13.py screen <w> <ws>``,
``fake``, ``plantfine <w> <ws>``, ``plant``, ``fine <w> <ws>``, ``freeze``, ``holdout``."""

from __future__ import annotations

import json
import sys

import numpy as np
import real
import refit10
import search11 as s
import search12
import shape12
import sim6

_combos12 = search12.combos
NAMES = (*search12.NAMES, "q", "after")
PLAYS, SEED, TOP = 20_000, 14, 60


def combos() -> np.ndarray:
    g = np.random.default_rng(113)
    return np.column_stack([_combos12()[:, : len(NAMES) - 2], g.uniform(0.5, 1.0, s.N), g.uniform(0.0, 1.0, s.N)])


def play(rushers: int, knobs: np.ndarray, n: int, seed: int, q: np.ndarray, **kw) -> dict:
    return sim6.run(rushers, shape12.draws(n, seed), q, dict(zip(NAMES, map(float, knobs), strict=True)), on=shape12.CHANGES, **kw)


s.NAMES, s.combos, s.play = NAMES, combos, play
s.STORE = real.OUT.parent / "play_lab_next" / "search13"
refit10.STAGES = dict(screen=(2_000, 11, 2.6), fine=(PLAYS, SEED, 2.0))


def target() -> np.ndarray:
    t = refit10.target()
    return np.array(t["target"] + t["times"])


def top(want: np.ndarray) -> np.ndarray:
    return np.argsort(s.worst(s.screen_rows(), want), kind="stable")[:TOP]


def survivors(ids: np.ndarray, want: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Ids and rows that pass the two drops, smallest worst miss first."""
    rows = np.array([np.load(s.STORE / f"fine_{i}.npy") for i in ids])
    sacks = np.abs(rows[:, 1] - want[1]) <= 0.015
    per = np.abs(rows[:, 1] / np.maximum(rows[:, 0], 1e-9) - want[1] / want[0]) <= 0.06
    ok = sacks & per & (rows[:, 2] > 0.02)
    order = np.argsort(np.where(ok, s.worst(rows, want), np.inf), kind="stable")[: int(ok.sum())]
    print(f"  of {len(ids)}: sack rate within 1.5: {int(sacks.sum())}, per pressure within 6: {int(per.sum())}, survive: {int(ok.sum())}")
    return ids[order], rows[order]


def plant() -> None:
    first, want = s.first_plant(s.screen_rows()), np.load(s.STORE / "fake.npy")
    kept = survivors(top(want), want)[0][:30]
    print("planted combination", first, "| kept", len(kept), "| it is kept:", first in list(kept))


def freeze() -> None:
    want = target()
    ids, rows = survivors(top(want), want)
    ids, rows = ids[:30], rows[:30]
    if not len(ids):
        print("none left: stop")
        return
    c, w, m = combos()[ids], s.worst(rows), s.misses(rows)
    tol = np.array(refit10.target()["tol"] + refit10.target()["times_tol"])
    mid = int(np.argmin((np.abs(rows - np.median(rows, 0)) / tol).max(1)))
    print("kept", len(ids), "| worst miss, best, middle, last:", np.round([w.min(), np.median(w), w.max()], 2).tolist())
    print("within 2.0 bars on all ten:", int((w <= 2.0).sum()))
    for k, name in enumerate(s.FIT):
        f = 100 if k < 7 else 1
        x = rows[:, k] * f
        print(f"  {name:15} real {want[k] * f:6.2f} | kept low {x.min():6.2f} middle {np.median(x):6.2f} high {x.max():6.2f} | middle miss {np.median(m[:, k]):.1f} bars")
    per = 100 * rows[:, 1] / rows[:, 0]
    print(f"  sacks per pressure real {100 * want[1] / want[0]:.1f} | kept {per.min():.1f} {np.median(per):.1f} {per.max():.1f}")
    for k, name in enumerate(NAMES):
        print(f"  knob {name:5} {c[:, k].min():.3f} {np.median(c[:, k]):.3f} {c[:, k].max():.3f}")
    print("middle version: combination", int(ids[mid]), "| its worst miss", round(float(w[mid]), 2), "|", dict(zip(NAMES, np.round(c[mid], 3).tolist(), strict=True)))
    q = np.array(refit10.target()["throw_q"], np.float32)
    times = []
    for k in c:
        o = play(4, k, 10_000, 12, q)
        times.append(np.median(o["time"][o["pressure"] & ~o["sack"]]))
    print(f"held out, pressured ball-out time: real 3.30 | kept {min(times):.2f} {np.median(times):.2f} {max(times):.2f}")
    out = dict(names=NAMES, ids=ids.tolist(), knobs=c.tolist(), rows=rows.tolist(), target=want.tolist(), middle=int(ids[mid]))
    with open("pocket_1.0.json", "w", newline="\r\n") as f:
        json.dump(out, f)


if __name__ == "__main__":
    what = sys.argv[1]
    if what in ("screen", "fine", "plantfine"):
        if what == "screen":
            ids = np.arange(s.N)
        else:
            ids = top(np.load(s.STORE / "fake.npy") if what == "plantfine" else target())
        s.run("screen" if what == "screen" else "fine", ids[int(sys.argv[2]) :: int(sys.argv[3])])
    elif what == "fake":
        t = refit10.target()
        got = s.ten(play(4, combos()[s.first_plant(s.screen_rows())], PLAYS, 99, np.array(t["throw_q"], np.float32)), t["scramble"])
        np.save(s.STORE / "fake.npy", got)
    else:
        {"plant": plant, "freeze": freeze, "holdout": s.holdout}[what]()
