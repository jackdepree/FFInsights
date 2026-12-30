# Pocket 1.0: the last search and the freeze rule (committed before the run)

The strategy chat's call, under the CEO's direction that the first version "doesn't have to be perfect" (`MVP.md`: roughly right on the main numbers, with the misses written down). **No new movement rules.**

## First: the guess about the early throw ([`trace_early.py`](trace_early.py), [`trace_early.txt`](trace_early.txt))
**Partly right.** With the choice on, 35% and 41% of the pressured balls that left at 2.5-3 s without it now leave at 2-2.5 s (the two closest settings, same dice). But 2-2.5 s also gains balls from 3 s and later, and saves from plays that were sacks. And 2.5-3 s was short of pressure with the choice off too.

## Two last settings, added to 1.9's 1,000 combinations (seed 113)
| Setting | Range | Meaning |
|---|---|---|
| `q` | 0.5 to 1.0 | Where the average quarterback sits, from halfway between the CEO's lists to the good one. **If the CEO answers, their answer replaces the search** |
| `after` | 0 to 1.0 s | Added to when the ball leaves on every pressured play |

## The freeze rule
1. Screen all 1,000 at 2,000 plays (seed 11).
2. Re-run the **60** with the smallest worst miss at **20,000** plays (seed 14).
3. **Drop** any whose sack rate misses real by more than **1.5 points**, or whose sacks per pressure miss by more than **6 points** (real 7.5% and 26%). Quick pressure must still be above 2%.
4. **Keep the 30** with the smallest worst miss of those left. Under 10 left: keep them and say so. None: stop.
5. **No loosening.** No cap on the worst miss: these are the closest, fit or not.

**The middle version** (for the gate and the page): the kept setting whose ten numbers are nearest, in error bars, to the kept set's medians.

**Planted check:** the first combination with 6-10% sacks and 24-34% pressure on the screen, played at 20,000 plays (seed 99), is the fake target; the same rule must keep it.

**Held out:** five-rusher pressure and sack rates, and the pressured ball-out time (3.3 s).

## Odds (Claude, 2026-12-30, before the run)
| | Bet | Odds |
|---|---|---|
| I1970 | The planted combination is kept | 80% |
| I1971 | At least 10 settings survive the two drops | 70% |
| I1972 | The middle version's worst miss is 2.5 bars or less | 45% |
| I1973 | The CEO calls 5 or more of the 6 pocket 1.0 plays believable | 40% |

## Added after the freeze run (2026-12-30), changing nothing in it
The first planted setting (combination 75) has 1.9% quick pressure, under the rule's own 2% floor, so it could never be kept: **the check was badly built.** And every combination got a new `q` and `after`, so **1.9's closest settings (`q` 0.5, `after` 0, both inside the new ranges) are not in the pool.** Two checks, neither of which alters the frozen set:
1. [`check13.py`](check13.py) `plant`: a second planted setting, chosen the same way but with quick pressure above 2%. Claude's odds that it is kept: **75%**.
2. `check13.py old`: 1.9's ten best screen settings, as they were, at 20,000 plays (seed 14) under the same two drops. Claude's odds that one of them beats the frozen set's best worst miss: **90%** (1.9's own longer run had 2.5 bars).
