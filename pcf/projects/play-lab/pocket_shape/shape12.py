"""Version 1.9's switch and dice (RULES_SHAPE12.md): ``decide``. The code is in sim6."""

from __future__ import annotations

import numpy as np
import shape11

BEFORE = shape11.CHANGES  # pocket 1.0
CHANGES = (*BEFORE, "decide")


def draws(n: int, seed: int) -> dict:
    """1.0's dice unchanged, plus the choice and how long a bail lasts."""
    g = np.random.default_rng([seed, 23])
    return dict(shape11.draws(n, seed), u_choice=g.random(n).astype(np.float32), e_bail=g.exponential(size=n).astype(np.float32))
