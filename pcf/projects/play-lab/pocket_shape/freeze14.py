"""The second freeze run (RULES_FREEZE.md): 1.9's 60 closest and the nine of 1.0-first, on a
fresh seed. ``python freeze14.py run <w> <ws>``, ``freeze``."""

from __future__ import annotations

import json
import sys

import numpy as np
import real
import refit10
import search11 as s
import search13 as f

SEED, PLAYS, KEEP = 15, 20_000, 30
STORE = real.OUT.parent / "play_lab_next" / "freeze14"
Q = np.array(refit10.target()["throw_q"], np.float32)
SCRAMBLE = refit10.target()["scramble"]


def screen19() -> np.ndarray:
    return np.array([np.load(STORE.parent / "search12" / f"screen_{i}.npy") for i in range(s.N)])


def pool() -> tuple[list[str], np.ndarray]:
    ids = np.argsort(s.worst(screen19(), f.target()), kind="stable")[:60]
    old = f._combos12()[:, : len(f.NAMES) - 2]
    knobs = [np.r_[old[i], 0.5, 0.0] for i in ids]
    first = json.loads(open("pocket_1.0-first.json").read())
    names = [f"1.9:{i}" for i in ids] + [f"first:{i}" for i in first["ids"]]
    return names, np.array(knobs + first["knobs"])


def rows_of(knobs: np.ndarray, name: str) -> np.ndarray:
    path = STORE / f"{name.replace(':', '_')}.npy"
    if not path.exists():
        r = s.ten(f.play(4, knobs, PLAYS, SEED, Q), SCRAMBLE)
        np.save(path, r)
    return np.load(path)


def survivors(rows: np.ndarray, want: np.ndarray) -> np.ndarray:
    """Places in the pool that pass the two drops, smallest worst miss first."""
    per = rows[:, 1] / np.maximum(rows[:, 0], 1e-9)
    sacks = np.abs(rows[:, 1] - want[1]) <= 0.015
    pers = np.abs(per - want[1] / want[0]) <= 0.06
    ok = sacks & pers & (rows[:, 2] > 0.02)
    print(f"  of {len(rows)}: sack rate within 1.5: {int(sacks.sum())}, per pressure within 6: {int(pers.sum())}, survive: {int(ok.sum())}")
    return np.argsort(np.where(ok, s.worst(rows, want), np.inf), kind="stable")[: int(ok.sum())][:KEEP]


def freeze() -> None:
    names, knobs = pool()
    rows = np.array([rows_of(k, n) for k, n in zip(knobs, names, strict=True)])
    want = f.target()
    screen = screen19()
    ok = (np.abs(screen[:, 1] - 0.08) <= 0.02) & (np.abs(screen[:, 0] - 0.29) <= 0.05) & (screen[:, 2] > 0.02)
    plant = next(n for n, name in enumerate(names) if name.startswith("1.9:") and ok[int(name[4:])])
    fake = s.ten(f.play(4, knobs[plant], PLAYS, 99, Q), SCRAMBLE)
    print("planted", names[plant])
    got = list(survivors(rows, fake))
    print("  it is kept:", plant in got, "| its place", got.index(plant) + 1 if plant in got else "-")

    print("the real target")
    kept = survivors(rows, want)
    ids, c, rows = [names[n] for n in kept], knobs[kept], rows[kept]
    w, m = s.worst(rows), s.misses(rows)
    tol = np.array(refit10.target()["tol"] + refit10.target()["times_tol"])
    mid = int(np.argmin((np.abs(rows - np.median(rows, 0)) / tol).max(1)))
    print("kept", len(ids), "| from 1.0-first:", sum(i.startswith("first") for i in ids), "| worst miss, best, middle, last:", np.round([w.min(), np.median(w), w.max()], 2).tolist())
    print("within 2.0 bars on all ten:", int((w <= 2.0).sum()), "| kept:", " ".join(ids))
    for k, name in enumerate(s.FIT):
        by = 100 if k < 7 else 1
        x = rows[:, k] * by
        print(f"  {name:15} real {want[k] * by:6.2f} | kept low {x.min():6.2f} middle {np.median(x):6.2f} high {x.max():6.2f} | middle miss {np.median(m[:, k]):.1f} bars")
    per = 100 * rows[:, 1] / rows[:, 0]
    print(f"  sacks per pressure real {100 * want[1] / want[0]:.1f} | kept {per.min():.1f} {np.median(per):.1f} {per.max():.1f}")
    r = rows[mid]
    print("middle version:", ids[mid], "| worst miss", round(float(w[mid]), 2), "| seven", np.round(100 * r[:7], 1).tolist(), "| times", np.round(r[7:], 2).tolist(), "|", dict(zip(f.NAMES, np.round(c[mid], 3).tolist(), strict=True)))
    times, free = [], []
    for k in c:
        o = f.play(4, k, 10_000, 12, Q)
        times.append(np.median(o["time"][o["pressure"] & ~o["sack"]]))
        free.append(o["loose0"][:, :4].any(1).mean())
    print(f"held out, pressured ball-out time: real 3.30 | kept {min(times):.2f} {np.median(times):.2f} {max(times):.2f} | middle {times[mid]:.2f}")
    print(f"plays with a free rusher: kept {100 * min(free):.0f} {100 * np.median(free):.0f} {100 * max(free):.0f}% | middle {100 * free[mid]:.0f}%")
    out = dict(names=f.NAMES, ids=ids, knobs=c.tolist(), rows=rows.tolist(), target=want.tolist(), middle=ids[mid])
    with open("pocket_1.0.json", "w", newline="\r\n") as h:
        json.dump(out, h)


if __name__ == "__main__":
    s.NAMES, s.play = f.NAMES, f.play
    STORE.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "run":
        names, knobs = pool()
        for n in range(int(sys.argv[2]), len(names), int(sys.argv[3])):
            rows_of(knobs[n], names[n])
    else:
        freeze()
        s.holdout()
