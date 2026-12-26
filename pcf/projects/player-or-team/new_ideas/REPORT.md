# Fifteen new VOE and WAR ideas: results (I1222 to I1236)

2026-12-25. Rules: [`../NEW_IDEAS.md`](../NEW_IDEAS.md). How it was run: [`METHOD.md`](METHOD.md). Seasons 2016-2024; the 2025 vault wasn't opened.

## Short version
- **Two of 15 held: I1222 and I1225.** Both are about edge and front defenders.
- **Neither paid at team level.** VOE's roster-change test and WAR's weekly gate didn't improve.
- **The simple rule ranked the ideas better than Claude's odds did.** The margin is modest, and 15 ideas is few.
- A link isn't a cause. It says two things go together.

## How to read the numbers
A **link** says how much an ingredient this season adds about a player's job rate next season, once his published VOE value and his one-season rate are known. 0 adds nothing; 1 would be perfect. The range is 90%, from redrawing players 1,000 times. An idea **holds** if that range is clear of zero in the stated direction and it survives a 10% false discovery rate across the 15.

## All 15
| Idea | What | Rank (rule) | Rank (Claude) | Rule forecast | Measured (90% range) | Pairs | Movers (pairs) | Stayers (pairs) | Holds |
|---|---|---|---|---|---|---|---|---|---|
| I1222 | Pressures in the pass-rush value | 1 | 1 | +0.38 | +0.31 (+0.23 to +0.38) | 596 | +0.30 (127) | +0.31 (469) | **yes** |
| I1225 | Pass rush speaks for run defense | 2 | 4 | +0.32 | +0.43 (+0.30 to +0.54) | 290 | +0.36 (50) | +0.44 (240) | **yes** |
| I1234 | Success a dropback | 3 | 4 | +0.24 | +0.01 (-0.10 to +0.11) | 204 | -0.12 (33) | +0.03 (171) | no |
| I1228 | First downs a target | 4 | 9 | +0.22 | +0.09 (+0.02 to +0.15) | 668 | +0.02 (104) | +0.11 (564) | no |
| I1224 | Run stops steady the run value | 5 | 2 | +0.14 | -0.06 (-0.11 to +0.01) | 679 | -0.18 (119) | -0.05 (560) | no |
| I1235 | Sacks taken (more is worse) | 6 | 7 | -0.13 | +0.00 (-0.10 to +0.12) | 204 | +0.22 (33) | -0.04 (171) | no |
| I1227 | Earning throws | 7 | 4 | +0.07 | -0.04 (-0.12 to +0.03) | 586 | -0.25 (98) | -0.01 (488) | no |
| I1231 | Broken tackles in the back's value | 8 | 7 | +0.05 | +0.00 (-0.12 to +0.13) | 178 | +0.23 (35) | -0.09 (143) | no |
| I1232 | Getting stuffed (more is worse) | 9 | 11 | -0.05 | -0.06 (-0.16 to +0.03) | 233 | -0.20 (47) | -0.07 (186) | no |
| I1230 | Drops (more is worse) | 10 | 14 | -0.03 | +0.05 (-0.02 to +0.12) | 505 | +0.22 (79) | +0.01 (426) | no |
| I1229 | Separation | 11 | 11 | +0.00 | +0.00 (-0.07 to +0.06) | 573 | +0.06 (96) | -0.02 (477) | no |
| I1223 | Missed tackles and run defense (more is worse) | 12 | 11 | -0.00 | +0.09 (+0.01 to +0.15) | 467 | +0.22 (92) | +0.06 (375) | no |
| I1233 | Receivers' drops help the QB | 13 | 14 | -0.01 | +0.05 (-0.09 to +0.17) | 154 | +0.05 (28) | +0.09 (126) | no |
| I1226 | Special-teams share (more is worse) | 14 | 7 | +0.01 | -0.04 (-0.07 to +0.00) | 1856 | -0.04 (378) | -0.03 (1478) | no |
| I1236 | Lineman flags (more is worse) | 15 | 14 | +0.01 | +0.04 (-0.01 to +0.08) | 1123 | +0.11 (219) | +0.02 (904) | no |

Movers' ranges are wide; [`results.csv`](results.csv) has them all. Positions one by one are in [`results_positions.csv`](results_positions.csv). The ranking was committed before any test ran; its file and hash are [`ranking.csv`](ranking.csv) and `ranking.sha256`.

## The two that held
| | I1222 pressures → pass rush | I1225 pass rush → run defense |
|---|---|---|
| Link | +0.31 (DL +0.16, LB +0.41) | +0.43 (DL +0.35, LB +0.47) |
| One-season rate alone held (the chain's reading) | +0.31 | +0.42 |
| Next season's squared error, published value plus the ingredient against it alone, 2020-2024 | 8.8% less (3.3 to 14.2) | 15.3% less (0.5 more to 28.8 less) |
| After the results: compared only within the same roster position | +0.22 (+0.17 to +0.29) | +0.39 (+0.25 to +0.51) |

The last row is a football sanity check, added after seeing the results ([`after.py`](after.py)). VOE's linebacker group mixes edge rushers with off-ball linebackers. Part of each link is that mix. Most of it isn't.

I1222 was partly seen before (F112 and the link grid). It's not a fresh discovery.

## Team test
Only I1222 and I1225 were top five and held. The ingredient was added to the value, with a weight fit on earlier seasons only (METHOD, rows 15-16). The published numbers came back first: VOE +11.85% offense and +6.14% defense, WAR's gate +0.069.

| | I1222 | I1225 |
|---|---|---|
| VOE roster-change, defense, 2019-2024 (published +6.14%) | +5.03%: -1.1 points (-3.0 to +0.5) | +5.33%: -0.8 points (-2.7 to +1.1) |
| WAR weekly gate, squared error removed, 2018-2024 | +0.002% (-0.004 to +0.008) | +0.003% (-0.000 to +0.006) |
| Gate WAR's partial r with the new projection (was 0.069) | 0.069 | 0.069 |
| **Pays?** | **no** | **no** |

- **The 2017-2018 reversal check couldn't test either.** With weights from earlier seasons only, no value before 2018 changes. The 2017-2018 rows in [`team.csv`](team.csv) move only because that check fits the column weights on later seasons.
- The published value kept a weight of 1. That may under-weight the ingredient. No other weighting was tried.
- These are team tests on 32 teams a season. A gain that helps single players can be too small to see there. That reason wasn't tested.

## The smallest link the test could find
A planted link of this size was found 8 times in 10.

| Idea | I1222 | I1223 | I1224 | I1225 | I1226 | I1227 | I1228 | I1229 | I1230 | I1231 | I1232 | I1233 | I1234 | I1235 | I1236 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Smallest | 0.11 | 0.12 | 0.10 | 0.13 | 0.06 | 0.11 | 0.09 | 0.12 | 0.11 | 0.18 | 0.16 | 0.20 | 0.18 | 0.19 | 0.08 |

The quarterback and running-back ideas could only have shown a fairly large link. "No" there means "not seen", not "nothing there".

## Was the ranking any good?
Rank agreement with the measured sizes (1 is a perfect order, 0 is random).

| | All 15 | Without I1222 |
|---|---|---|
| Simple rule | 0.40 (0.18 to 0.65) | 0.26 (-0.01 to 0.57) |
| Claude's odds | 0.20 (0.01 to 0.54) | 0.02 (-0.20 to 0.44) |
| Rule minus Claude | +0.20 (+0.01 to +0.28) | +0.24 (+0.01 to +0.34) |
| Share of 1,000 random orders the rule beat | 92% | 79% |
| Top five minus the other ten, rule | +0.16 | +0.10 |
| Top five minus the other ten, Claude | +0.12 | +0.06 |

- In size, not order, the rule was no closer: it missed by 0.089 on average, Claude's middles by 0.082.
- The rule beat Claude's order. It doesn't clearly beat a random order: 92% is short of the usual 95%.
- The ranges come from redrawing players, not ideas. With another 15 ideas the order could easily differ.
- **The rule was bad on three ideas built from the same plays as the job** (I1234, I1235, I1224). These were marked as overlap in advance.

Claude's three predictions:

| Prediction | Odds | What happened |
|---|---|---|
| At least two of the top five hold | 65% | Yes, exactly two |
| The rule's order beats Claude's | 45% | Yes |
| Any idea pays at team level | 25% | No |

Claude's odds expected about 5 holds; 2 held. Its 80% size ranges covered 11 of 15.

## What went against us
- **I1225 was far bigger than expected:** +0.43 against a middle of +0.06 and a top of +0.14.
- **I1224 splits by position, so the pooled number misleads.** Defensive backs +0.33 (+0.22 to +0.41). Linemen -0.18 and linebackers -0.19, both clear of zero the wrong way. It also cut squared error 4.5% (0.6 to 7.8) beside the published value alone, but that reading doesn't hold the one-season rate.
- **I1223 went the wrong way.** More missed tackles went with a *better* next run-defense rate, mostly for linebackers (+0.18). Within roster position the range touches zero. A player who is near more ball carriers may both miss more and stop more; that wasn't tested.
- **I1228 is clear of zero alone but fails the false discovery step** (p 0.026). It added nothing to the walk-forward error.
- **I1234 and I1235 made the walk-forward forecast worse** (5.8% and 6.8% more error; only I1235's range is clear of zero).

## Proposed verdicts
For the strategy chat to check and close. Nothing is logged as a finding here.

| Idea | Real? | Pays? |
|---|---|---|
| I1222 | Held (partly seen before) | No, at team level |
| I1225 | Held | No, at team level |
| I1228 | Not held: small, fails the false discovery step | Not tested at team level |
| I1223 | Not held: wrong direction | Not tested |
| I1224 | Not held pooled: opposite by position | Not tested |
| I1226, I1227, I1229-I1236 | Not held | Not tested |

**Possible follow-ups** (ideas only, seen in these results, so they need a fresh test): run stops for defensive backs alone; whether I1222 and I1225 change who tops the player board, apart from team totals.

## Checks
- The copy of the simple rule gave all 7,661 of its frozen forecasts.
- Planted links came back. Shuffled ingredients gave links near zero.
- Published values rebuilt from plays up to each season only.
- A leak test is in `tests/test_voe_new_ideas.py`.
- One build mistake: the first job-week cache lost some run-defense credits. The rebuild check caught it; this task's own new file was deleted and rebuilt before any result used it.
- Not checked: the offense's expected-points fit was read from VOE's cache, not refit. Nobody outside this session has re-run these results yet.
