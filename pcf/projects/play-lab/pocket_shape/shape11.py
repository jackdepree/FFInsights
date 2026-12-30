"""Pocket 1.0's switches and dice (RULES_SHAPE11.md): ``late``, ``headon``, ``dodge``. The code
is in sim6."""

from __future__ import annotations

import numpy as np
import shape2
import shape10
import sim3

BEFORE = shape10.CHANGES  # 1.8
CHANGES = (*BEFORE, "late", "headon", "dodge")


def draws(n: int, seed: int) -> dict:
    """Every die 1.8 used, unchanged, plus the late die and the miss coin."""
    g = np.random.default_rng([seed, 19])
    return dict(
        sim3.draws(n, seed),
        **shape2.draws(n, seed),
        e_late=g.exponential(size=(n, 6)).astype(np.float32),
        u_dodge=g.random((n, 6, 5)).astype(np.float32),
    )
