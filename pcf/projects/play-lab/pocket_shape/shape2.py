"""Version 1.3b's fixed numbers and rules of thumb (RULES_SHAPE2.md)."""

from __future__ import annotations

import numpy as np
import shape

F = np.float32
CHANGES = ("path", "ride", "move", "set", "past", "again", "qb")
MIX = (0.58, 0.26)  # outside, through; the rest inside (CEO's)
PAST_QB = 2.5  # yd behind the QB a held outside man is carried (CEO's 2 to 3)
TURN_SPEED = 5.5  # yd/s, what a man can turn a 3-yard radius at
TURN_ZONE = 2.0  # yd either side of his turning depth
LEAD = 0.4  # s ahead the blocker aims
STAND = 0.8  # yd toward the QB from where the man will be
SLIGHT = 0.2  # share of misses that are slight whiffs (CEO's)
SLIGHT_WAIT = 0.55  # s (CEO's)
REARM = 2.0  # yd away before he can try again
HITCH = 1.0  # yd, one step up (CEO's)


def draws(n: int, seed: int) -> dict:
    g = np.random.default_rng([seed, 14])
    return dict(shape.draws5(n, seed), u_slight=g.random((n, 6, 5)).astype(F))


def pick_path(u_path, kind):
    path = np.where(u_path < MIX[0], 1, np.where(u_path < MIX[0] + MIX[1], 0, 2))
    return np.where(kind[None] == 0, path, 0)


def turn_depth(qb, path, held, past, by=PAST_QB):
    """The y at which an outside man turns for the QB; a held one is carried deeper."""
    deep = qb[:, None, 1] - by if past else qb[:, None, 1] + 1.0
    return np.where(held & past, deep, qb[:, None, 1] + 1.0)


def heading(rp, qb, path, turned, sign, width, held, past, by=PAST_QB):
    depth = turn_depth(qb, path, held, past, by)
    cy = depth - (1.0 if past else 0.5)
    corner = np.stack([qb[:, None, 0] + sign * width, np.broadcast_to(cy, sign.shape)], -1)
    inner = np.stack([sign * 1.0, np.full(sign.shape, -1.5, F)], -1)
    there = np.where(path == 1, rp[..., 1] <= depth, rp[..., 1] <= -1.2)
    turned = turned | (path == 0) | there
    spot = np.where((path == 1)[..., None], corner, inner)
    return np.where(turned[..., None], qb[:, None], spot).astype(F), turned
