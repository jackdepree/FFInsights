"""Version 1.3d's numbers and switches (RULES_SHAPE4.md)."""

from __future__ import annotations

import shape3

CHANGES = (*shape3.CHANGES, "turn", "out", "escape", "around")
TURN_AT = 2.25  # yd behind the QB: a held outside man turns back and is free
OUT_AT = 4.0  # yd behind the QB and he is out of the play (CEO's 4 to 5+)
BACK_AT = 2.0  # back in if the QB gets this near his depth
CROWD = 1.5  # yd, a man of either side this near moves him
CROWD_STEP = 1.5  # yd sideways, at most
POCKET = 2.5  # yd, two men inside this is a collapsing pocket
OPEN = 5.0  # yd, no live rusher this near on a side means it is open
ESCAPE_AFTER = 2.0  # s
ESCAPE_X = 7.0  # yd from the middle
ESCAPE_SPEED = 4.0  # yd/s
STUCK_SPEED = 2.0  # yd/s
STUCK_FOR = 0.3  # s
ROUND_FOR = 0.6  # s
