# Play lab: from pictures to a causal map

**Status:** direction from the CEO, 2026-12-30, with Claude's opinion and a staged plan. Still an experiment. Making it an expert needs its own brief and the CEO's yes.

## The CEO's idea (2026-12-30; the key lines, word for word)

> I think we could have basically a causal map after 100,000 simulations, because what we could do is take every single small change iteratively or randomly, map the outcome, and we can show that given one change and holding everything else constant, what can we expect and how much value does it create and where should credit go?

> we could find the roles of players and past performance and map those onto the causal map and the causal experiments of the Play Lab. And then once we have some sort of translation, we would also have a range, because obviously the translation between our real world observations and our Play Lab experimentation will not be one-to-one. So it'll be more like one to many and sometimes many to many. So that will give us a range for every player, and we can guess at their value or their wins above replacement or their credit. And then we can compare that to VOE and WAR, and we can even use that to make VOE and WAR better. And we can also run experiments to optimize VOE and WAR within the Play Lab.

> we need the underlying factors of how football operates and what is even possible to be set in stone. And then we need, on top of that, sliders and randomness to be built in that we can change iteratively to make our experiment. So the bottom layer should be fast to compute

> Nothing that I'm saying has to be put into stone. It's my word is not final, so I want your opinion

## Claude's opinion

**Strengths**
- The lab can replay a play with one thing changed and the same luck. Real football never can.
- It knows the true credit, so it can mark VOE and WAR like an exam with an answer key.
- One-to-many is the right way to think. Keep every setting that fits the real numbers, and the spread of answers is the player's range.

**Weaknesses**
- **It is a map of our rules, not of football,** until it predicts real events it wasn't tuned to. More plays never fix a wrong rule: 100,000 plays give a very exact answer about our own guesses.
- **One change at a time misses teamwork.** A guard's worth depends on the center beside him. Change many things at random at once, then average each man's share over the mixes.
- **Many settings fit the same totals.** The passing lab ended with 179 that did, and all of them missed blitzes. Ranges for linemen may be too wide to use, because free data can't say who blocked whom.
- **"Believable" is a low bar.** Six of six believable came with a quarterback who moves too late on five.

**Assumptions:** traits and rules stay the same when one man is swapped; coaches don't change the call in reply; 10 or so traits are enough.

## The layers
| Layer | What is in it | Changes |
|---|---|---|
| 1. The world | Field, clock, body size, top speed, acceleration, bodies can't overlap, how a tackle is made | Frozen, with tests. A change means a new version number and rerunning everything above |
| 2. The jobs | Assignments, what each man can see, how he decides | A version at a time, graded by the CEO |
| 3. The sliders | Each man's traits, the box, the call | Freely; this is the experiment |
| 4. The luck | Every random draw fixed by play number | Kept the same when one slider moves |

## Measured today
| | Plays a second, one core | 100,000 plays |
|---|---|---|
| Running lab | 78 | 21 min on one core; about 5 on four |
| Passing lab | 400 to 500 | about 4 min on one core |

- **The running lab does one play at a time in plain Python.** Compiling its inner loop should make it many times faster (Claude's estimate: 20 to 50 times). The package it needs, numba, was installed 2026-12-30 (decision 0163); a stand-in for the slowest part ran 40 times faster. The lab itself is not converted yet.
- **One trial experiment, version 1.2:** the left guard made much weaker (two standard deviations), 1,000 plays, same luck. Half the plays changed. The average moved +0.20 yards, give or take 0.68: **no answer.** The change in a play spreads 10.9 yards, mostly from the long runs that shouldn't exist. Seeing a third of a yard takes about 8,000 pairs. So 100,000 plays answers roughly six such questions, not every one.
- So: fix the long runs first (they are most of the noise), then make it fast.

## Stages, each with a gate
| Stage | What | Gate to go on |
|---|---|---|
| 1. Looks right | Passing and running pages (now) | The CEO calls 5 of 6 believable, and no single part is marked wrong in more than 2 of 6 |
| 2. Freeze and speed up | Layer 1 frozen and tested; running lab compiled | Same results as the slow version; 100,000 plays in under 2 minutes |
| 3. Known-credit exam | A lab league with rotating line-ups. Does VOE's or WAR's method find the credit we know is true? | None: useful either way. It needs stage 2, not a perfect lab |
| 4. Matches real numbers | Tuned on some real numbers, checked on ones never opened | Within 3 points on average, and better than one straight-line rule |
| 5. The bridge | The lab predicts what happens when a starting lineman is out, before we look | Beats "no change" and beats the plain past average |
| 6. The causal map and player ranges | Many random changes at once; each man's share, with a range | Only if stage 5 passes. Then: do the ranges forecast next season better than VOE and WAR alone? |

**Stop rule:** if stage 4 or 5 fails twice, the lab stays a testing ground for VOE and WAR (stage 3) and makes no claims about real players.

**No large runs before stage 2.** Pages need a few thousand plays at most. **Lifted for the running lab, 2026-12-30:** see [`MVP.md`](MVP.md).

## Odds (Claude, before any of it is built)
| Idea | Odds | Middle (80% range) |
|---|---|---|
| I1880: in the lab league, VOE's method orders linemen by true worth at 0.5 or better | 35% | 0.35 (0.05 to 0.65) |
| I1881: the lab gets the direction right on 3 or more of 4 unopened lineman-out numbers | 40% | 2 of 4 (1 to 4) |
| I1882: lab ranges add to VOE and WAR's forecast of a player's next season | 10% | 0% (-1 to +1%) |
