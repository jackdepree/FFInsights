# H355: are tackles for loss the scheme's more than the player's?

Rules written 2026-12-25, after the CEO's 15% and before the test. Claude: 45%.

- **Who:** defensive linemen, linebackers and defensive backs, 200+ run snaps in two seasons back to back, 2016-2024.
- **What:** tackles for loss on run plays only, a run snap, over his position group's rate that season.
- **Same setup:** same team, same defensive coordinator at the start of both seasons. **New setup:** a new team, or the same team with a new coordinator. Pairs with an unknown coordinator are left out unless he changed teams.
- **The number that decides: the share he keeps.** How well his rate carries over in a new setup, divided by how well it carries over in the same one (slopes, centred on position and season).
- **Held:** the 90% range (resampling players) sits below 50%: more goes with the scheme than with him. **Failed:** it sits above 50%. **Unclear:** it covers 50%.
- **Can the test see it?** The same test on made-up results, once with a rate that is all his and once all his setup's, at the real sizes and the real amount of luck.
- **Beside it, deciding nothing:** movers alone, new coordinators alone, each position, 300+ snaps, and all tackles for loss with sacks in.
- **Not testable:** "unblocked blitzes". Free data doesn't say who was blocked on a run.

Seen before: on 300+ snaps, movers 0.23 and stayers 0.27 (F1129). Coordinators weren't looked at.

## Result (2026-12-25, after the rules above were committed)
**Unclear, leaning failed** (closed 2026-12-25). Defenders keep 71% of their tackle-for-loss rate in a new setup (90% range 45% to 104%).

| | New setup | Same setup | Kept | Pairs (new, same) |
|---|---|---|---|---|
| **Everyone (decides)** | +0.23 | +0.33 | **71% (45 to 104)** | 805, 776 |
| Changed teams | +0.23 | +0.33 | 69% (42 to 106) | 345, 776 |
| New coordinator, same team | +0.24 | +0.33 | 72% (37 to 112) | 460, 776 |
| Linemen | +0.14 | +0.35 | 40% (9 to 85) | 226, 226 |
| Linebackers | +0.36 | +0.27 | 134% (73 to 259) | 221, 205 |
| Defensive backs | +0.23 | +0.37 | 63% (35 to 102) | 358, 345 |
| 300+ run snaps | +0.26 | +0.27 | 95% (52 to 172) | 312, 313 |
| Sacks left in | +0.49 | +0.57 | 86% (69 to 105) | 805, 776 |

- **The test can see it.** On made-up results that were all the scheme's it said "held" 59 times of 60; all the player's, "failed" 57 of 60; half and half, "unclear" 53 of 60. The real result looks like a mix, more his than the scheme's.
- **Linemen lean the CEO's way,** linebackers the other way. Both ranges are wide, and positions weren't the deciding test.
- **The bigger problem is luck.** Even in the same setup the rate carries over at only 0.33. Quinnen Williams had 3 to 7 credited tackles for loss on runs in each season from 2020 to 2024.
- Rebuilt in separate code: 0.233, 0.330, 71%, same pairs. Code: [`h355.py`](h355.py).
