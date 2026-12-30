"""Version 1.4's numbers and switches (RULES_SHAPE7.md)."""

from __future__ import annotations

import numpy as np
import shape6

CHANGES = (*shape6.CHANGES, "cost", "counter")
THROUGH_FOR = 0.4  # s after beating a block
THROUGH_SPEED = 3.0  # yd/s at most meanwhile
GATHER = 8.0  # speed² per yard left
GATHER_FLOOR = 4.5  # yd/s, never slower than this
CUT_AFTER = 1.0  # s
CUT_NEAR = 7.0  # yd from the QB
CUT_FRONT = 0.5  # yd in front of him or more
CUT_WIDE = 0.5  # yd the blocker is wider than the rusher
CUT_LANE = 1.2  # yd, no other blocker this near his line to the QB
CUT_FOR = 0.2  # s the room must last
SACK_REACH = 0.9  # yd, as sim.FIXED


def lane_clear(rp, qb, bp, mine, used):
    """(n, NR): is there no blocker but his own near each rusher's line to the QB?"""
    line = qb[:, None] - rp
    length2 = (line * line).sum(-1) + 1e-9
    rel = bp[:, None] - rp[:, :, None]
    along = (rel * line[:, :, None]).sum(-1) / length2[..., None]
    off = rel - along[..., None] * line[:, :, None]
    inway = ((off * off).sum(-1) < CUT_LANE**2) & (along > 0.05) & (along < 0.95)
    inway &= used[None, None] & (np.arange(len(used))[None, None] != mine[..., None])
    return ~inway.any(-1)


def gather_cap(dist):
    return np.maximum(GATHER_FLOOR, np.sqrt(GATHER * np.maximum(dist - SACK_REACH, 0)))
