"""Version 1.8's switch (RULES_SHAPE10.md): ``retry`` lets a man who missed try again after
0.55 s if he is in reach, without getting 2 yd away first (the code is in sim6)."""

from __future__ import annotations

import shape9

BEFORE = shape9.CHANGES  # 1.7
CHANGES = (*BEFORE, "retry")
