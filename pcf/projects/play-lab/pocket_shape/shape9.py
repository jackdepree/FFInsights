"""Version 1.7's switch (RULES_SHAPE9.md): ``bend`` turns a held edge rusher toward the QB 1 yd in
front of his depth, instead of carrying him behind first (the code is in sim6)."""

from __future__ import annotations

import shape8

BEFORE = shape8.CHANGES  # 1.6
CHANGES = (*BEFORE, "bend")
