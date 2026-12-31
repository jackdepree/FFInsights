"""The space between an edge rusher's blocker and the next blocker inside, at 1.0, 1.5 and 2.0 s:
1,000 plays, and the six reviewed plays (seed 9461, 1.3f, what the CEO saw)."""

from __future__ import annotations

import json

import numpy as np
import shape2
import shape6
import shape7
import sim3
import sim6
from real import OUT

TIMES = (1.0, 1.5, 2.0)
BODY = 0.7


def gaps(o: dict) -> dict:
    """{time: (n, 4) edge-to-edge gap in yd, nan unless a held edge rusher}."""
    n = len(o["kind"].shape) and len(o["prim"])
    rows = np.arange(n)[:, None]
    prim = np.where(o["prim"] < 0, 0, o["prim"])[:, :4]
    inner = np.where(prim < 2, prim + 1, prim - 1)
    edge = np.broadcast_to(o["kind"], (n, 6))[:, :4] == 0
    t = np.array([f["t"] for f in o["frames"]])
    out = {}
    for at in TIMES:
        f = o["frames"][int(np.searchsorted(t, at - 1e-6))]
        gap = np.linalg.norm(f["b"][rows, prim] - f["b"][rows, inner], axis=-1) - BODY
        held = f["latched"][:, :4] & ~f["free"][:, :4]
        out[at] = np.where(edge & held, gap, np.nan)
    return out


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    knobs = {**{k: kept[0][k] for k in ("bust", "R", "d", "ps")}, "lr": 1e-6}
    on = tuple(c for c in shape7.CHANGES if c != "counter")
    q = np.array([3.5], np.float32)
    o = sim6.run(4, dict(sim3.draws(1000, 5), **shape2.draws(1000, 5)), q, knobs, on=on, record=True)
    print("1,000 plays, 1.4 without the counter: gap in yd, edge rushers still held")
    for at, g in gaps(o).items():
        v = g[np.isfinite(g)]
        print(
            f"  {at}s n {len(v):4} | 10/50/90 {np.percentile(v, 10):.2f}, {np.median(v):.2f}, {np.percentile(v, 90):.2f}"
            f" | share over 0.7: {100 * (v > 0.7).mean():.0f}%, over 1.0: {100 * (v > 1.0).mean():.0f}%, over 1.5: {100 * (v > 1.5).mean():.0f}%"
        )
    dice = dict(sim3.draws(60, 9461), **shape2.draws(60, 9461))
    print("six reviewed plays (1.3f): left end LE | right end RE; '-' once he is free")
    for n, i in enumerate((1, 2, 3, 4, 5, 7), 1):
        o = sim6.run(4, {k: v[i - 1 : i] for k, v in dice.items()}, q, knobs, on=shape6.CHANGES, record=True)
        cells = []
        for at, g in gaps(o).items():
            v = ["-" if not np.isfinite(x) else f"{x:.2f}" for x in (g[0, 0], g[0, 3])]
            cells.append(f"{at}s LE {v[0]:>4} RE {v[1]:>4}")
        print(f"  play {n}: " + " | ".join(cells))


if __name__ == "__main__":
    main()
