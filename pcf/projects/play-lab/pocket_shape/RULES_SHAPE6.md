# Version 1.3f (written 2026-12-30, after the 1.3e gate run and before any 1.3f code)

The CEO answered what an edge rusher does once he is past the quarterback. It replaces 1.3e's stand-in. 1.3e is recorded as it ran. **Not seen:** any 1.3f number.

## Supplied by the CEO, not measured in our data
It depends on the quarterback:
- **He stays or steps up** (most common): the rusher plants his outside foot, turns back to the middle and chases from behind.
- **He rolls out to the rusher's side:** the rusher stops going upfield, gets outside him again and forces him back inside toward his teammates.
- **He escapes up the middle past the line:** the rusher turns and sprints after him.
- Tackles invite speed rushers past the quarterback's depth, 7 to 9 yards behind the line. Past it the rush angle is dead and what is left is effort: he must slow, plant and re-accelerate, and doesn't regain a clean rush.
- The rusher reacts to what the quarterback does after a delay, not to his plan.

## The change: one switch, `after` (on top of 1.3e; numbers in `shape6.py`, ours)
| Case | Rule |
|---|---|
| Stays or steps up | An edge rusher nobody holds, 1 yd or more behind him, first brakes to under 2 yd/s and plants for 0.3 s, then chases. Once per play |
| Rolls to the rusher's side | 0.3 s after the quarterback leaves, an unheld edge rusher on that side, no more than 1 yd in front of him, heads for a spot 2 yd outside him until he is 1 yd outside, then goes at him |
| Rolls the other way | As "stays" |
| Up the middle past the line | **Not built:** our quarterback never goes upfield past the line, and plays stop at 3.5 s |

**Not changed:** how deep a tackle rides him. Ours end about 9 to 10 yd behind the line on the page, deeper than the CEO's 7 to 9.

## Gate and page
The same seven lines, one run, no fix. The page uses **the same seed as 1.3e (9461)**, so any difference between the two pages comes from this one switch. Cut at 3.5 s, same buttons.

## Bets (Claude, before any 1.3f code)
| Id | Bet | Odds | Middle (80% range) |
|---|---|---|---|
| I1868 | All seven gate lines pass | 8% | 6 of 7 (5 to 6) |
| I1869 | "Passes behind" moves by less than 0.5 yd from 1.3e's 4.06 | 80% | +0.1 yd (-0.3 to +0.6) |
