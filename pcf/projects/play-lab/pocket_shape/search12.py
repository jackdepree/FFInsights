"""Version 1.9's search (RULES_SHAPE12.md): 1.0's 1,000 combinations with the quarterback's choice
on and two more knobs. Same stages as ``search11.py``, plus ``blocker``."""

from __future__ import annotations

import sys

import numpy as np
import real
import refit10
import search11 as s
import shape12
import sim6

_combos11 = s.combos
NAMES = (*s.NAMES, "hot", "bail")


def combos() -> np.ndarray:
    g = np.random.default_rng(112)
    return np.column_stack([_combos11()[:, :len(NAMES) - 2], g.uniform(0.1, 0.8, s.N), g.uniform(1.0, 3.5, s.N)])


def play(rushers: int, knobs: np.ndarray, n: int, seed: int, q: np.ndarray, **kw) -> dict:
    return sim6.run(rushers, shape12.draws(n, seed), q, dict(zip(NAMES, map(float, knobs), strict=True)), on=shape12.CHANGES, **kw)


s.NAMES, s.combos, s.play = NAMES, combos, play
s.STORE = real.OUT.parent / "play_lab_next" / "search12"


def blocker() -> None:
    """Sacks per pressure, which numbers stop it, and the held-out pressured ball-out time."""
    rows, c, t = s.screen_rows(), combos(), refit10.target()
    m, w = s.misses(rows), s.worst(rows)
    ix = {n: k for k, n in enumerate(s.FIT)}
    mid = (m[:, [ix["2.5-3"], ix["3-4"]]] <= 2.6).all(1)
    both = (m[:, [ix["pressure"], ix["sack"]]] <= 2.6).all(1)
    conv = rows[:, 1] / np.maximum(rows[:, 0], 1e-9)
    print("best worst miss", round(float(w.min()), 2), "| within 3 bars", int((w <= 3).sum()), "| within 4", int((w <= 4).sum()))
    print(f"both middle windows within 2.6: {int(mid.sum())} | sacks per pressure, middle {100 * np.median(conv[mid]):.0f}% (1.0: 53%, real 26%)")
    print(f"pressure and sack within 2.6: {int(both.sum())} | their 2.5-3: {100 * np.median(rows[both, ix['2.5-3']]):.1f}, 3-4: {100 * np.median(rows[both, ix['3-4']]):.1f}")
    b = int(np.argmin(w))
    s.show(b, rows[b], c[b], m[b])
    kept = None
    try:
        import json

        kept = json.loads(open("pocket_1.0.json").read())["ids"]
    except FileNotFoundError:
        pass
    q = np.array(t["throw_q"], np.float32)
    for name, ids in (("kept", kept), ("closest", [b])):
        if ids is None:
            continue
        times, shares = [], []
        for i in ids:
            o = play(4, c[i], 10_000, 12, q)
            p = o["pressure"] & ~o["sack"]
            times.append(np.median(o["time"][p]))
            n = o["pressure"].sum()
            shares.append([o["sack"].sum() / n] + [((o["choice"] == k) & o["pressure"]).sum() / n for k in (-1, 0, 1, 2, 3)])
        print(f"{name}: pressured ball-out time {np.median(times):.2f} s (real 3.3, held out)")
        sh = np.median(shares, 0)
        print(f"  of pressured plays: sacked {100 * sh[0]:.0f}% | no choice {100 * sh[1]:.0f}, throws early {100 * sh[2]:.0f}, steps {100 * sh[3]:.0f}, bails {100 * sh[4]:.0f}, holds {100 * sh[5]:.0f}")


if __name__ == "__main__":
    what = sys.argv[1]
    if what in ("screen", "fine", "plantfine"):
        ids = np.arange(s.N) if what == "screen" else s.best80(np.load(s.STORE / "fake.npy") if what == "plantfine" else None)
        s.run("screen" if what == "screen" else "fine", ids[int(sys.argv[2]) :: int(sys.argv[3])])
    elif what == "blocker":
        blocker()
    else:
        {"fake": s.fake, "plant": s.plant, "report": s.report, "holdout": s.holdout}[what]()
