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

## Correction: runs aren't at 1.0 yet (2026-12-30, evening)
The table above called the running lab ready to use. It isn't.
- **Its overall numbers were right for the wrong reason.** The back reaches 5 yards on 55 / 10 / 7% of runs against boxes of 6 / 7 / 8; real backs do on 40 / 36 / 31%. Too many in light boxes and too few in heavy ones cancel out.
- **So experiments A and B are practice runs of the tool, not findings,** the lane result included. A lane is worth too much when one free man nearly always ends the run. They're re-run once each box is right by itself.
- **The likely missing rule:** a free or beaten defender sometimes doesn't make the play (untraced). A marked dice roll may stand in for it.
- **The lesson for every lab:** check each group by itself, not only the total or an average slope. Bars ask for each step.
- **Pass rush:** nine settings frozen as 1.0, but weak: pressure on throws at 2 to 2.5 s is 35% against a real 12%, and five rushers bring less pressure than four.
- **Coverage (12 players):** five receivers against seven defenders run and throw, but catches are 85% against 67%; go routes run past the deep safety.

## Stopping point (Claude, 2026-12-30; the CEO can veto it)
Each lab gets **one more round**, then building stops and the CEO sees what we have. No lab gets another rule without a reason from their eye or from a real number.

| Lab | Last round | If it misses |
|---|---|---|
| Runs | Linebacker width in a box of 6 as a setting, searched together with the chance a defender misses (at most 40%) | It stays a testing ground for the tool. No claim about box counts or lanes |
| Pass rush | The same freeze rule on 1.9's settings, which a design mistake left out. The pool changed after a result was seen, so it is re-run on fresh plays and marked | The better set stands, misses written down. No blitz questions |
| Coverage | The quarterback's choice: 43% of throws go 20+ yards against about 10% | Its page is graded as it is |

**What a real check already says:** backs on the same team and season differ by about 1 point in success rate (0 to 3), 2021-2024. The lab's two made-up backs differ by 34, so it can't say what reading the lane is worth.

## How the last round ended (2026-12-30)
| Lab | Version | Result | Use it for |
|---|---|---|---|
| Runs | 2.2 | **Missed.** The planted check failed (80th of 300), so the search never counted. On the noisy screen no setting missed fewer than three of eight bars | Believable plays, and testing whether a method finds what we planted. Not box counts, lanes, sizes in yards, tacklers or long runs |
| Pass rush | 1.0, 30 settings | Four rushers: pressure 29%, sacks 7.6%, sacks per pressure 26%, all as real. Pressure at 2 to 2.5 s is 22% against 12% | Simple questions on four-man rushes. Not blitzes or early pressure |
| Coverage | 4.2 | **Missed.** Throw depth is right (fitted); 2 of 16 catch rates are within 8 points; the ball leaves at 1.75 s against 2.5 | Whether plays look like football. No rates |

Building has stopped. The CEO grades pocket 1.0 and coverage 4.2 next. Experiment C (I1880) goes ahead on runs, because there the truth is ours and the lab needn't match real yards.
