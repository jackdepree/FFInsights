# The play lab's first complete version (2026-12-30)

**The CEO:** "it doesn't have to be perfect right off the bat because we can brute force and add even more randomness to the more foundational layers of the code and the decisions and how the players move to see like, hey, what works really well, what aligns with our observational distributions, what makes sense, and how does it look." And: "I would like to start doing some experiments that aren't just building it and more just using it."

## What counts as version 1.0
1. **All 22 players move** on every play.
2. **It looks right:** the CEO calls 5 of 6 believable.
3. **It is roughly right on the main numbers,** with its misses written down. Not every gate line has to pass.
4. **Swap one thing, same luck:** change one player or one choice, replay the same plays, read the difference.
5. **Many versions, not one:** a search keeps every setting that fits about as well as the best. An answer counts only if most kept versions agree, and the spread between them is its range.

## Where each lab stands
| Lab | Players | Looks right | Main numbers | Left before 1.0 |
|---|---|---|---|---|
| Runs | 22 | 6 of 6 twice (1.4 and 2.0); 2.2 not graded yet | 13 of 16 | The search (5) and a swap tool (4). **Frozen at 2.2** |
| Pass rush | 10 | 5 of 6 (1.8) | Sacks 9.7% against 6.3% | The search, with late wins and unblocked men as settings |
| Receivers | 4 at most | Coverage too loose on 4 of 6 (2.1) | Misses catch and breakup rates | One more round, then the search |
| Full pass play | 22 | not built | not built | Join the two above |

## What brute force can and can't do
- **It finds the size of a rule we have.** The running lab's settings were never searched, so this is its cheapest gain.
- **It can't supply a missing rule.** 400 settings of the pass rush and 900 of the receivers were tried, and none fits.
- **A dice roll can stand in for a missing rule** (a blocked rusher sometimes wins late). It is marked as a stand-in, and no experiment may ask why it happens.
- **More randomness can match any one number for the wrong reason.** So some real numbers are held out of every search, and the 2025 Weeks 1-16 table stays unopened for stage 4.

## Changed from the plan ([`CAUSAL_MAP.md`](CAUSAL_MAP.md))
- Experiments start now, on runs. The rule "no large runs before stage 2" is lifted for the running lab: it plays about 220 plays a second, so 20,000 take about 90 seconds.
- Rewriting the code for speed waits until an experiment needs it.
- **An experiment's answer is about the lab** until real plays agree. Each one names the real number that could prove it wrong.

## First experiments on runs
| | Question | Real check |
|---|---|---|
| A | Line, back's choice of lane, or defenders in the box: which moves a run's yards most? | Yards by box count, 2021-2024 |
| B | One great lineman or no weak one: which is worth more? | Lineman-out games (stage 5) |
| C | Does VOE's method find the credit we know is true? (I1880, 35%) | None needed: the truth is known |
