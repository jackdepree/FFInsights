"""Reported, never tuned to (RULES_SHAPE2.md): with sacks on, what a rusher who missed does next."""

from __future__ import annotations

import json

import numpy as np
import shape2
import sim3
import sim6
from gate import PLAYS
from real import OUT


def main() -> None:
    kept = json.loads((OUT.parent / "play_lab_next" / "pocket" / "kept3.json").read_text())
    q = np.array([8.0], np.float32)
    dr = dict(sim3.draws(PLAYS, 3), **shape2.draws(PLAYS, 3))
    share, gap = [], []
    for s in kept[::20][:10]:
        knobs = {k: s[k] for k in ("bust", "R", "d", "ps")}
        o = sim6.run(4, dr, q, {**knobs, "lr": 1e-6}, on=shape2.CHANGES)
        missed = np.isfinite(o["miss_at"])
        back = o["back_gap"][missed]
        share.append(np.isfinite(back).mean())
        gap.append(np.median(back[np.isfinite(back)]))
    print(
        f"missed rushers who reach him again before the play ends: {100 * np.median(share):.0f}% "
        f"(settings {100 * min(share):.0f}-{100 * max(share):.0f}) | time from miss to reaching him again, "
        f"middle {np.median(gap):.2f}s (settings {min(gap):.2f}-{max(gap):.2f})"
    )


if __name__ == "__main__":
    main()
