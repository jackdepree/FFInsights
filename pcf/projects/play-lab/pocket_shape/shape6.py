"""Version 1.3f's numbers and switch (RULES_SHAPE6.md)."""

from __future__ import annotations

import shape5

CHANGES = (*shape5.CHANGES, "after")
PAST_AT = 1.0  # yd behind the QB and his rush is past him
PLANT_SPEED = 2.0  # yd/s he must slow to before he can plant
PLANT = 0.3  # s with the foot down
ROLL_REACT = 0.3  # s after the QB leaves
ROLL_LEVEL = 1.0  # yd in front of the QB or less
OUTSIDE = 2.0  # yd outside him, the spot the rusher heads for
OUTSIDE_OK = 1.0  # yd outside and he goes at him
