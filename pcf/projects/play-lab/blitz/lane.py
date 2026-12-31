"""The lane rule (RULES_BLITZ.md, step 2): a free rusher takes the shortest clear way to the QB."""

from __future__ import annotations

import numpy as np

CLEAR = 0.7  # a body this near the straight line is in his way
ROOM = 1.4  # narrowest gap he will try, centre to centre
END = 1.0  # how far outside the widest body he rounds it
PAST = 0.5  # he aims this far beyond the deeper body
BETTER = 1.0  # another way must be this much shorter before he changes


def aim(me, bodies, mask, qb, held):
    """For m free rushers: where to head, the lane held (x, nan if none) and whether he changed lane.

    ``me`` (m, 2), ``bodies`` (m, B, 2), ``mask`` (m, B) who is on the field, ``qb`` (m, 2).
    """
    m = len(me)
    rows = np.arange(m)
    x, y = bodies[..., 0], bodies[..., 1]
    ahead = mask & (y < me[:, None, 1] + 0.35) & (y > qb[:, None, 1])
    seg = qb - me
    rel = bodies - me[:, None]
    s = np.clip((rel * seg[:, None]).sum(-1) / ((seg * seg).sum(-1)[:, None] + 1e-9), 0, 1)
    off = rel - s[..., None] * seg[:, None]
    shut = (ahead & ((off * off).sum(-1) < CLEAR**2)).any(1)

    order = np.argsort(np.where(ahead, x, np.inf), 1)
    xs, ys = np.take_along_axis(x, order, 1), np.take_along_axis(y, order, 1)
    k = ahead.sum(1)
    last = np.maximum(k - 1, 0)
    cx = np.concatenate(
        [xs[:, :1] - END, xs[rows, last][:, None] + END, (xs[:, :-1] + xs[:, 1:]) / 2], 1
    )
    cy = np.concatenate(
        [ys[:, :1], ys[rows, last][:, None], np.minimum(ys[:, :-1], ys[:, 1:])], 1
    ) - PAST
    gap = (np.arange(xs.shape[1] - 1)[None] + 1 < k[:, None]) & (xs[:, 1:] - xs[:, :-1] >= ROOM)
    ok = np.concatenate([(k > 0)[:, None], (k > 0)[:, None], gap], 1)
    length = np.hypot(cx - me[:, None, 0], cy - me[:, None, 1]) + np.hypot(
        qb[:, None, 0] - cx, qb[:, None, 1] - cy
    )
    length = np.where(ok, length, np.inf)

    best = length.argmin(1)
    off_held = np.where(ok, np.abs(cx - held[:, None]), np.inf)
    off_held = np.where(np.isnan(off_held), np.inf, off_held)
    same = off_held.argmin(1)
    keep = (off_held[rows, same] <= 1.0) & (length[rows, same] < length[rows, best] + BETTER)
    pick = np.where(keep, same, best)
    goal = np.stack([cx[rows, pick], cy[rows, pick]], 1)
    lane = shut & (k > 0)
    changed = lane & ~keep & np.isfinite(held) & (np.abs(cx[rows, pick] - held) > 1.0)
    held = np.where(lane, cx[rows, pick], held)
    return np.where(lane[:, None], goal, qb), held, changed
