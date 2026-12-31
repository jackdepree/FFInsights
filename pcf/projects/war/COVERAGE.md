# Who covered whom: rating corners on real coverage (2026-12-28)

**Results (2026-12-28):** [`coverage/RESULTS.md`](coverage/RESULTS.md). The table names the right man on 37% of known throws, the five corner claims could not be tested, and sacks do come easier when the offense must pass.

## The CEO's idea, in short
Find a one-time set that says who covered whom, learn the pattern, fill in the other years, then judge corners on yards per coverage snap and completion percentage over expected, "because that's what a true top tier cornerback actually provides."

The four claims are H400 to H404 in [`HUNCHES.md`](../HUNCHES.md), word for word. Their view of two split players: Jordan Poyer in 2023 "was aging and declining and not very good" (WAR 95th percentile, VOE 5th); Jaire Alexander in 2022 "was basically the best cornerback in the league" (WAR 6th, VOE 98th). VOE agrees with the CEO on both. Two hand-picked players, so a lead, not a verdict.

## What we already hold, live and free
| Data | Years | What it gives |
|---|---|---|
| Pro Football Reference, by defender and game | 2018 on | Throws at him, catches, yards, touchdowns. The throws charged to defenders come to 99% to 104% of all targets |
| Who was on the field | 2016 on (after the season from 2023) | Coverage snaps |
| Coverage call, man or zone | 2018 on | Single-high man against two-high zone, per play |
| Time to throw | 2016 on | Quick throws against 3 seconds or more |
| Play-by-play names | all | The tackler on about 90% of catches; the defender on 36% to 40% of incompletions |

**Yards and targets per coverage snap can be computed now, 2018 on, with no download.** Splitting them by coverage call or time to throw needs each throw's defender, which is step 1.

## The labelled set
**Dropped 2026-12-28:** the CEO leans against Kaggle ("it won't really add anything for us because it's non-commercial"). What we could make ourselves instead: [`OWN_DATA.md`](OWN_DATA.md). Kept below for the record.

**Big Data Bowl 2025** (Kaggle, read 2026-12-28 without signing in). Its player-by-play file has `pff_defensiveCoverageAssignment`, `pff_primaryDefensiveCoverageMatchupNflId` and a secondary matchup: who each defender covered. It also has routes, and every player's position from before the snap. Its ids join to our play-by-play. Seasons: 2022, weeks 1 to 9 per an earlier summary; check on opening. The 2021 edition has every pass play of 2018 with positions, but its page lists no matchup label.

**How well it can be guessed:** the NFL's researchers name a defender's receiver correctly 75% of the time from the last 3 seconds before the snap, and 89% with the play itself ([paper](https://arxiv.org/html/2603.25901v1)). They had positions. We don't have positions in the other years, so ours will be worse.

## The limit
The CEO's rule (2026-12-26) and the contest's non-commercial terms keep this file out of production. A model trained on it and used to fill in other years would put it in. So the filling-in is learned from our own data, and the labelled file only grades it.

## Plan
1. **Charge each throw to a defender (I1599),** 2018 on, from our data alone: the men on the field, the names in the play-by-play, and totals that must match each defender's game line.
2. **Grade it** by hiding defenders we do know and guessing them, and ask what better accuracy would be worth (I1621). Known defenders are not a fair sample of unknown ones, so the grade says so; a hand-labelled sample may follow ([`OWN_DATA.md`](OWN_DATA.md)).
3. **Rate corners** by yards and targets per coverage snap and completion over expected, then test H400 to H404.
4. **Hand it over:** VOE could take the corner's own result; WAR keeps points with him on the field.

## What we already know (seen before the odds)
- A defender's targets per pass snap, against his group, repeat 0.80 from season to season (0.57 within corners and each safety spot), and movers keep 96%. His yards per target, given depth, has no real spread. It added nothing clear to VOE's defense (F591).
- A corner's share of throws on his side repeats 0.33, and doesn't forecast (I822).
- Charging receivers for checkdowns told us nothing once the team's habit was removed (F1570, unmerged branch). H402 is the same logic for the defense, so the caller's and quarterback's habits must come off first.

## The first results, and the strategy chat's recheck (2026-12-28)

The session's results sit on the branch `claude/coverage-hunches-3d858e` (`war/coverage/RESULTS.md`), not merged. Two rechecks here, made after seeing its answers, so they explain and don't decide. Code: [`coverage_review/`](coverage_review/).

**The throw table (I1599) failed its 70% bet at 36.6%, but unevenly.** Where the known man was a corner, its first guess is right 55% of the time and one of its first two 78%; a corner on a wide receiver, 59% and 82%. Safeties 23%, linebackers 26%, linemen 4% (batted balls). My count over all of them is 35.3%, a little under the session's 36.6%; the difference isn't traced. These splits are by who the man turned out to be, which nobody knows beforehand, and only on incompletions a defender reached.

**Sacks when the offense must pass (H394): +2.90 per 100 dropbacks, matched. With down and distance also the same, +0.78** (95% +0.48 to +1.09; by season +1.08, +1.09, +0.08, +0.77, -0.07, +0.22, +1.44, +0.73, +1.63). About three quarters of the gap comes with the down and distance themselves: third and long. What is left is the score and the clock. The claim holds as the CEO worded it (pass chance above 80%); the size to quote for "the defense knows it's coming" is the smaller one, and neither is proof of cause.

**Hand charting.** The session advises against charting to rate corners: Pro Football Reference already has each corner's season totals, and a few hundred notes can't fix the table. Agreed. The CEO's pilot goes ahead for what no free source has: deep help, and whose play it was.
