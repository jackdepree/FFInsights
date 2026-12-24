# The pass map's tests: the review (2026-12-23)

The write-up is `RESULTS.md` on branch `claude/pass-map-tests-cf3e61` (8ac7feac, not merged). This page is the strategy chat's check of it. Where they differ, this page stands. My reruns are in [`review/`](review/). No 2025 or 2026 result was read.

## In one line
The map's biggest correction: **the two calls mostly add up. The blitz against a deep throw is the exception, and it's real.** Nothing here improved a forecast.

## What I reran
| Result | What I did | What it says now |
|---|---|---|
| **H313**, a blitz against a deep throw | The same check on 2016-2021, which the tests never used. A blitz is five or more rushers | **It repeats:** -0.13 points a throw (-0.18 to -0.08) on 106,947 fresh throws, against -0.12 in 2022-24. The same direction in all nine seasons, and with no pressure too (-0.13) |
| **H316**, a favoured pair stays favoured with the same QB | Held the play caller fixed, one passer a receiver, 100+ throws both years | **Not shown any more:** +0.54 with the same QB, +0.46 with a new one, gap +0.08 (-0.04 to +0.20). Part of the first gap was thin samples and new play callers |
| **I1121**, his results off script don't travel | Split each season into odd and even games to see the most either could repeat | The habit repeats +0.69 of a possible 0.76. The results repeat +0.30, already all that their noise allows. So it's **too noisy to say** they don't travel. Without scrambles the habit still repeats (+0.54) |

## What I read differently
- **H317: too thin, not failed.** The planted habit it could find was 0.3 points, more than twice how often these pressures happen (0.13% of dropbacks). And sacks, which the hunch is mostly about, have no time recorded.
- **H319: held, small, as worded.** The CEO said play action may manufacture open receivers, and it does (+1.1 points more often uncontested). That this isn't most of its gain was Claude's side question.
- **H316: failed.** The claim is that trust makes the gains. Pairs with 50+ throws together do no better (+0.007 points a target, -0.007 to +0.020).
- **I1119: small and flagged.** On throws alone it isn't clear.

## The answers after review
| Row | Claim | CEO | Claude | Real? | Pays? |
|---|---|---|---|---|---|
| H313 | The two calls together decide first | 60% | 20% | **Held in part:** the calls add up; blitz against deep is a true pairing | not run |
| H314 | The third read is lost | 55% | 40% | **Failed:** checkdowns beat second reads by 0.11 points; scramble drills lose 0.10 | not run |
| H315 | A bad month is bad scheme matchups | 30% | 20% | **Failed,** for the four matchups we can measure | not run |
| H316 | Trust makes the gains | 40% | 35% | **Failed** | no |
| H317 | A pressure inside 1.5 seconds is the center's and QB's miss | 40% | 10% | **Unclear:** too rare to see | not run |
| H318 | Past the sticks the QB owns part of the yards after the catch | 20% | 30% | **Failed:** at the edge of shuffled data | not run |
| H319 | Play action manufactures open receivers | 35% | 75% | **Held, small** | no |
| H320 | Time to throw heavily drives pressure and sacks | 20% | 65%, 35% | **Failed** on "heavily": 7% of pressure, 3% of sacks | not run |
| H321 | The play caller sets the read order | 70% | 45% | **Unclear,** leans the CEO's way: 10 and 16 changes | not run |
| H322 | Outnumbered, a fast pressure is the offense's play caller's | 25% | 15% | **Unclear,** leans against: 65 plays | not run |
| H323 | How a long hold ends shows whose fault it was | 35% | 60%, 25% | **Held in part:** the ending is the QB's habit; the receivers' blame doesn't show | no |
| I1117 | Each call moves a pass on its own | | 85% | Graduated, small: a tenth of the size expected | no |
| I1118 | A bad month is mostly luck and strong opponents | | 70% | Killed: they explain 33%, not half | |
| I1119 | The pair of calls changes the read | | 22% | Graduated, small and flagged | no |
| I1120 | Avoiding pressure travels as well as handling it | | 55% | Closed, too thin: 33 movers | |
| I1121 | Going off script travels, results there don't | | 60% | Graduated in part: the habit does | no |
| I1122 | The QB matters more to pressure on blitzes | | 25% | Closed, too thin | |
| I1123 | The QB's part after the catch is the same on both sides of the sticks | | 70% | Graduated: no difference with catch counts matched | |

**Slumps, the plainest football lesson:** a good offense's worst four games lose about 11 points a game, and putting the same games in random order gives a stretch just as bad.

**The CEO's names, read once.** Josh Allen fits: among the most off script every season and 1st or 2nd in points there. Lamar Jackson fits from 2023, not in 2022. Aaron Rodgers splits his targets unevenly only in 2020. The four quarterbacks named best in stride are all above average past the sticks; two of the three named worst have too few throws.

## Lead for later
**I1147.** Deep throws into a blitz cost points. Do some quarterbacks or play callers keep doing it, and does it cost them the next season? Odds in `IDEAS.md`.

## The case against
Eighteen rows with several readings each: some edge results are luck. The blitz pairing repeats, but it uses the throw he chose. He may throw deep into a blitz when nothing else is there. Charting starts in 2022, so "too thin" isn't "no".
