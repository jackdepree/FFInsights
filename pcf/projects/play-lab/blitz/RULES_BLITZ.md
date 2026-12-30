# The blitz fix: rules, DRAFT, not locked

**Status:** 2026-12-29. Step 1 (why) is run. Step 2 (how blitzers start and run) is **not locked and not run**: the strategy chat asked for a check first, because it is asking the CEO how blitzers usually come.

## The fault
Version 1.2 ([`../RESULTS.md`](../RESULTS.md) on the pocket branch) fits four-man rushes and gives 28% and 27% pressure with five and six rushers against a real 37% and 43%.

## Step 1: why a free linebacker doesn't get home
[`why.py`](why.py): one linebacker left unblocked in every play of a five-man rush, the throw held back, 1,000 plays at each of 18 fitting settings. Time until he is within pressure range of the quarterback:

| One change | Median arrival | Under 2.5 s | Not there by 8 s |
|---|---|---|---|
| As version 1.2 (2.2 wide, 4.5 deep) | 4.60 s | 0% | 17% |
| Walked up in the same gap | 5.53 s | 0% | 29% |
| From depth, off the edge (5.8 wide) | 3.45 s | 2% | 12% |
| Walked up, off the edge | 1.80 s | 100% | 0% |
| As 1.2, but no body can stop him | 1.80 s | 100% | 0% |

**It is the bodies, not the distance.** With nothing to run into, the same start gets there in 1.8 s. He steers only a little around blockers, never around other rushers, and is stopped dead behind the pile. Starting him closer in the same spot makes it worse. Only a path that is clear from the start fixes it.

## Step 2, proposed
1. **A free rusher picks a lane.** Each step, once nobody has hold of him, he compares the ways to the quarterback: round either end of the pile (1 yard outside the widest body) and through any gap between two bodies at least 1.4 yards wide. He takes the shortest, and keeps it unless another is at least 1 yard shorter. Past the pile he goes straight. He uses only where bodies are now.
2. **The same rule for every free rusher,** lineman or linebacker. No new searched number.
3. **Starting spots: waiting for the CEO.** If no answer, they stay as version 1.2 (from depth, 2.2 wide), so only one thing changes.
4. **Four-man numbers are re-tuned** as in 1.2 (same targets, bars and fit rule), with the `snap` knob dropped (every closest 1.2 setting fit without it).
5. **Five and six rushers are never tuned to.** They are the forecast, and they are **not fresh**: they have been seen. Sack yards against five and six rushers, 2016-2024, are forecast beside them; that rule is written when these are locked.
6. **Test before any fit:** the step-1 table again with the new rule. A free linebacker should reach the quarterback in under 2.5 s in most plays, with no one running through anyone.

## Bets (Claude, before any run of step 2)
| Claim | Odds | Middle | 80% range |
|---|---|---|---|
| With the lane rule alone, a free linebacker's median arrival is under 2.5 s | 65% | 2.2 s | 1.9 to 3.2 |
| The re-tuned four-man numbers still fit | 75% | | |
| Five-rusher pressure lands within 4 points of 36.7% | 30% | 32% | 28 to 37 |
| Six-rusher pressure lands within 4 points of 43.0% | 20% | 34% | 29 to 41 |

## Only after this
The quarterback's answer to a free rusher ([`../QB_UNDER_PRESSURE.md`](../QB_UNDER_PRESSURE.md) on `main`): one "decisions" trait with the CEO's two lists as its ends, using only what he can see.
