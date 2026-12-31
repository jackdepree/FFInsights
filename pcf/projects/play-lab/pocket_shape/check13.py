"""Two checks added after the freeze (RULES_FREEZE.md); neither changes the frozen set.
``python check13.py plant`` and ``python check13.py old``."""

from __future__ import annotations

import sys

import numpy as np
import real
import refit10
import search12
import search13 as f
import search11 as s

Q = np.array(refit10.target()["throw_q"], np.float32)
SCRAMBLE = refit10.target()["scramble"]


def plant() -> None:
    screen = s.screen_rows()
    ok = (np.abs(screen[:, 1] - 0.08) <= 0.02) & (np.abs(screen[:, 0] - 0.29) <= 0.05) & (screen[:, 2] > 0.02)
    first = int(np.flatnonzero(ok)[0])
    want = s.ten(f.play(4, f.combos()[first], f.PLAYS, 99, Q), SCRAMBLE)
    ids = f.top(want)
    s.run("fine", ids)
    kept = f.survivors(ids, want)[0][:30]
    print("second planted combination", first, "| kept", len(kept), "| it is kept:", first in list(kept), "| its place", list(kept).index(first) + 1 if first in list(kept) else "-")


def old() -> None:
    want = f.target()
    screen = np.array([np.load(s.STORE.parent / "search12" / f"screen_{i}.npy") for i in range(s.N)])
    combos = f._combos12()
    for i in np.argsort(s.worst(screen, want), kind="stable")[:10]:
        knobs = np.r_[combos[i][: len(f.NAMES) - 2], 0.5, 0.0]
        r = s.ten(f.play(4, knobs, f.PLAYS, f.SEED, Q), SCRAMBLE)
        per = r[1] / r[0]
        drops = abs(r[1] - want[1]) <= 0.015 and abs(per - want[1] / want[0]) <= 0.06 and r[2] > 0.02
        print(
            f"1.9 combination {i:3d} | worst miss {s.worst(r[None], want)[0]:4.2f} | passes the drops: {bool(drops)}"
            f" | pressure {100 * r[0]:.1f} sack {100 * r[1]:.1f} per {100 * per:.0f}% | by time {np.round(100 * r[2:7], 1).tolist()}"
            f" | sack times {np.round(r[7:], 2).tolist()}",
            flush=True,
        )


if __name__ == "__main__":
    {"plant": plant, "old": old}[sys.argv[1]]()
