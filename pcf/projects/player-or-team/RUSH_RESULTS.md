# A worse rush and the same secondary: results (2026-12-28)

**Short answer.** Behind a worse rush the same defensive backs did give up more: about **0.019 points a throw** and **0.026 a dropback** with sacks in, roughly 0.9 points a game. **But I can't call it shown.** Both checks that had to read zero moved, so coaches pick who rushes for the spot, and by the rules written first the answer is **unclear**. Who suffers most (slot, outside, safety) and the tell of a carried secondary are both **"can't see it"** (closed unclear, 2026-12-29).

Rules written before any result: [`RUSH_RULES.md`](RUSH_RULES.md). Code: [`rush_secondary/`](rush_secondary/). Outputs: `data/interim/rush_secondary/`.

**"One step"** below means from a good rush to a bad one among the men who play: about 1.4 points less of hits and sacks, or 1.9 points less pressure. That is about the size of one star lineman sitting (F1190). The rush is rated by VOE's pass-rush value from the season before, so the test covers **2017-2024** (2016 has no season before).

## One row per claim

| Claim | Planted check: found (false alarms) | Number (90% range) | Verdict | Claude's odds before |
|---|---|---|---|---|
| I1671: more points a throw behind a worse rush | 70% at +0.015 (8%) | **+0.019** (+0.008 to +0.029) a throw | **Unclear**: two must-be-zero checks moved | 35% the check passes (it did); if seen, 80% a worse rush hurts |
| Same, sacks in, a dropback | 94% at +0.02 (10%) | +0.026 (+0.015 to +0.036) | Reported apart | 0.02 (80% 0 to 0.05) |
| Same, completion over expected | 100% at +1 point (9%) | +0.66 points (+0.28 to +1.03) | Reported | none |
| Same, depth of throw | 100% at +0.3 yards (12%) | +0.07 yards (-0.02 to +0.16) | No change seen | none |
| First stage: the rating moves the rush | none | hit or sack -1.4 points (-1.7 to -1.1); pressure 2023-24 -1.9 (-2.6 to -1.2) | Passed | none |
| Must be zero: shotgun | none | **-1.7 points** (-2.1 to -1.4), level 82% | **Failed** | none |
| Must be zero: points on the play before | none | **+0.020** (+0.015 to +0.025) | **Failed** | none |
| H413: slot worse than outside, outside worse than safety | **2%** for both gaps (25% and 9% each) | closed | **Can't see it** | 15% the whole order |
| H414: tell teams slip more next season | **54%** at 8 yards (9%) | closed | **Can't see it** | 55% they slip more; 25% shown to be the rush |
| H414: the slip is bigger where sacks fell | **12%** (12%) | closed | **Can't see it** | part of the 25% |
| I1673: their low yards are fewer plays faced more than sacks (corrected after review) | none | fewer dropbacks +15.5, sacks +5.4 yards a game; difference +10 (+5 to +15) | **Held** | 50%; share 55% (80% 25 to 80). Measured 74% |

## Part 1: what the failed checks mean
- **Shotgun.** Behind the worse rush the offense lines up under center more. The offense may answer who came on, or coaches send backups on for run-like spots that down and distance don't show.
- **The play before.** After the offense gains, the worse rush is more often on the next play. **This check was badly built, by me:** the rush on the play before is often the same men, so the effect itself leaks into it. I did not see that when I wrote the rules.

**Second look** (labelled; it moves no verdict). On the 146,000 dropbacks with a play before:

| Also held | Points a throw, per step | Points a dropback | Completion over expected |
|---|---|---|---|
| Nothing more | +0.015 (+0.003 to +0.027) | +0.023 (+0.012 to +0.035) | +0.57 (+0.16 to +0.98) |
| The rush on the play before | +0.014 (-0.000 to +0.028) | +0.026 (+0.013 to +0.039) | +0.49 (+0.02 to +0.95) |
| That, the points on the play before, and shotgun | +0.015 (+0.001 to +0.030) | +0.027 (+0.014 to +0.041) | +0.42 (-0.05 to +0.88) |

Holding what tripped the checks leaves the number about where it was. But with the rush on the play before held, the check gets **bigger** (+0.084), not smaller: which men come on depends strongly on what just happened. I can hold what I can see of that, not the rest (fatigue, a plan, an injury scare).

## Part 2: who suffers
**The stand-in failed.** In the 721 team-weeks whose depth chart names a nickel corner, that man is credited on only **10%** of short-middle throws (25% was needed). His own work is 15.0% short middle against 10.1% for outside corners, 1.48 times (1.5 was needed). Short-middle throws are spread over linebackers (27%), safeties (22%) and others. So a throw's place can't stand for the slot corner. The planted check agrees: both gaps would be found 2% of the time.

**3.5 seconds and more** (a description, five or more defensive backs, 2017-2024; long throws are not handed out by chance):

| Place | Points a throw: quick, long | Completion over expected: quick, long |
|---|---|---|
| Short middle | +0.17, +0.04 | -0.2, -3.9 |
| Short outside | +0.06, -0.17 | +1.0, -6.4 |
| Deep | +0.28, +0.33 | -1.7, +2.4 |

Only deep throws do better for the offense when held long (+0.05 points, -0.00 to +0.11). Short throws held long are the ones where nobody was open, so this says nothing about who the late rush hurts.

## Part 3: the tell
247 top-10 pass defenses with a next season, 28 of them fit the tell. Too few for an 8-yard slip (found 54%), and only 6 of the 28 did not lose sack rate, so "it was the rush" can't be seen at all.

**Where their low yards come from** (net passing yards a game below the league; **corrected after review**). The first split counted throws faced, so the throws a sack takes away were booked as "fewer throws" and sacks showed only their 1.4 yards lost. This one counts dropbacks faced (throws plus sacks) and gives sacks both ([`split_dropbacks.py`](rush_secondary/split_dropbacks.py)):

| | Below average | Fewer dropbacks faced | Fewer yards a throw | Sacks |
|---|---|---|---|---|
| Tell teams | 20.4 | +15.5 | -0.4 | +5.4 |
| Other top 10 | 26.4 | +7.1 | +16.4 | +2.9 |

The tell teams' ranking is mostly **dropbacks they never faced**. Sacks give them 5.4 yards (4.4 to 6.4), about a quarter. They trail a bit more (37% of snaps against 32%).

**The CEO's four** (all four fit the tell; picked with their results known, so left out of both groups):

| Team | Yards below league | From fewer dropbacks, a throw, sacks | Next season, against the league |
|---|---|---|---|
| 2018 Cardinals | 34 | +15, +8, +11 | 81 yards worse |
| 2021 Bears | 37 | +36, -14, +15 | 37 worse |
| 2021 49ers | 22 | +11, 0, +11 | 26 worse |
| 2024 Giants | 7 | +18, -17, +6 | 2025 is closed |

All three with a next season got worse and lost sack rate. Any top-10 team tends to give yards back, and these three were chosen, so this is not evidence for the tell.

## Rebuilt
In separate code ([`rebuild.py`](rush_secondary/rebuild.py), [`standin_rebuild.py`](rush_secondary/standin_rebuild.py)): hit or sack -0.0143, points a throw +0.0186, a dropback +0.0258, shotgun -0.0172, play before +0.0199, all matching. Part 3 from the nflverse weekly team file instead of play-by-play: 28 tell teams, 20.4 yards below, throws +19.5, sacks lost yards +1.4 (the first, uncorrected split; the rebuild first read 20.0 because the team file has a row with no opponent, now dropped). The stand-in counts match exactly. The "can't see it" shares also match a paper check from each shuffled spread (Part 1 about 75%, H413 about 25% a gap, H414 about 54%).

One fix made before any Part 3 number was opened: my planted-check code used too narrow a range on half its draws. It read 56% found; fixed, 54%.

## The case against
- **The Part 1 number may be all selection.** The checks show coaches and offenses reacting to who is on. A rush that comes on after big gains, with tired defensive backs, would look just like this.
- **A worse rush means fewer sacks,** so its throws include some that would have been sacks. That should push points a throw the other way or muddy it.
- **The range on points a throw clears zero by about a third of its width**, and the check finds a real effect of this size only 7 times in 10.
- **I1673's "fewer dropbacks"** could partly be the rush's own work (quick stops mean fewer drives that pass). The split gives sacks only the throws they take away directly.

## What I'd doubt
That the 0.019 is the rush's doing. I'd put it at **55%** that most of it is real, given that holding the visible selection barely moved it and it sits near the size expected. A cleaner test uses rushers who are out **before kickoff** (I1680).

## Verdicts: both **Unclear (can't see it)**
H413 and H414, closed as proposed 2026-12-29 (W39) after the CEO's next reply: "Yes retry half each with the average qb set back to zero. What should we work on next?".
- **H413: can't see it.** Free data can't tell a slot corner from an outside one by where the ball went, and the gaps expected are too small to find.
- **H414: can't see it.** Too few teams fit the tell. Beside it, and not the hunch itself: their low yardage is mostly dropbacks never faced, with sacks about a quarter (I1673, corrected after review).
