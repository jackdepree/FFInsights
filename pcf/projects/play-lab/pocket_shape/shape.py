"""Version 1.3's fixed numbers and its two new rules of thumb (RULES_SHAPE.md). All ours."""

from __future__ import annotations

import numpy as np

F = np.float32
CHANGES = ("path", "ride", "move", "again", "qb")
MIX = (0.70, 0.20)  # edge rushers: outside, through; the rest go inside
CORNER = 2.5  # yd, the even-match corner; only its difference from this moves his path
CONTACT = 3.5  # yd/s, a blocked man along his path in an even match
K = 0.6  # how sharply the match-up moves that speed
LOST = 1.5  # yd from his blocker and he is free
GOAL_SIDE = 0.3  # or this much nearer the QB than the blocker
BACK_IN = 0.4  # blocker this much wider than him: come back inside
UP_AGAIN = 1.0  # s on the ground after a missed sack
QB_MOVE = 2.5  # yd/s stepping or sliding
STEP_TO = -6.0  # the highest he steps
SLIDE = 1.5
NEAR_SIDE = 3.5  # a seen rusher this near on one side starts the slide
BLOCKED_PRESSURE = 1.5  # a blocked man counts as pressure only this near


def draws5(n: int, seed: int) -> dict:
    """The new dice: the path picked, and fresh sack dice for a man who comes again."""
    g = np.random.default_rng([seed, 13])
    return dict(u_path=g.random((n, 6)).astype(F), u_again=g.random((n, 6, 4)).astype(F))


def pick_path(u_path, kind, rush_side):
    """0 through, 1 outside, 2 inside. Only edge men choose."""
    path = np.where(u_path < MIX[0], 1, np.where(u_path < MIX[0] + MIX[1], 0, 2))
    return np.where(kind[None] == 0, path, 0)


def heading(rp, qb, path, turned, sign, width):
    """Where each rusher heads, and whether he has turned for the QB."""
    corner = np.stack([qb[:, None, 0] + sign * width, np.broadcast_to(qb[:, None, 1] + 0.5, sign.shape)], -1)
    inner = np.stack([sign * 1.0, np.full(sign.shape, -1.5, F)], -1)
    there = np.where(path == 1, rp[..., 1] <= corner[..., 1] + 0.5, rp[..., 1] <= -1.2)
    turned = turned | (path == 0) | there
    spot = np.where((path == 1)[..., None], corner, inner)
    return np.where(turned[..., None], qb[:, None], spot).astype(F), turned


def qb_goal(qb, rp, seen, set_y):
    """Where the QB wants to stand: up past men going round, away from a side caving in."""
    rel = rp - qb[:, None]
    level = seen & (rel[..., 1] < 1.5) & (np.abs(rel[..., 0]) > 1.0)
    near = seen & ((rel * rel).sum(-1) < NEAR_SIDE**2)
    left, right = (near & (rel[..., 0] < -0.5)).any(1), (near & (rel[..., 0] > 0.5)).any(1)
    goal = np.zeros_like(qb)
    goal[:, 0] = np.where(left & ~right, SLIDE, np.where(right & ~left, -SLIDE, 0))
    goal[:, 1] = np.where(level.any(1), STEP_TO, set_y)
    return goal, level.any(1) | left | right
