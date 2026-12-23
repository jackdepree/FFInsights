# The game simulator, round two (2026-12-23)

Plan: `PLAN2.md`. Rules fixed before any run: [`explore/MEASURES2.md`](explore/MEASURES2.md) (commit e0b5e265). Code and outputs: `explore/` (`run2.py`, `split.py`, `ideas2.py`, `games2.py`, `tells.py`, `round2/`). Round one: [`EXPLORATION.md`](EXPLORATION.md).

## The answer
- **The simulator is much closer, and not there yet.** On 2019-2024 it has **11 clear misses of 40**, against 25 for round one's two-team version and 21 for the no-team one. On 2012-2018, where every choice was made: 6 against 23 and 21.
- **One check passes on 2019-2024 (Late game)**; on 2012-2018, two (Big plays and turnovers, Late game).
- **Three fixes kept:** late plays by the exact clock, recent seasons counting more, offense and defense ratings.
- **Still giving games away:** margins too wide, too few 7-point wins, totals that vary too little.
- **2019-2024 is a second look, not a fresh test.** Round one's results there shaped the plan.

A luck unit is how much the real number moves if the same real games are redrawn. A clear miss is more than 3 of them.

## Clear misses, fix by fix (2012-2018)
Each row adds to the last kept one; rows in brackets are the other settings tried. h is how much each season back is worth.

| | Scores (6) | Comebacks (10) | Drives (10) | Big plays, TOs (8) | Late game (6) | Clear of 40 | Average miss | |
|---|---|---|---|---|---|---|---|---|
| Round one A (no teams) | 4 | 0 | 9 | 5 | 3 | **21** | 3.68 |  |
| Round one B (two teams) | 6 | 0 | 9 | 5 | 3 | **23** | 4.04 | start |
| + 1 exact clock, 10 plays a cell | 6 | 0 | 7 | 5 | 2 | **20** | 3.46 | **kept** |
| (1 with 25 plays) | 6 | 1 | 7 | 6 | 3 | **23** | 3.67 |  |
| (+ 2, h 0.8) | 6 | 0 | 7 | 5 | 2 | **20** | 3.12 |  |
| (+ 2, h 0.6) | 5 | 0 | 7 | 3 | 2 | **17** | 2.77 |  |
| + 2 recent seasons, h 0.4 | 5 | 0 | 5 | 2 | 0 | **12** | 2.44 | **kept** |
| + 3 softer tilt | 3 | 0 | 5 | 2 | 2 | **12** | 2.12 | out: Late game worse |
| (+ 4, shared, half) | 5 | 0 | 4 | 2 | 0 | **11** | 2.30 |  |
| + 4 ratings, shared, full | 4 | 0 | 2 | 0 | 0 | **6** | 2.14 | **kept** |
| (+ 4, split, half) | 6 | 0 | 4 | 1 | 1 | **12** | 2.66 |  |
| (+ 4, split, full) | 5 | 4 | 4 | 0 | 1 | **14** | 2.92 |  |
| + 5 pull-back after halftime | 4 | 0 | 2 | 1 | 0 | **7** | 1.82 | out: one more clear miss |
| + I1131 inside the own 5 | 4 | 0 | 2 | 1 | 0 | **7** | 2.19 | out: one more clear miss |

What each kept fix did:
1. **Exact clock** (23 to 20): leader's seconds a play, missed kicks, drives a game and drives dying at the half moved toward real.
2. **Recent seasons** (20 to 12), h = 0.4: turnovers, big plays, no-huddle and leader's run share came inside. In effect the draw now leans on the last two seasons.
3. **Ratings** (12 to 6): touchdowns, plays and minutes a drive, big-play bunching and total points came in. Both sides' tilt rises with the two teams' combined offense-against-defense. The "split" form, which also moves the margin, made margins much worse (14 units on average margin at full strength).

The two left out near the end:
- **Fix 5** closed the give-back (fake -0.094 against real -0.099) and lowered the average miss from 2.14 to 1.82, but big-play bunching went from 2.8 to 3.2 units.
- **I1131** fixed its own tell, but "6+ big plays" went from 2.6 to 3.1 units.
- Both sit close to the line. Over five seeds the kept setup has 6, 9, 6, 6, 6 clear misses (mean 6.6); each rejected one averages 7.6. So they stay out, by a small margin.
- **Fix 3** lowered the average miss but added two late-game misses. It also set the team tilt to zero in 2012 and 2015 and near zero in 2013: the fake games already vary too much for Elo's gap to have room.

## The second look: 2019-2024
| | Scores (6) | Comebacks (10) | Drives (10) | Big plays, TOs (8) | Late game (6) | Clear of 40 | Average miss | |
|---|---|---|---|---|---|---|---|---|
| Round one A | 1 | 0 | 9 | 5 | 6 | **21** | 3.81 |  |
| Round one B | 5 | 0 | 9 | 5 | 6 | **25** | 4.13 |  |
| Round two | 4 | 0 | 6 | 1 | 0 | **11** | 2.20 |  |

Round two at seeds 1-4: 12, 11, 11, 12 clear misses. Round one's counts match the plan's (B 25, A 21).

## The checks and the planted mistakes (round two)
| Check | Planted mistake | Caught (units), 2012-18 / 2019-24 | Clear misses | Verdict 2012-18 / 2019-24 |
|---|---|---|---|---|
| Scores | a good or bad day | **no** (1.9) / **no** (1.7) | 4 / 4 | fail / fail |
| Comebacks | a good or bad day | **no** (0.5) / **no** (0.7) | 0 / 0 | fail / fail |
| Drives | turnovers 20% up | yes (14.4) / yes (11.6) | 2 / 6 | fail / fail |
| Big plays and turnovers | turnovers 20% up | yes (15.0) / yes (12.4) | 0 / 1 | pass / fail |
| Late game | leaders using 15% less clock | yes (26.8) / yes (23.8) | 0 / 0 | pass / pass |

**The yardstick still can't see a good or bad day** of 0.05 a play, so Scores and Comebacks can't pass whatever they score. Comebacks has no clear miss in either window.

## The 40 measures, 2019-2024 (1,599 real games)
Bold is a clear miss.

| Measure | Real | Round one A | Round one B | Round two | Round two miss |
|---|---|---|---|---|---|
| total points | 45.68 | 45.27 | 45.38 | 44.99 | -2.0 |
| spread of totals | 13.76 | **12.90** | **12.86** | **12.98** | -3.2 |
| average margin | 11.17 | 11.43 | **12.44** | **12.17** | +4.3 |
| won by 3 | 0.139 | 0.117 | **0.109** | 0.131 | -0.9 |
| won by 7 | 0.081 | 0.062 | **0.058** | **0.058** | -3.3 |
| won by 17+ | 0.258 | 0.255 | **0.296** | **0.299** | +3.7 |
| comeback from 3+ (halftime) | 0.210 | 0.202 | 0.188 | 0.191 | -1.8 |
| comeback from 7+ (halftime) | 0.132 | 0.132 | 0.120 | 0.122 | -0.9 |
| comeback from 10+ (halftime) | 0.096 | 0.091 | 0.081 | 0.084 | -1.1 |
| comeback from 14+ (halftime) | 0.064 | 0.049 | 0.041 | 0.042 | -1.7 |
| comeback from 17+ (halftime) | 0.038 | 0.029 | 0.023 | 0.025 | -1.1 |
| comeback from 3+ (after Q3) | 0.146 | 0.144 | 0.132 | 0.136 | -1.0 |
| comeback from 7+ (after Q3) | 0.078 | 0.080 | 0.071 | 0.076 | -0.2 |
| comeback from 10+ (after Q3) | 0.045 | 0.050 | 0.043 | 0.047 | +0.2 |
| comeback from 14+ (after Q3) | 0.026 | 0.020 | 0.016 | 0.018 | -1.2 |
| comeback from 17+ (after Q3) | 0.012 | 0.009 | 0.007 | 0.008 | -0.7 |
| drive ends: touchdown | 0.224 | **0.210** | **0.211** | **0.216** | -3.1 |
| field goal | 0.151 | **0.142** | **0.141** | 0.146 | -2.4 |
| missed kick | 0.028 | **0.023** | **0.023** | 0.026 | -1.8 |
| punt | 0.358 | **0.381** | **0.381** | **0.368** | +3.5 |
| turnover | 0.116 | 0.119 | 0.118 | 0.116 | +0.3 |
| on downs | 0.052 | **0.045** | **0.045** | 0.052 | -0.2 |
| half runs out | 0.070 | **0.078** | **0.078** | **0.074** | +6.1 |
| plays a drive | 5.81 | **5.65** | **5.64** | **5.71** | -5.3 |
| minutes a drive | 2.76 | **2.64** | **2.63** | **2.71** | -4.9 |
| drives a game | 21.76 | **22.73** | **22.75** | **22.12** | +4.6 |
| big plays a side | 3.69 | **3.83** | **3.81** | 3.70 | +0.3 |
| big plays bunching | 1.027 | **0.863** | **0.882** | **0.905** | -4.7 |
| no big play | 0.029 | **0.016** | **0.018** | 0.021 | -2.7 |
| 6+ big plays | 0.174 | 0.174 | 0.175 | 0.161 | -1.9 |
| turnovers a side | 1.306 | **1.391** | **1.391** | 1.329 | +1.2 |
| turnovers bunching | 1.060 | 1.110 | 1.127 | 1.128 | +2.7 |
| no turnover | 0.282 | 0.271 | 0.273 | 0.289 | +0.9 |
| 3+ turnovers | 0.154 | **0.175** | **0.176** | 0.161 | +1.1 |
| leader run share | 0.716 | **0.696** | **0.701** | 0.720 | +1.1 |
| leader no-huddle | 0.018 | **0.029** | **0.028** | 0.014 | -2.4 |
| leader seconds a play | 27.88 | **26.21** | **26.41** | 27.47 | -2.5 |
| trailer run share | 0.228 | **0.209** | **0.207** | 0.218 | -2.6 |
| trailer no-huddle | 0.242 | **0.219** | **0.223** | 0.228 | -3.0 |
| trailer seconds a play | 19.03 | **18.61** | **18.60** | 19.18 | +1.2 |

## The 40 measures, 2012-2018 (1,792 real games)
| Measure | Real | Round one A | Round one B | Round two | Round two miss |
|---|---|---|---|---|---|
| total points | 45.54 | **43.55** | **43.73** | 44.60 | -2.8 |
| spread of totals | 14.00 | **12.95** | **12.97** | **13.15** | -3.5 |
| average margin | 11.47 | 12.10 | **13.08** | **12.68** | +5.6 |
| won by 3 | 0.146 | **0.114** | **0.105** | 0.126 | -2.5 |
| won by 7 | 0.089 | **0.066** | **0.063** | **0.062** | -3.9 |
| won by 17+ | 0.256 | 0.284 | **0.321** | **0.313** | +5.6 |
| comeback from 3+ (halftime) | 0.210 | 0.208 | 0.195 | 0.199 | -1.0 |
| comeback from 7+ (halftime) | 0.138 | 0.137 | 0.127 | 0.129 | -0.8 |
| comeback from 10+ (halftime) | 0.103 | 0.092 | 0.084 | 0.087 | -1.5 |
| comeback from 14+ (halftime) | 0.066 | 0.049 | 0.044 | 0.045 | -1.7 |
| comeback from 17+ (halftime) | 0.057 | 0.029 | 0.024 | 0.026 | -2.2 |
| comeback from 3+ (after Q3) | 0.150 | 0.143 | 0.133 | 0.137 | -1.4 |
| comeback from 7+ (after Q3) | 0.092 | 0.076 | 0.069 | 0.073 | -2.2 |
| comeback from 10+ (after Q3) | 0.061 | 0.045 | 0.040 | 0.044 | -2.0 |
| comeback from 14+ (after Q3) | 0.022 | 0.017 | 0.015 | 0.017 | -0.9 |
| comeback from 17+ (after Q3) | 0.007 | 0.008 | 0.007 | 0.007 | +0.0 |
| drive ends: touchdown | 0.204 | **0.189** | **0.190** | 0.198 | -2.8 |
| field goal | 0.143 | **0.134** | **0.133** | 0.139 | -2.5 |
| missed kick | 0.026 | **0.023** | **0.023** | 0.025 | -1.3 |
| punt | 0.400 | 0.407 | 0.406 | 0.401 | +0.7 |
| turnover | 0.122 | **0.132** | **0.132** | 0.124 | +1.3 |
| on downs | 0.035 | **0.038** | **0.039** | **0.039** | +3.6 |
| half runs out | 0.068 | **0.075** | **0.075** | **0.072** | +7.4 |
| plays a drive | 5.56 | **5.47** | **5.47** | 5.51 | -2.8 |
| minutes a drive | 2.61 | **2.54** | **2.54** | 2.59 | -2.4 |
| drives a game | 23.04 | **23.56** | **23.56** | 23.16 | +1.6 |
| big plays a side | 3.82 | 3.78 | 3.76 | 3.79 | -1.0 |
| big plays bunching | 0.951 | **0.872** | **0.881** | 0.889 | -2.8 |
| no big play | 0.022 | 0.018 | 0.019 | 0.019 | -1.4 |
| 6+ big plays | 0.189 | **0.168** | **0.168** | 0.172 | -2.6 |
| turnovers a side | 1.448 | **1.594** | **1.596** | 1.475 | +1.3 |
| turnovers bunching | 1.117 | 1.138 | 1.155 | 1.157 | +1.5 |
| no turnover | 0.261 | **0.228** | **0.231** | 0.258 | -0.5 |
| 3+ turnovers | 0.192 | **0.225** | **0.226** | 0.197 | +0.9 |
| leader run share | 0.723 | 0.714 | 0.718 | 0.734 | +2.7 |
| leader no-huddle | 0.026 | 0.026 | 0.025 | 0.025 | -0.6 |
| leader seconds a play | 27.82 | **26.51** | **26.69** | 27.50 | -2.2 |
| trailer run share | 0.189 | **0.204** | **0.203** | 0.190 | +0.5 |
| trailer no-huddle | 0.210 | **0.166** | **0.168** | 0.195 | -2.8 |
| trailer seconds a play | 18.49 | 18.34 | 18.29 | 18.58 | +0.8 |

## Why do leads shrink after halftime?
A side that beats Elo's expectation by 10 points at halftime gives back about 1 point in the second half. The fake games of the kept simulator give back 0.2 on 2019-2024 and 0.9 on 2012-2018.

**2012-2018**

| Part (give-back per point of first-half surprise) | Real | Fake | Real less fake [95%] | Share [95%] |
|---|---|---|---|---|
| **all of it** | -0.099 | -0.094 | -0.005 [-0.050, +0.037] |  |
| leader's offense scores less | -0.048 | -0.043 | -0.005 [-0.027, +0.018] | 94% [-296, 428] |
| leader's defense allows more | -0.051 | -0.051 | -0.000 [-0.028, +0.025] | 6% [-328, 396] |
| offense: calls | -0.028 | -0.025 | -0.004 [-0.008, +0.001] | 68% [-229, 310] |
| offense: how well plays work | -0.008 | +0.000 | -0.009 [-0.035, +0.016] | 167% [-516, 640] |
| offense: kicks, returns, field position | -0.011 | -0.018 | +0.007 [-0.007, +0.022] | -141% [-690, 551] |
| defense: calls faced | -0.027 | -0.025 | -0.003 [-0.008, +0.002] | 50% [-177, 228] |
| defense: how well plays work | +0.004 | -0.005 | +0.009 [-0.023, +0.041] | -164% [-766, 865] |
| defense: kicks, returns, field position | -0.028 | -0.021 | -0.006 [-0.022, +0.010] | 121% [-591, 487] |

**2019-2024**

| Part (give-back per point of first-half surprise) | Real | Fake | Real less fake [95%] | Share [95%] |
|---|---|---|---|---|
| **all of it** | -0.112 | -0.020 | -0.092 [-0.138, -0.043] |  |
| leader's offense scores less | -0.060 | -0.015 | -0.045 [-0.070, -0.020] | 49% [33, 68] |
| leader's defense allows more | -0.052 | -0.005 | -0.047 [-0.077, -0.017] | 51% [32, 67] |
| offense: calls | -0.017 | -0.016 | -0.001 [-0.006, +0.003] | 1% [-4, 7] |
| offense: how well plays work | -0.012 | +0.032 | -0.043 [-0.071, -0.013] | 47% [22, 70] |
| offense: kicks, returns, field position | -0.031 | -0.030 | -0.000 [-0.017, +0.015] | 1% [-18, 25] |
| defense: calls faced | -0.017 | -0.015 | -0.002 [-0.007, +0.003] | 2% [-4, 8] |
| defense: how well plays work | -0.008 | +0.043 | -0.051 [-0.084, -0.019] | 55% [32, 78] |
| defense: kicks, returns, field position | -0.027 | -0.033 | +0.006 [-0.010, +0.021] | -6% [-26, 13] |

**The planted check**, a fake give-back of 0.12 put in by hand:

| Planted 0.12 give-back | Total found | Leader's offense | Leader's defense | Offense: how well | Defense: how well |
|---|---|---|---|---|---|
| all in the leader's offense, 2012-18 | -0.098 | -0.056 | -0.042 | -0.078 | -0.038 |
| all in the other side's offense, 2012-18 | -0.126 | -0.050 | -0.076 | -0.041 | -0.094 |
| all in the leader's offense, 2019-24 | -0.103 | -0.059 | -0.044 | -0.080 | -0.043 |
| all in the other side's offense, 2019-24 | -0.128 | -0.049 | -0.079 | -0.044 | -0.096 |

- **The size is recovered** (about 0.10 to 0.13 for 0.12).
- **Calls against how well they work is recovered:** the planted one shows in how well plays work, not in calls. So the real result holds: the missing give-back is **the same calls working worse for the leader**, not different calls. The fake games already change calls as real ones do.
- **Offense against defense is not recovered.** A give-back planted only in the leader's offense reads about 57/43; planted only in the other side's offense, about 40/60. One side's worse offense changes the other's field position and chances. The real 49/51 sits between the two and can't tell them apart. **I1135 is unclear.**

## The pasted ideas
| Idea, effect on 2012-2018 | Real | Kept simulator | Miss (units) |
|---|---|---|---|
| I1124 passes for no gain, down 9+ vs 1-8 (Q4) | -3.2 pts | -2.7 pts | +0.8 |
| I1124 passes of 20+, down 9+ vs 1-8 (Q4) | -1.5 pts | -1.4 pts | +0.4 |
| I1129 turnovers a pass, down 9+ vs 1-8 (Q4) | -0.8 pts | -0.5 pts | +1.1 |
| I1131 pass share, own 1-5 vs own 16-30 | -14.3 pts | -4.4 pts | +9.4 |
| I1131 passes of 20+, own 1-5 vs own 16-30 | -0.4 pts | -0.4 pts | +0.0 |
| I1131 turnovers a snap, own 1-5 vs own 16-30 | -0.0 pts | -0.1 pts | -0.2 |

- **I1124 and I1129** (trailing late): already in the draw.
- **I1131** (inside the own 5): real and large. Real offenses pass 14 points less often there than from their own 16-30; the kept simulator only 4. A cell of its own gets 14. Left out by the keep rule; worth putting back in a build.
- **Not tried, no check looks at them:** I1125 (no-huddle narrows the menu), I1126 (the dropbacks after a sack), I1127 (protection tiring), I1128 (runs setting up play action), I1130 (road false starts).

## Five new fake games
[`explore/GAMES2.md`](explore/GAMES2.md): 2024 matchups picked at random, each played once: NO 30-28 CAR, DAL 6-12 NO, LAC 25-24 BAL, ATL 35-38 LAC, BAL 21-6 PHI.

## What still gives them away
**In the numbers (2019-2024, fake against real):**
- Margins average 12.2 against 11.2; 17+ wins 30% against 26%.
- 7-point wins 5.8% against 8.1%.
- Totals spread 13.0 against 13.8.
- Drives: 22.1 a game against 21.8, shorter, with more punts and more dying at the half.
- Big plays bunch too little by team-game.

**Reading the games** (counted on 2019-2024 afterwards, not checks):
- A spike that uses up the half with more than 10 seconds left: 1.2% of fake spikes, none of 231 real ones.
- A punt from the opponent's 30 or closer: 0.6% of fourth downs there against 0.1%. Game 2 has one.
- Some fourth downs look odd (4th-and-10 gone for from one's own 40), but across all games the rate matches real.
- No players, no quarter breaks, and "pass, nothing gained" for every incompletion.

## Bets
| Row | Claim | Claude's odds | Result |
|---|---|---|---|
| I1134 | B's clear misses on 2019-2024 reach 12 or fewer | 40%; middle 14 (80% 8 to 21) | **Held:** 11. Close: seeds give 11 or 12 |
| I1135 | Most of the give-back is the leader's offense scoring less | 55%; share 55% (80% 30 to 80%) | **Unclear:** 49% on 2019-2024, and the split fails its planted check |
| Fix 1 kept | | 75% | yes |
| Fix 2 kept | | 65% | yes |
| Fix 3 kept | | 70% | no |
| Fix 4 kept | | 50% | yes |
| Fix 5 kept | | 25% | no |

## The case against
- **The second window isn't clean.** Its misses shaped the plan.
- **It does worse there:** 11 clear misses against 6 where the fixes were chosen. Some of the gain was fitted to 2012-2018.
- **Two settings sit at the edge of what was tried** (h = 0.4, rating strength 1). Better values may lie beyond, or the grid may be chasing noise.
- **The line at 3 units is sharp.** Seeds alone move 2012-2018 between 6 and 9. Fix 5 and I1131 were decided inside that noise.
- **The ratings were judged on totals and drives, not on forecasting.** Nothing here says they predict a game.
- **Fewer misses isn't realism.** A person reading a box score would still miss things no check counts, and might not notice several that do.

## Go or no-go
**Go for a build** (my recommendation; the CEO's call), as a game-maker and not yet as a forecaster. There is plainly signal: most of round one's misses closed with three simple changes. It doesn't yet meet the plan's bar (one check of five). A build should take, in order: the margin's spread (the pull-back with a softer tilt, tried together), the half's end, the inside-the-5 cell, and a check that can see a good or bad day.

## Technical calls
- Luck units from 2,000 redraws of the window's real games.
- A kept fix needed fewer clear misses, or a tie with average miss down 0.10, and no check worse.
- Fix 3's softening is worked out from the spread of the season's own matchups (gaps and ratings, no results of the game being played), with the target spread from the six seasons before.
- Ratings use games from earlier weeks and the season before only.
- Fix 5's pull-back used one rate across seasons.
- The give-back's split is by points; no-yard passes stand in for incompletions in the idea checks.
- The app restarted during the 2019-2024 run, before it wrote any number. It was rerun from the committed code.

## Proposed rows (nothing shared was edited; ids for the strategy chat)
- **IDEAS:** I1134 graduated (held). I1135 unclear. I1131 graduated as a finding, for the build. I1124, I1129 closed: already in a draw from like situations. I1125-I1128, I1130 open, need a home or close.
- **FINDINGS:** (1) Leads shrink after halftime because the same calls work worse for the side ahead, not because it calls differently (2012-2018 and 2019-2024; offense against defense not separable). (2) Offenses backed up inside their own 5 pass about 14 points less often than from their own 16-30 (2012-2018).
