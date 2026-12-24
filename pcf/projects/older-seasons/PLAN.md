# The older seasons: plan

**Status:** running, 2026-12-24 (the CEO: "Let's do 3 and 6 now"). Tests the CEO's **H325** (60%) and Claude's I1133.

**The question:** we know who was on the field from 2016. Can our on-field model fill in 2013-2015 well enough to use? Snap counts start in 2013, so earlier seasons can't be filled.

The bets and the seen-before notes are in the H325 and I1133 rows, written 2026-12-23. They stand.

## The steps
1. **Practice where we know the answer.** Train the shipped design on later seasons only (2019-2024), fill 2016-2018, and score each play's 11 against the truth. Beside it: the ordinary forward map on the seasons it forecasts, and the snap share alone. **Pass:** within 2 points of the forward map's share of right players, offense and defense read apart, and better than the snap share alone.
2. **The hidden-player check.** On 2013-2015 there's no truth, so hide one named player on a play and see if the map still puts him on the field. Do the same on 2016-2018. **Pass:** within 2 points of each other. Named players are the ones near the ball, so report by position.
3. **Which patterns survive?** On 2016-2018 only, read each from the filled plays and from the true ones, and compare: personnel groups by team, pairs who play together, who comes off after a big gain, rotation by drive, snaps by score, on/off numbers. **Keep** those at 0.8 correlation or better **and** no more than 10% off in size. Report the snap-count-only version beside each: a pattern the snap count already gives isn't the model's doing.
4. **Do they hold up in 2013-2015?** Only for the patterns kept in step 3, and only if steps 1 and 2 pass. The CEO's claim is that the older seasons look like the newer ones. Compare 2013-2015 filled with **2016-2018 filled the same way**, never with the truth, so both carry the same errors.

## Traps
- **It repeats what it learned.** A habit seen in filled plays may be the model's own from later seasons. So step 4 needs a check with a planted change: alter a habit in 2016-2018's known plays and snap counts, fill them, and see whether the change survives.
- **Look-ahead.** Filled seasons came from a model that saw later seasons. They may never train a forecast scored on those later seasons.
- **Missing inputs.** Check first that 2013-2015 have the same fields (names, injuries, depth charts, the no-huddle flag). List what's missing before scoring.

## Limits
Free data already on disk, no downloads. 2025 and 2026 are never read. The shipped expert isn't changed: this writes its own scripts and outputs. Verdicts are proposals, since only the CEO closes H325.
