"""Version 1.6's switches (RULES_SHAPE8.md): 1.4 without the inside counter, plus ``loose``,
which makes a rusher nobody blocks free from the snap (the code is in sim6)."""

from __future__ import annotations

import shape7

BEFORE = tuple(c for c in shape7.CHANGES if c != "counter")  # 1.4 as the CEO graded it
CHANGES = (*BEFORE, "loose")
