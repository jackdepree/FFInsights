# Retro 14: the counting steps (draft for the strategy chat)

Written 2026-12-22 by a Sonnet side session. It covers steps 1, 2, the list for step 3, and step 5 of "The retro". Patterns, dreams, pitches, findings and process proposals are the strategy chat's. Nothing in `IDEAS.md`, `HUNCHES.md`, `FINDINGS.md`, `RETRO.md` or `NIGHT_BATCHES.md` was edited: every closure, re-home and mark below is a proposal. The 2025 vault stayed closed; nothing was run on H286 or H287.

**The window:** everything since retro 13's counting draft (`57d8569`). Batches: N21 and EA1 (they ran before that draft but it didn't score them), N24, D13, N25, N26. Explorations (scored, not counted toward the trigger): `fantasy-projections` and `outcome-distributions`, read from their branches. Branch: `pcf/retro-14` plus this work, so N25 and N26 are in (not yet approved for `main`). Scripts and output: `explore/retro14_{sort,closed,calibration,costs,rehearsal}.py` and their `.txt`; `retro14_expected.txt` holds the numbers written before the re-runs.

## Headlines

| | Retro 13 | Now |
|---|---|---|
| Open ideas | 61 | **51** |
| Claude's ideas: paid against stated odds | 30% against 43% (80 bets) | **21% against 39%** (75) |
| CEO's hunches: held against confidence | 19% against 36% (37) | **34% against 29%** (16) |
| Claude on the same hunches: Brier | 0.14 | **0.12** (0.09 without H285) |
| Claude's 80% ranges that held the result | 61% | **82%** (73 of 89; 8 above, 8 below) |
| Dreams that paid (D13) | | **1 of 15** |

Brier: the average squared gap between the confidence and what happened (0 is perfect; 0.25 is what saying 50% every time scores).

## 1. The backlog, sorted

Parsed from `IDEAS.md` on this branch and the two project branches (`explore/retro14_sort.txt`): **47 open ideas**, 38 here and 9 only on a project branch, plus play-caller's 4 (I892-I895, only on `pcf/play-caller`). Cost: **quick** under an hour; **session**; **expensive** heavy compute or new data.

| Home | Ideas | Data | Cost | Home unrun? (W24) |
|---|---|---|---|---|
| N11, "After 2026" (February 2027) | I6, I8, I42, I173, I211, I256 (6) | ECR and 2026 results; the live wind record | can't run before February | yes |
| N20, roles v2 follow-ups | I700, I709, I727, I728, I729 (5) | roles-archetypes v2's tables; NGS receiving (I700) | I727, I728 quick; the rest a session | yes |
| N22, WAR's board | I832, I833 (2) | WAR's board, QB reader, contracts | a session each | yes |
| N23 | I883, I786b, I789b (3) | team-strength's change tables; draft-slot prior; closing spread | a session each | yes |
| N27 (proposed) | I1045, I1060 (2), and H260 | saved td-expert and QB-rushing outputs | quick each | yes |
| D14 (dreams) | I900, I903, I904, I921 (4) | play-by-play, coaches, injuries, closing lines | a session | yes |
| `game-simulator`'s build (`idea`) | I255, I443, I521, I587, I780-I783, I920 (9) | pace, environment, VOE sums, coaching tables | expensive, with the build | yes, no date |
| `career-snaps`' build (`idea`) | I201, I202, I205, I882 (4) | aging's life table; draft capital; contracts | a session together | yes, no date |
| `kicker-dst`'s build (`idea`) | I264 (1) | game-replay's kicking items | a session | yes, no date |
| `fantasy-projections`' build (brief agreed, unrun) | I995, I1004, I1010-I1013 (6) | its exploration frame | with the build | yes |
| `outcome-distributions`' build (exploring) | I1029, I1031, I1032 (3) | its exploration cache | I1031, I1032 quick | yes |
| `live-experts`' "next round" | I630, I631 (2) | saved backtest ranges | quick (I631), a session (I630) | **no: no round is scheduled** |
| `play-caller`'s build | I892, I893, I894 (3) | play-caller's labelled coach table | a session each | **no: `parked` here** (the branch's own registry still says `brief`) |
| `play-caller-v2` | I895 (1) | a hand list of play callers (new data: needs the CEO's yes) | a session | **no: not registered on `main`** |

**Data groups (run together):**
1. *Game-simulator's policy:* I780-I783, I443, I521, I587, I255, I920.
2. *Exploration frames (fantasy and outcome):* I995, I1004, I1010-I1013, I1029, I1031, I1032, and H275, H276.
3. *Career-snaps' table:* I201, I202, I205, I882.
4. *Coach and QB change tables:* I883, I786b, I789b, I900, I903, I904.
5. *Saved interval tables (no refit):* I202, I630, I631, I1045.
6. *Player-opportunity and QB rushing (N27):* I1060 with the shipped-winner wiring.

**Proposed closures ("not planned", W28 bar: odds 30%+ and it would change a shipped output):** 5.

| Idea | Why |
|---|---|
| I786b | 25%; middle +0.2% of a snap-share score that nothing shipped would use yet |
| I789b | 8% |
| I630 | its own expectation is that coverage moves under 3 points (80%), so no output would change; and it has no scheduled home |
| I727 | 70% it ties: a baseline check of a part already shipped as it is |
| I728 | 60% both tests still pass: nothing would change |

I1011 (25%) is under the bar too, but it is in the agreed fantasy-projections brief, so it stays. I921 (15%) stays because the CEO put it in D14.

**Re-home:** I631 (70%, quick) to N27 or the next batch; I892-I895 wait with `play-caller` (the CEO parked it) or move to a named batch.

**W29, hunches with no final verdict:**

| Hunch | Where it waits | Note |
|---|---|---|
| H18 | the `money` expert (no build scheduled) | the CEO, 2026-12-13 |
| H141 | no unrun home (tested in N4) | the CEO keeps the game-plan part open: needs a home |
| H260 | N27 | reopened 2026-12-22 on the CEO's meaning; needs the CEO's confidence |
| H275, H276 | fantasy-projections' build | CEO 40% / Claude 40%; CEO 25% / Claude 20%. The brief's table still says "pending" |
| H286 | outcome-distributions' build | CEO 35%, Claude 40%; new, untested |
| H287 | outcome-distributions' build | CEO confidence not given; Claude's odds held back |
| H214 | only on `pcf/scheme-ambiguity` (N19) | not re-checked |
| H44 ("mixed"), H50 ("partly") | | carry verdicts, never formally closed |

**W33, rows in Open that carry a verdict:** **I173** (part killed, part waiting; as at retro 13), **I995** and **I1004** (status "unclear"; on the fantasy-projections branch).

**Where branches disagree:**
- **33 ideas are closed here and still Open on the project branches** (they were cut before the N24/D13 merge): I510, I540, I541, I550-I553, I591, I611-I613, I710, I760, I901, I902, I905, I907, I908, I922-I924, I927, I928, I940-I948, I960. This branch is right. Merging those branches must not reopen them.
- I900, I903, I904, I921: the branches home them in D13, this branch in D14 (right).
- H260: reopened and untested here; `failed` on the project branches.
- I890 appears twice (identical rows) in the Killed table on both project branches and their merge base.
- Idea numbers I540-I552 and I879 were reused across branches, so "the first row in git" for those numbers is a different idea. Odds below come from the bets files.

## 2. How the predictions scored

`explore/retro14_calibration.txt`; all 108 closed ids are scored or excluded with a reason (asserted). Held = 1, held in part = 0.5, failed = 0; "held by letter, killed in substance" = 0; unclear and untestable left out. An idea is scored on the bet written for it, not on which table it landed in (I384 and I962 graduated in part while their bets failed).

**Hunches** (16 scored; H268 and H279 unclear):

| | n | held | average confidence | Brier |
|---|---|---|---|---|
| CEO | 16 | 5.5 (34%) | 29% | 0.196 |
| Claude, same hunches | 16 | 5.5 (34%) | 35% | 0.118 |
| Claude, without H285 (its odds written after round one's correlations) | 15 | 4.5 (30%) | 35% | 0.093 |

Claude by band: under 35%: 12% held (8); 35-55%: 42% (6); 56%+: 100% (2). The CEO's don't separate (32%, 25%, 100% of 1). Claude's side bets on hunches: 3 of 7.

**Claude's ideas** (and the dreaming models'), one bet a row:

| | n | paid | average odds | Brier |
|---|---|---|---|---|
| All | 75 | 16 (21%) | 39% | 0.157 |
| Odds under 35% | 36 | 6% | 24% | 0.083 |
| 35-55% | 28 | **25%** | 46% | 0.233 |
| 56%+ | 11 | 64% | 68% | 0.208 |
| Origin project | 53 | 13 (25%) | 43% | 0.170 |
| Origin retro | 2 | 2 | 38% | |
| Origin dream | 20 | **1 (5%)** | 26% | 0.101 |
| Written after a result (I980, I1055, I1057) | 3 | 2 | 38% | |

By source: N21 0 of 8, EA1 0 of 3, N24 6 of 16, D13 1 of 15, N25/N26 2 of 6, fantasy-projections 2 of 10, outcome-distributions 5 of 17.

**The overconfidence is in the middle band:** 35-55% paid 25%, so those odds were about 20 points high.

**The run sessions' own added bets** (not ideas): 18 of 35, average 50%, Brier 0.084.

**W25's floor** (dreams pay at least half as often as project ideas): **all time it holds** (23% against 35% of closed ideas); **this window it doesn't** (5% against 25%, 20 dreams).

**Sizes: Claude's 80% ranges.** 73 of 89 held the result (**82%**); 8 above, 8 below. Ideas 57 of 71 (80%), hunches 16 of 18. By source: N24 69% (4 of its 5 misses below), fantasy-projections 70% (all 3 below), D13 85%, outcome-distributions 88% (both above).
- Above: I879, I591, I907, I924, I1028, I1055, H274, H285.
- Below: I420, I550, I551, I552, I943, I993, I996, I1000.

**Retro 13's written predictions:**

| Prediction | Odds | Result |
|---|---|---|
| P40: under 75% coverage on the next 40 sized bets | 70% | **Failed**, on every reading but one corner. The four batches: 28 of 35 (80%). The 40th bet falls inside fantasy-projections, where order isn't recorded: 29 to 33 of 40 (72.5% to 82.5%). Over N24, D13 and all of fantasy-projections (the date order), 38 of 49 (78%) |
| P41: one cross-model duplicate in the next shared-log dreaming | 65% | **Pending:** there has been no dreaming since |
| D13 pays at least 3 of its 14 | 50% | **Failed:** it ran 15 and paid 1 (I924) |

**D13 by dreaming model** (all nine of each model's dreams; `batches/D13_models.md` and its sources). **Too few to rank anything:**

| Model | written | run | measurable | paid | expected (sum of odds) | sizes held | blind read (of 6) |
|---|---|---|---|---|---|---|---|
| Opus | 9 | 5 | 3 | 0 | 1.6 | 3 of 4 | 4.7 |
| Haiku | 9 | 5 | 5 | 1 | 1.3 | 4 of 5 | 4.7 |
| Sonnet | 9 | 9 | 8 | 0 | 2.1 | 7 of 8 | 5.8 |
| All | 27 | 19 | 16 | 1 | 4.9 | 14 of 17 | |

These are `D13_models.md`'s figures (they include the N24 dreams). My row-by-row script differs on two edges: it counts I946 as a Sonnet miss (9 measured), and sums Opus's expected payoff over its measured dreams only (0.9).

Haiku's one (I924) paid on its pass rule while its own claim was wrong (it confirmed F9). Four dreams are still in D14 (three of them Opus's).

**Pitches (W34):** M (`outcome-distributions`) picked, explored, "go" (go odds 60%: held). K (prospects) and L (coach change) weren't picked.

**Process: tokens** (`explore/retro14_costs.txt`, local transcripts, totals only, folder the work ran in, UTC): **1,037 messages, 8.2M fresh input, 168.1M cached input, 1.42M output** since retro 13's draft (retro 13's window: 1,017, 5.9M, 162.4M, 1.13M).

| Work | cached input |
|---|---|
| N24 (4 sessions) | 28.5M |
| D13 (4 sessions) | 28.5M |
| outcome-distributions exploration | about 25.6M |
| fantasy-projections exploration and brief | about 16M |
| N26 | 8.6M |
| N25 | 8.1M |
| main checkout (strategy chat, build chat) | 34.9M |

A batch of one session is about 8M; N24 and D13 cost four each. This session's own row is partial.

**How often a result changed at a review or re-run** (counted by hand from reports, not parsed): **9**, against about 20 at retro 13.
1. N21's added check removed most of the change table's margin gain (+0.52% to +0.20%, a tie: F864, I883).
2. EA1: without 2020 the dropback over-expected gain went (F854 now `unclear`, F882).
3. N21: the backup prior doesn't hold on 2010-2015 (F871 narrows F382).
4. D13: I924 passed its rule, and the added reading (hurries alone 0.44-0.47) didn't support the dream's claim.
5. fantasy-projections: a leaked column had R1 beating ECR by 4% (fixed before any recorded number).
6. fantasy-projections round 2: I993's "ECR loses where experts disagree" was a counting fault; cut correctly, no difference.
7. outcome-distributions' strategy review: R1's "tie with ECR" was the bar's coarse ranges (it is −0.79%).
8. The same review: "both of the CEO's reasons failed" was too strong.
9. The same review: the plain stacking rule against no stack is a tie, though the matched swap is +30%.

Caught before a result was recorded, so not counted: N25's misaligned walk steps, D13's "second meeting" bug, I940's row-order rerun, N21's two planted-size units errors.

**A status to fix:** I1014's row says its size was "below its range". The range written first (commit `d92b4e7`) was +0.3% to +4.5%, and +0.74% is inside it.

## 3. Quick ideas that could run inside the retro (not run)

| Idea | What it needs | Odds | Note |
|---|---|---|---|
| I631 | the scorecard's saved forecasts, resampled by season | 70% | no scheduled home |
| I202 | aging's saved ranges, randomized coverage | 65% | homed to career-snaps |
| I1031 | the outcome cache, scored on 2020-2021 | 65% | homed to the build |
| I1032 | the outcome cache, q90 of opposing pairs | 30% | homed to the build |
| I1045 | td-expert's saved outputs, a negative binomial spread | 70% | N27 |
| I1060 | the QB rushing row and today's yards forecast | 75% | N27; write its pass rule first |
| I728 | roles v2's saved tables | 60% | proposed closed above |
| I903, I921 | coaches and closing lines | 65% mostly regression; 15% | D14 |

Highest first: I1060, I631, I1045. Everything else needs a harness run or a build.

## 5. Rehearsal

### Contradictions and stale pairs in `FINDINGS.md`
No two findings flatly contradict each other. One finding disagrees with a hunch row, and several older rows don't point at the newer one that limits them (checked: none of the older rows below cites the newer id).

| Rows | What doesn't match | Proposed mark |
|---|---|---|
| **F882 and H260** | F882 says "H260's rule still reads failed"; H260 was reopened on the CEO's meaning and is untested | F882: say it was the old reading |
| F382 and F871 | F382 reads as general; F871: it doesn't hold on 2010-2015 | F382: "2016 on" |
| F633 and F869 | F633's note waits for I848 to read both; it ran: the spread moves 2.4 points against the matched 4.3 (F869) | F633: cite F869 |
| F908 and F941 | F908 says the VOE recreation differs run to run at one seed; F941 found and fixed it | F908: cite F941 |
| F895 and F943 | F895 says the blend's range covers 75% and needs its own fit; F943 did it (81.5%) | F895: cite F943 |
| F561, F671 and F953 | carry share adds; F953: inside the carries row it reverses on 2017-2018 | F561, F671: cite F953 |
| F551 and F895 | "trees tie the lasso over the rest of the season" beside "the blend beats the lasso" (and ties the trees) | F551: cite F895 |

**Neither exploration added a FINDINGS row.** The two next builds lean on results (I1028, I1014, the bar with smooth ranges) that live only on project branches.

### Re-runs
The three results the fantasy-projections brief and the outcome-distributions v1 plan lean on most. Expected numbers were written first (`retro14_expected.txt`); the code is the exploration branch's own, on its cached frames and ECR bar (`explore/retro14_rehearsal.py/.txt`). So this checks the range and tie stages, **not** the data build.

| Result | Expected | Old | New (interval) |
|---|---|---|---|
| **I1028** smooth ranges over tier steps, 2022-2024 | +1.68% ± 0.05 | +1.68% (1.52 to 1.86) | **+1.68% (1.52 to 1.86)** |
| The same, 2020-2021 (never scored; all who played) | +1.2% (0.7 to 2.0) | | **+1.82% (1.65 to 1.99)**; on the same kind of rows 2022-2024 reads +1.87% |
| **I1014** QB tied to his receivers, 2022-2024 | +0.74% ± 0.05 | +0.74% (0.35 to 1.10) | **+0.74% (0.35 to 1.10)**, 19 of 19 copies, coverage 80% |
| The same, 2021 (not scored before) | +0.5% (0.0 to 1.2) | | **+0.40% (−0.26 to +1.03)**, coverage 81% |
| The same, 2020 | | | **+0.64% (+0.33 to +0.95)**, coverage 76% (just under the 77-84% expected) |
| **R1 against the ECR bar, both with smooth ranges** | −0.79% ± 0.1 | −0.79% (−1.33 to −0.31) | **−0.79% (−1.33 to −0.31)** |
| The same with plain I1028 lines (no shape columns) | | | −0.86% (−1.40 to −0.36) |

**All three hold.** Two things for the brief writers:
- The −0.79% was computed with I1025's extra shape columns in the lines. With the plain I1028 method it is −0.86%. The brief should say which it means.
- The QB tie is smaller and unclear on 2021 alone. Its gain is at the ceiling (q90 +3.4% to +3.6% on 2022-2024 and 2020, not on 2021); the middle is slightly worse.

## Spot-checked by hand
Rows read against their report or bet text: I965 (70%, passes, 81.5% inside 78-83), I924 (30%, held by rule, 0.90 above 0.45-0.80), I591 (35%, +2.11% above −0.3 to +1.5), I1014 (80%, held, inside its first range; status text wrong), I384 (45% on the dropbacks rule: failed, size inside), I1028 (60%, held, above), H285 (30/30, held in the "at least level" sense).

Judgement calls to overrule if wrong: **I591** counts as paid (its pass rule held), though what graduated is shrunk efficiency, not VOE's credit; **H269** scores 0.5 (points yes, yards no); **I962** scores 0 (its rest-of-season bet failed; it graduated next season only).

## Not checked
- Whether W63-style widening would have changed the coverage counts.
- The conditional/additive hunch split and P34's new/old tag (no tags in the tables).
- The data build under the two explorations (only their range and tie stages were re-run), and WAR, F633 and VOE's values (nothing since touched them).
- Sessions whose transcripts aren't on this PC.
- H214's batch on `pcf/scheme-ambiguity`.
