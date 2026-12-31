# Version 4.2: the quarterback's choice, throwaways, routes that end, turning

**Written 2026-12-30, before any 4.2 code.** The strategy chat's technical call, not the CEO's ([`RESULTS_V41.md`](RESULTS_V41.md)). The last building round before the CEO looks. Figures marked *hand* are Claude's. 4.2 is 4.1's `top`, `miss` and `lean` plus the four switches below. With them off, versions 4 and 4.1 replay (tested).

## Why "routes end" made things worse (checked first)
`end` sent **every** finished receiver back toward the quarterback, including go, in, corner, post, drag and swing, which never finish. A go runner turned round 30 yards downfield became a comeback nobody drew, late throws went deep to him, and in-route targets fell from 794 to 199 in man. It hardly moved the overall catch rate (under 1 point); it moved **which** routes were thrown.

## The switches
| Switch | Rule |
|---|---|
| `sit` (replaces `end`) | Only routes that stop (hitch, quick out, slant, deep out, angle) work back once finished. Running routes run on. The clock is drawn from all real pass attempts |
| `read` | The quarterback takes the play's order. He looks at each man when his route comes open (and at least 0.3 s, *hand*, after the last look) and throws to the first with enough room: **2 yards + g x depth of throw**. Room is what he sees then, with his usual noise |
| `check` | At the end of his clock, with nothing thrown, he checks down to the man with the shortest throw if that man has the room, else throws it away |
| `turn` | A defender at speed can turn no harder than a 3-yard radius at 5.5 yd/s (**10 yd/s²** sideways, the pocket lab's figure; the run lab has none), and he does not chase a spot faster than he can stop at it. The second half is what removes overshoot loops; a turn limit alone would widen them |

## Fits, before any catch rate is looked at
- **`g`** to the real share of pass attempts by depth, 2021-2024 (under 0, 0-5, 5-10, 10-15, 15-20, 20+ yards). **The depth share is then fitted, not a check.** Only air yards are read from 2021-2022; no outcome from those seasons is computed.
- Then the pass spread is refitted once to untouched incompletions, as in 4.1, and `g` once more.

## Bars
1. Share of throws 20+ yards within 5 points of real (fitted).
2. Catch rate within 8 points on at least 12 of the 16 cells.
3. No go route off by more than 15.
4. Slants broken up more than drags and quick outs.

Judged on a **fresh seed**; the seed used for the switch-by-switch table is shown beside it. **Held out as a check:** the real 4.1% throwaway share. Also compared: median time to throw, and the share of defender paths that turn more than 270 degrees one way (now 4% man, 8% zone). No search this round. Post, corner, 2021-2022 outcomes and separation stay closed.

## Bets (this session's idea ids are used up, so none carry one)
| Claim | Odds |
|---|---|
| All four bars met on the fresh seed | 10% |
| The 20+ yard share lands within 5 points | 70% |
| At least 12 of 16 cells | 15% |
| Go within 15 in both | 45% |
| Throwaways between 2% and 7% | 30% |
| Looping paths are at least halved | 55% |

## Changed after the code first ran, before any catch rate
The first depth target read 19% of passes at 20+ yards. That was wrong: 2021-2022 name routes differently, so matching 2023's names kept mostly deep routes from those years. The target is now **every targeted pass with a route, screens left out** (the lab has none).
