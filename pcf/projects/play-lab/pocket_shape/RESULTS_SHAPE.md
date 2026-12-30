# Version 1.3, the shape of the pocket: the picture gate failed twice

**Date:** 2026-12-30 · **Rules:** [`RULES_SHAPE.md`](RULES_SHAPE.md) · **Code:** `sim5.py` (from 1.2's `sim3.py`), `shape.py`, `gate.py`, `why_failed.py` · An exploration: no package code.

## In short
- **The gate failed twice, so this stops.** No page of plays, no re-tune, no sack yards opened.
- **Run 1 got close: 3 of 4.** Blocked edges rode deep (6.8 yd at 2.5 s), finished near the quarterback (2.7 yd) and half got behind him. They were still squeezed inside: 2.2 yd wide, needing 3.3.
- **My one fix broke it.** Sending the outside rusher up the field at his own width, **85% of them are never touched**: the tackle cannot get there, and they run 12 yards deep.
- **What is missing is the tackle's first steps.** I changed what a blocker does once he has his man, not how he gets to him. He still waits at a set spot on the straight line to the quarterback. Real tackles kick back and out to meet the rusher.

## The picture at 2.5 s, four rushers, throw held back
| | 1.2, strategy chat's check | Run 1 | Run 2 | Must be |
|---|---|---|---|---|
| Depth behind the line | 2.0 to 2.5 | 6.8 | 12.5 | 4.5 to 8.5 |
| Width from the center | 2.2 to 2.4 | **2.2** | **1.5** | 3.3 to 6.0 |
| Distance from the quarterback | 6.0 to 6.5 | 2.7 | **5.7** | 2.5 to 5.5 |
| Level with or behind him by 4 s | under 10% | 51% | **86%** | 25 to 60% |

## Change by change (run 1, [`gate_run1.txt`](gate_run1.txt))
| Added | Depth 2.5 s | Width | From QB | Behind | Inside man beaten by 4 s |
|---|---|---|---|---|---|
| Nothing (not exactly 1.2: defaults for most knobs) | 3.0 | 2.0 | 5.5 | 12% | 30% |
| Rusher picks a path | 3.9 | 3.3 | 5.2 | 11% | 30% |
| Tackle rides him | 5.8 | 2.5 | 3.4 | 39% | 30% |
| Winning by movement, no die | 6.8 | 2.3 | 2.7 | 39% | 19% |
| Comes again after a miss | 6.8 | 2.3 | 2.7 | 39% | 19% |
| Quarterback moves | 6.8 | 2.2 | 2.7 | 51% | 23% |

"Comes again" shows nothing on these lines. (Corrected 2026-12-30: an earlier version said nobody misses in the gate. With sacks off, every free man who reaches him counts as a miss, so the rule was running; these lines did not move.)

## After run 2 ([`why_failed.txt`](why_failed.txt), one setting)
| Edge rusher's path | A blocker gets hold of him by 2.5 s | Speed at 1.5 s |
|---|---|---|
| Outside | 15% | 9.8 yd/s |
| Through | 100% | 3.5 |
| Inside | 99% | 2.6 |

## The bets
| Idea | Claim | Odds | What happened |
|---|---|---|---|
| I1818 | Passes on the first run | 30% | Failed: 3 of 4 |
| I1819 | Passes within two tries | 65% | **Failed** |
| I1820 | Riding moves depth most | 70% | Held (+1.9 yd in run 1) |
| I1821 | Without the die, inside men still win in 10%+ of plays | 30% | Held: 19 to 23% |
| I1822 | A re-tune still fits | 45% | Not tested |
| (fix) | Run 2 passes all four | 65% | Failed: 0 of 4 |

## The case against
- **Stopping on a gate I set.** The width line (3.3 yd) is my reading of the CEO's words. Run 1 might have looked right to them: that is the judge this gate only stands in for.
- **The gate settings are crude.** Only three of 1.2's knobs carry over; the contact speed (3.5 yd/s), corner and path mix are my numbers and were never searched.
- **Run 2's failure is partly mine.** A fix that only widens the rusher was bound to outrun a blocker whose approach I had not touched.

## What a next version needs (not started; new rules first)
1. **A pass set:** from the snap the tackle moves back and out to stay between his man and the quarterback, at kick-slide speed, before any contact.
2. **A corner that costs something:** a rusher at near top speed cannot turn tightly, so he should slow to turn or be carried past. Run 2's men reach 12 yards deep.
3. **The CEO's path mix and recovery time,** still being asked.
