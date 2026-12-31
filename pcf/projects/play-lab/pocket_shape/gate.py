"""The picture gate (RULES_SHAPE.md): where blocked edge rushers are, with the throw held back.

``python gate.py`` measures after each change; ``python gate.py last`` only with all five.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import shape
import sim3
import sim5
from real import OUT

PLAYS = 1500
TIMES = (1.5, 2.5, 3.5)
LINES = {"depth": (4.5, 8.5), "width": (3.3, 6.0), "dist": (2.5, 5.5), "behind": (0.25, 0.60)}


def settings() -> list[dict]:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    return [{k: v for k, v in s.items() if k in ("bust", "R", "d")} for s in kept[::20]][:10]


def measure(on: tuple) -> dict:
    q = np.array([8.0], np.float32)
    dr = dict(sim3.draws(PLAYS, 3), **shape.draws5(PLAYS, 3))
    res = {}
    for knobs in settings():
        o = sim5.run(4, dr, q, {**knobs, "lr": 1e-6, "ps": 0.0}, on=on, record=True)
        f = o["frames"]
        t = np.array([x["t"] for x in f])
        r = np.stack([x["r"] for x in f])
        qb = np.stack([x["q"] for x in f])
        free = np.stack([x["free"] for x in f])
        edge = (o["kind"] == 0) & (np.arange(6) < 4)
        blocked = edge[None] & ~o["loose0"]
        for at in TIMES:
            i = int(np.searchsorted(t, at - 1e-6))
            p = r[i][blocked]
            d = np.linalg.norm(r[i] - qb[i][:, None], axis=-1)[blocked]
            for name, v in (("depth", -p[:, 1]), ("width", np.abs(p[:, 0])), ("dist", d)):
                res.setdefault(f"{name} {at}", []).append(np.median(v))
        upto = t <= 4.0
        behind = (r[upto, ..., 1] <= qb[upto][:, :, None, 1]).any(0)
        res.setdefault("behind", []).append(behind[blocked].mean())
        inner = (o["kind"] == 1) & (np.arange(6) < 4)
        inside = inner[None] & ~o["loose0"]
        res.setdefault("inner beaten", []).append(free[upto].any(0)[inside].mean())
    return {k: (float(np.median(v)), float(min(v)), float(max(v))) for k, v in res.items()}


def show(label: str, m: dict) -> None:
    cells = " | ".join(
        f"{at}s depth {m[f'depth {at}'][0]:4.1f} width {m[f'width {at}'][0]:3.1f} from QB {m[f'dist {at}'][0]:4.1f}"
        for at in TIMES
    )
    print(f"{label:22} {cells} | behind {100 * m['behind'][0]:3.0f}% | inside man beaten {100 * m['inner beaten'][0]:3.0f}%")


def gate(m: dict) -> None:
    got = dict(depth=m["depth 2.5"], width=m["width 2.5"], dist=m["dist 2.5"], behind=m["behind"])
    ok = 0
    for name, (lo, hi) in LINES.items():
        mid, low, high = got[name]
        inside = lo <= mid <= hi
        ok += inside
        print(f"  {name:6} {mid:5.2f} (settings {low:.2f} to {high:.2f}) must be {lo} to {hi}: {'pass' if inside else 'FAIL'}")
    print("GATE", "PASSES" if ok == len(LINES) else f"FAILS ({ok} of {len(LINES)})")


def main() -> None:
    steps = [()] + [shape.CHANGES[: i + 1] for i in range(len(shape.CHANGES))]
    for on in steps[-1:] if "last" in sys.argv else steps:
        m = measure(on)
        show(f"+ {on[-1]}" if on else "1.2 as it was", m)
    gate(m)


if __name__ == "__main__":
    main()
