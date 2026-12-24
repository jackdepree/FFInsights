# Pass map tests: results

Run 2026-12-23 to the plan in [`TEST_PLAN.md`](TEST_PLAN.md). No 2025 or 2026 result was loaded. Every verdict below is a **proposal**: only the CEO closes hunches.

**In short:** of the 18, 3 hold, 5 hold in part, 6 fail and 4 are too thin to call. Nothing improved a forecast.

## The 18 answers

"Real?" is the football claim. "Pays?" is whether it improved a forecast of a later game or season. It was run only where something real held. Brackets are 90% intervals. "pts" means percentage points unless it says points added.

| Row | The claim | CEO / Claude odds | The number | Real? (proposed) | Pays? |
|---|---|---|---|---|---|
| H313 | The two play calls **together** decide a pass first | 60% / 55% (20% one pass, 5% next game) | Pairs of calls add 0.03% [-0.01, +0.06] of error beyond the two calls added. Blitz against a deep throw: -0.14 points a throw [-0.22, -0.07] | **Held in part**: only the blitz pairing | not run |
| H314 | Past the second read, the QB is lost | 55% / 40% | Points a throw, same QB, depth and pressure: second read -0.11 against first; checkdown **+0.11** against second; scramble drill -0.10 [-0.16, -0.05] against second | **Fails** on points | not run |
| H315 | A good offense's bad month is bad scheme matchups | 30% / 20% | Scheme fit explains 0% of the lost points (47 slumps, 2022-24) | **Fails** for what we can measure | not run |
| H316 | Trust between passer and receiver makes the gains | 40% / 35% | A receiver's extra targets carry over +0.44 with the same QB, +0.30 with a new one. Shared throws add +0.005 points a target from 0 to 100 | **Held in part**: who gets the ball yes, better results no | no |
| H317 | A pressure inside 1.5 s is the QB's and center's miss | 40% / 10% as a habit | A QB's fast-pressure rate repeats -0.03 [-0.18, +0.12]; the center's -0.09 | **Fails** as a habit | not run |
| H318 | Past the sticks, the QB owns part of the yards after catch | 20% / 30% | Repeats +0.09 [+0.01, +0.17]; a lasting spread of 0.13 yards a catch; short throws repeat more (+0.21) | **Fails** (tiny, at the edge of the shuffled copies) | not run |
| H319 | Play action manufactures open receivers | 35% / 75% open, 20% openness explains the gain | Uncontested +1.1 pts [+0.5, +1.9]; completion +3.8 pts; openness carries 0.4 of the 3.8 | **Held in part**: more open, but that isn't mainly the gain | no |
| H320 | Time to throw **heavily** drives pressures and sacks | 20% / 65% pressure, 35% sacks | It explains 7% [3, 12] of what's left in pressure rate and 3% [1, 7] in sack rate | **Fails** on "heavily" (a small link is real) | not run |
| H321 | The play caller sets the read order | 70% / 45% | First-read share repeats +0.72 when the caller stays and the QB changes, +0.36 the other way; difference +0.36 [-0.10, +0.89] | **Too thin** (leans the CEO's way) | not run |
| H322 | When outnumbered, a fast pressure is the offensive play caller's | 25% / 15% | Only 65 fast pressures against six or more rushers. Pressure rate there follows the QB (+0.32) and the defensive coordinator (+0.24), not the offense's caller (+0.10) | **Too thin** (leans against) | not run |
| H323 | How a long hold ends shows whose fault it was | 35% / 60% endings differ, 25% receivers | Throwaway share repeats +0.50, sack share +0.43. Held-ball interceptions don't go with less later separation (+0.06 yd) | **Held in part**: the habits are the QB's; the receivers' share of blame fails | no |
| I1117 | Each side's call on its own moves a pass | none / 85%, size 0.5% of spread | Play action +0.064 points, screen -0.11, under center +0.06, blitz -0.05, man +0.04, two-high +0.04. All calls together: 0.04-0.06% of error | **Held in part**: single calls yes, about a tenth of the expected size overall | no |
| I1118 | A bad month is mostly luck and strong opponents (at least half) | none / 70% | Opponents 5%, injuries 3%, turnover luck 25%: **33%** [30, 36] together (11% with fumble bounces only) | **Fails** as worded | not run |
| I1119 | The pair of calls changes whether the ball goes to the first read | none / 22% | The pairing adds 0.10% [0.02, 0.18] of error beyond the two calls (copies at most 0.02%) | **Holds** | no |
| I1120 | Avoiding pressure travels with a QB at least as well as handling it | none / 55% | On a move, avoiding keeps 87% of its repeat and handling 173%; difference -87 pts [-272, +33] | **Too thin** (leans against) | not run |
| I1121 | Going off script travels with the QB, the results there don't | none / 60% | The rate repeats +0.69, the points +0.30: difference +0.39 [+0.17, +0.63] | **Holds** | no |
| I1122 | The QB matters more to pressure when there's a blitzer to find | none / 25% | Change on a new QB, blitzes less four-man rushes: -0.7 pts [-6.4, +1.7] | **Too thin** | not run |
| I1123 | The QB's part in yards after catch is the same short and past the sticks | none / 70% | With equal catch counts: difference in repeat -0.05 [-0.16, +0.06]. With all catches: -0.15 [-0.25, -0.04] | **Held in part** | not run |

## Group 1: the two calls, the read, play action

Scripts: `tests/g1_calls.py`, `g1_pays.py`, `g1_read.py`.

- **Single calls move points (I1117).** Points a dropback, over down, distance and field position, 2022-2024: play action +0.064 [0.042, 0.091], screen -0.113, under center +0.055, blitz -0.045, man +0.041, two-high +0.039. Each beats all 19 copies. Motion, RPO and box count don't. Added up across a whole play they remove very little error.
- **Pairing them adds nothing to points (H313).** Ridge and trees agree. This matches H65, which found nothing beyond the sum for pressure, completion and yards. New here: points added, and the CEO's own pairings.
  - Blitz against a deep throw: -0.14 points a throw, the claimed way, beats 19 of 19. It uses the throw that came out. With nothing planted the same check averages -0.03, so the true size may be nearer -0.12.
  - Soft coverage against a short throw: -0.05, the **wrong** way. Any zone against short: -0.09, also wrong.
  - Run look against an outside throw: +0.13 [0.05, 0.21], the claimed way, but it beats only 18 of 19 copies.
  - Planted: a pairing worth 0.2 points a dropback is found; 0.1 is not.
- **The pairing shows in the read (I1119).** Biggest: play action against a blitz moves the first-read-or-designed share down 7 to 8 pts beyond the two calls; empty backfield against two-high moves it up 7. Planted pairing of 5 pts found. Forecasting the next game's share: -0.7% of error [-1.7, +0.2], so no.
- **Read order (H321).** Kept-and-changed pairs of seasons: 16 (QB kept), 10 (caller kept), 18 (both). A caller trait repeating at 0.6 would be seen only 40% of the time. The designed-read share leans the same way (+0.49 [-0.06, +1.06]).
- **Play action (H319).** Open and catchable +3.3 pts [2.3, 4.3]; without screens +4.1. Matching also on contested-or-not moves the completion gain only from 3.75 to 3.36 pts. Planted +1, +2 and +4 pts are found at about their size. Next game's completion rate: -0.1% of error, no.

## Group 2: pressure, long holds, going off script

Scripts: `tests/g2_pressure.py`, `g2_endings.py`, `g2_pays.py`.

- **Time to throw (H320).** 612 QB-season halves, 2017-2024, time taken from his other throws only. A tenth of a second goes with +1.0 pts of pressure and +0.3 pts of sacks. Even with sampling noise removed (11% and 7%), the top of the interval is under the 25% that "heavily" was set at. A planted 25% is found as 19-23%. 33 QBs who moved give no support: the change in their time didn't go with the change in their pressure.
- **What can be seen of fast pressure.** Five or fewer rushers: 218 pressures under 1.5 s in 165,196 dropbacks (0.13%). Six or more: 65 in 12,749 (0.51%). Time is missing on almost every sack (10,106 of them with five or fewer), so **the sacks the hunch is most about can't be timed**.
  - A blitz was on 72% of fast pressures against 35% of slower ones (2022-24). Claude's side bet holds.
  - H317: no habit for QB or center, same team or new. A planted QB spread of 0.3 pts repeats at +0.38.
  - H322: six or more rushers bring far more pressure (46% against 31%). A planted caller spread of 5 pts would lift the caller's repeat from 0.10 to only 0.28.
- **QB change and blitzes (I1122).** 58 QB pairs. Only a gap of about 8 to 10 pts would be seen.
- **Long holds (H323).** Held 3 s or more: 22,545, of which 1,638 throwaways.
  - A throwaway gives up 0.62 points against the average of holding on, and removes a 10% sack chance and a 3% interception chance. This is **not** the price of the choice: QBs throw it away when nothing is there.
  - Endings repeat for the same QB (planted 3-pt spread raises it from 0.50 to 0.63).
  - After a held-ball interception, receivers' separation in the next three games was slightly **higher** (+0.06 yd [0.03, 0.10]) than after a quick one. A planted -0.10 yd is found, -0.05 barely.
  - Pays: the throwaway share doesn't forecast next season's sack rate (-1.6%). Only 28 and 29 QBs, so this check can see very little.
- **Avoiding against handling (I1120).** 139 stayers, 33 movers. Too few movers to separate them. The 2023-2024 split has 6.
- **Off script (I1121).** 130 QB-seasons; 27% of dropbacks. Stayers repeat the rate at +0.67 and the points at +0.43; the 11 movers at +0.74 and -0.44. Next season's points a dropback: -6.7% [-12.9, -0.1], no (28 and 29 QBs).
  - The CEO's two names, read after: **Allen** off script 33-34% every season (3rd, 9th, 4th), points there 1st, 2nd, 2nd. **Jackson** 29-32% (8th, 13th, 8th), points there 29th, 3rd, 5th.

## Group 3: passer and receiver

Scripts: `tests/g3_yac.py`, `g3_trust.py`, `g3_reads.py`.

- **Yards after the catch (H318, I1123).** 180,056 completions, 2009-2024, receivers and accuracy held. Past the sticks the repeat is +0.089 and the best shuffled copy +0.092. A QB trait spread of 0.4 yd would repeat at about +0.23. Short of the sticks it clearly repeats (+0.21), but with catch counts matched the two sides are close.
  - The CEO's QBs past the sticks, yards a catch over expected, read after: Goff +0.37, Burrow +0.29 (+1.44 in 2021, 1st), Purdy +0.09, Stafford +0.05. All four are above average. Of the three named worst, Richardson is +0.23 (one season, 47 catches); Penix has 26 such completions and McCarthy none through 2024, so they can't be read.
- **Trust (H316).**
  - A favoured pair stays favoured more with the same QB: +0.44 against +0.30, difference +0.14 [0.08, 0.21]. Target share here is per throw on the field, beyond position, playing time, years, and last season's yards a target and separation.
  - Whether uneven splitting is a QB's own trait is too thin: same QB and team +0.24, 26 movers +0.20 [-0.28, +0.69].
  - **Rodgers**, read after: most uneven split 28th of 35, 23rd of 33, 16th of 32, **2nd of 36 (2020)**, 17th of 33, 24th of 32, 15th of 39. Not unusually selective, by this measure.
  - Results: an established pair (50+ throws) against a new one, same receiver and same QB, is +0.007 points a target [-0.007, +0.020]. Interceptions no different. Fewer tight-window throws to established pairs (-0.4 pts per log unit), but that isn't clearly outside the shuffled copies, which moved between runs. Points on tight-window throws no different.
  - A second version (shared throws so far **within** the season) shows results getting worse as the pair's count rises (-0.15 points a target from 0 to 100). **I don't trust it**: who keeps getting targets during a season depends on how the earlier ones went, and neither the copies nor the planted check can catch that. Either way it doesn't support the claim.
  - Pays: knowing the QB stays, it removes 0.17% of next season's target share error [-0.46, +0.80], a tie.
- **Charted reads (H314).** 47,010 throws, 2022-24, screens out. Past the second read is two different things. Checkdowns do **better** than the second read (+0.11 points; catch rate +12.5 pts). Scramble drills do worse than the second read by about the same step as second does against first (-0.10 against -0.11), though their catch rate drops much more (-12 pts against -4). Scramble drills also take 1.7 s longer. Sacks have no charted read, so the worst "lost third read" plays are not in this.

## Group 4: slumps

Script: `tests/g4_slumps.py`. 197 good offenses (top ten outside the stretch), 2012-2024.

- **The worst four games are about what chance gives.** They lose 0.177 points a play (about 11 a game). The same offenses' games put in random order give a worst stretch of 0.175 (19 copies 0.169 to 0.180).
- **What goes with the loss:** stronger opponents 5% [4, 6]; injuries (backup QB, missing regulars) 3%; turnover points beyond usual 25%; fumble bounces alone 4%. Against random four-game stretches of the same offenses the shares barely change.
- **Scheme fit (H315)** was measured as the offense's weakness against man, blitz, two-high and heavy boxes in other seasons, times how much this opponent shows each. Its spread is tiny (0.006 points a play) and it explains none of the loss. A matchup these four can't see is **not** ruled out.
- **Planted checks:** making opponents count one unit more moves their share from 5% to 24%; a backup QB worth 0.10 more, from 3% to 10%.

## Planted checks, and the two that had to be changed

- Every test that claims a gain or a link ran on planted effects first; the sizes it could see are given above.
- Two first versions were wrong and were fixed before the result was read as a verdict: pair checks planted on the real defensive call (so "nothing planted" just repeated the real value), and the throwaway check, which compared shuffled throws with sacks and read +0.25 with nothing planted (now +0.02).
- For plain within-group differences (H316 part 2, H314, I1118's weights) a planted effect comes back exactly by arithmetic. It shows the code works, not how small an effect could be seen; the interval width shows that.

## Rules that couldn't be applied as written

- **2022 coverage labels leak the outcome.** The charting has man/zone and coverage type on no 2022 sack or scramble. Coverage is used from 2023 only; a second version without coverage runs 2022-24. No pass rule changed.
- **Sacks and scrambles mostly have no time to throw.** H320 uses other throws; H323 counts sacks and scrambles as long holds at the share of the timed ones that were (47% and 82%), from only 73 and 100 timed plays.
- **2022 pressure** is empty on sacks, so a sack counts as a pressure in every season.
- **"Third read"** isn't charted (H314). **Ball placement** isn't in free data (H318). **What the eyes saw** and **the drawn read order** aren't charted (H321).
- **H321's caller** is the opening head coach and offensive coordinator; a caller counts as kept only if both are.
- **H313's coverage labels** are filled in after the season, so they can explain but not forecast.
- **Peyton Manning** can't be read: the data here starts after the seasons that mattered.
- Nothing was downloaded.

## The case against

- **The three "holds" are the small ones.** I1119's pairing is a tenth of a percent of error, rests partly on sacks and scrambles counting as "not the first read", and on 2023-24 throws alone without coverage it isn't clear (+0.05% [-0.01, +0.10]). I1121's movers are 11.
- **H316's split could be the play caller or the role.** A new QB on the same team often comes with a new coordinator, and that was not held.
- **The blitz pairing uses the throw that came out.** A QB chooses to throw deep against a blitz partly by what he sees.
- **Many tests, no correction.** About 18 rows with several readings each: a few results at the edge of 19 copies are expected by luck.
- **I1118's turnover part is generous.** It counts every giveaway beyond usual as luck, and still reaches only a quarter.
- **"Too thin" is not "no".** H321, H322, I1120 and I1122 wait for more seasons.

## What version 2 of the map should change

1. **Before the snap:** draw the calls as separate pushes that add up, not as one combined advantage. Keep two exceptions to watch: the blitz against the deep ball, and the pairing's effect on where the ball goes.
2. **The read:** drop the "third read is lost" step. Past the second read splits into a checkdown (a safe gain) and a scramble drill (the QB's own habit, off script).
3. **Pressure:** time to throw is a small input. The number of rushers is a big one. A pressure inside 1.5 s is too rare to carry a step.
4. **After the catch:** give the QB no extra share past the sticks.
5. **Trust:** show it as who gets the ball, not as better results once thrown.
6. **Slumps:** start from "about what chance gives", then turnovers, then opponents and injuries. Scheme matchup stays an untested box.
