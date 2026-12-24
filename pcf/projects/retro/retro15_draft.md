# Retro 15: the counting half (Session A, 2026-12-24)

Steps 1, 2, 5, 9 and the list for step 3, plus audit parts 1, 2 and 4 of [`retro15_plan.md`](retro15_plan.md). Scripts and their printed output are in `explore/retro15_*`. Nothing here edits a log: closures and re-homes are proposals. No season after 2024 was opened.

## Headlines

**Since retro 14's counting draft** (`explore/retro15_closed.txt`, `retro15_calibration.txt`, `retro15_sort.txt`):

| | Count |
|---|---|
| Closed | 93: 59 ideas, 34 hunches |
| New rows | 78 ideas, 40 hunches |
| Open now | 57 ideas, 9 hunches; 20 of the 66 have a weak or no home |
| CEO's hunches (21 scored, 13 unclear) | held 5 (24%), average confidence 33%, Brier .098 |
| Claude on the same hunches | held 5 (24%), average 45%, Brier .118 |
| Claude's ideas (50 scored) | held 20.5 (41%), average 42%, Brier .184 |
| Claude's 80% ranges | 35 of 49 inside (71%); explorations only 7 of 17 |
| Forecasts that changed | player-opportunity v3 (targets plus carries +3.82% of squared error against v2, 2019-2024); N27's touchdown ranges and range tiers |

**Cost against return since retro 13** (`explore/retro15_costs.txt`, `retro15_ways.txt`). List prices, not what the plan charges. Opus is the two orchestrator chats and their reviews, kept as its own row and charged to no way.

| Way of working | Tokens (M) | List USD | Ideas scored | Held (in part 0.5) | Tokens (M) per held | USD per held | Gain shipped |
|---|---|---|---|---|---|---|---|
| Exploration or brief | 64.9 | 25.24 | 45 | 15 | 4.3 | 1.7 | none yet |
| Pass map | 22.8 | 8.65 | 5 | 3.5 | 6.5 | 2.5 | none; no forecast improved |
| Night batch (incl. dream batch D13) | 101.0 | 34.60 | 51 | 11 | 9.2 | 3.1 | I613's ranges (N25); I1045 and I340 (N27) |
| Search loop | 69.8 | 27.07 | 21 | 4 | 17.5 | 6.8 | none (its one solid gain was already ours) |
| Build | 41.9 | 13.48 | 2 | 2 | 21 (7.6 without the unfinished fantasy build) | 6.7 (2.4) | player-opportunity v3 |
| Funnel pilot | 64.1 | 13.96 | 1 | 1 | 64 | 14 | F1050, the largest gain, shipped by the build |
| Retro | 30.6 | 14.53 | | | | | |
| Orchestrators (Opus) | 182.1 | 135.00 | | | | | |
| **All** (3,358 messages) | 577.8 | 272.99 | | | | | |

- **Opus chats and reviews are 49% of the list cost** (135 of 273), more than any way of working.
- **The plan's claim "ordinary projects cost the fewest tokens per idea that held" (Claude 65%): held on these counts.** Exploration plus build is 6.3M per held idea, or 4.7M without the unfinished fantasy build; the next best is the pass map at 6.5M. With the fantasy build in, the margin over the pass map is nothing.
- **"Per idea held" treats all ideas alike.** The funnel pilot is the dearest per idea and produced the largest shipped gain. The pass map's 3.5 held ideas improved no forecast.
- **The search loop's own lap totals** (with the strategy chat's share) are $50.30 ([`loop/COSTS.md`](../loop/COSTS.md): 14.74, 14.27, 21.29), about $12.6 per held idea.

**Findings rows added since retro 13: 113.** "Cited" means an F-id appears in a project, registry or code file outside its own project.

| Way (from the row's source cell) | Rows | Cited elsewhere |
|---|---|---|
| Night batch | 70 | 27 |
| Search loop | 29 | 5 |
| Pass map | 6 | 0 |
| Exploration | 3 | 0 |
| Funnel pilot | 1 | 1 |
| Not classed (F1050-F1053, round three) | 4 | 0 |

These rows are days old, so "not cited" mostly means "not yet".

## Step 1: the backlog, sorted

57 ideas and 9 hunches, each placed once (`retro15_sort.txt`). No verdict rows sit in Open (W33), and no id is on two rows.

| Home | Ids | State |
|---|---|---|
| N11 (February 2027) | I6, I8, I42, I173, I211, I256 | waits for 2026 |
| career-snaps build | I201, I202, I205 | not kicked off |
| kicker-dst build | I264, I1074 | not kicked off |
| N20 | I700, I709, I729 | unrun |
| N22 | I832, I833 | unrun, quick |
| N23 | I786b, I789b, I883 | unrun, quick |
| D14 (dream batch) | I900, I903, I904, I921, I1071, I1073, I1075, I1076, I1077 | unrun |
| outcome-distributions build | I1078 | unrun |
| game-simulator v1 build | I1125-I1128, I1130, I1136-I1139 | brief agreed |
| team-capital build | I882, I1143, I1145, I1146, H327 | brief agreed |
| older-seasons batch | I1133, H325 | ready |
| money expert | H18 | not kicked off |

**Flagged homes (W17, W24), with the proposal for each:**

| Ids | Problem | Proposal |
|---|---|---|
| I255, I443, I521, I780-I783 | wait for a game-simulator "v2" that is named but not scheduled | put v2 on the schedule, or close "not planned" |
| I587, I920 | v1 sets them aside (it tests realism, not forecasts) | one quick batch with the step 3 list |
| I1144 | needs deals signed from 2025 on | close "waits for data", reopen then |
| I1098, I1099, I1116, H297, H310, H311, H312 | "the loop's leftovers", no batch number, and the loop is parked | give them a batch number; the hunches are the CEO's to close |
| I1147, H326 | "pass map version 2" isn't in `NIGHT_BATCHES.md` | add the row |
| H141 | open for a game plan, no build named | CEO: home it or close it |

**Housekeeping:** I1125-I1128 and I1130 still say "its exploration, unrun" though the exploration has run. Five Killed or Closed rows sit in the Graduated table: I1088, I1089, I1118, I1120, I1122.

## Step 2: the predictions scored

Held = 1, in part = 0.5, failed = 0; unclear, too thin and untested are left out. All 93 closures are accounted for: 5 ideas closed untested (I630, I727, I728, I1070, I1072) and 4 not scored (I1104, I1120, I1122, I1135). **I1045 counts as a failed bet and as a shipped gain** (it missed its written rule and the CEO shipped it).

**By confidence:**

| Band | CEO's hunches | Claude, same hunches | Claude's ideas |
|---|---|---|---|
| 0-34% | 0.5 of 10 (avg 22%) | 1 of 8 (25%) | 3 of 18 (17%) |
| 35-55% | 4 of 10 (avg 42%) | 0.5 of 7 (42%) | 8 of 18 (42%) |
| 56%+ | 0.5 of 1 (60%) | 3.5 of 6 (73%) | 9.5 of 14 (74%) |

Claude's middle band on hunches was far off (7% held at 42%). On ideas, every band landed within 6 points.

**By way of working:**

| Way | CEO hunches held | Claude on them (avg) | Claude's ideas held (avg) | 80% ranges inside |
|---|---|---|---|---|
| Night batch | | | 2 of 3 (68%) | 2 of 3 |
| Funnel pilot | | | 1 of 1 (85%) | 1 of 1 |
| Exploration | 0 of 3 | 0 of 3 (35%) | 8 of 18 (49%) | 7 of 17 |
| Build | | | 2 of 2 (65%) | 2 of 2 |
| Search loop | 3 of 10 | 3 of 10 (49%) | 4 of 21 (23%) | 20 of 21 |
| Pass map | 2 of 8 | 2 of 8 (43%) | 3.5 of 5 (61%) | 3 of 5 |

**The runs' side bets** (not ideas): 19 of 30 held at an average 60%: funnel 4 of 7, N27 10 of 10 (average 82%), round three 3 of 3, search loop 2 of 10.

**Retro 14's patterns:**
- **P42** (of the next 20 ideas given 35-55%, 35% or fewer pay): **failed already.** 8 of the first 18 held (44%); even two misses leave 40%. Team-capital's 10 held 4.
- **P43** (combine and range pay at least twice as often as new columns): since retro 14, 5 of 8 against 3 of 19, so it holds on tiny counts. Over the whole window below, range alone held only 17%, so the pattern is combine's. **The tags P43 asked for were never written in `IDEAS.md`**; mine were tagged after the results.

## Audit part 4: who is good at what (since retro 13)

Kinds are hand tags made by this session **after** the results. Read these as a description, not a test.

**Hunches (52 closed, 37 scored):**

| Kind | CEO held | CEO avg | Claude avg on the same | Brier CEO / Claude |
|---|---|---|---|---|
| Football claim | 8 of 23 (35%) | 35% | 47% | .164 / .149 |
| Conditional claim | 1 of 8 (12%) | 26% | 27% | .036 / .057 |
| Method | 1.5 of 6 (25%) | 24% | 32% | .192 / .080 |

- On the same claim, Claude's number was closer 22 times, the CEO's 13, level 2.
- **No conditional claim held in full** (two in part: H313, H323).
- **The CEO's confidence is near the outcome on football claims** (35% held at an average 35%).
- **Plan claim "football claims held more often than method suggestions" (Claude 70%): held**, 35% against 25%, on 23 and 6. One method verdict would flip it.
- **Method pushes that were never logged as hunches:** the funnel pilot (tied a single session and cost 5 to 7 times as much, though its misses led to F1050), the search loop (no new gain on unseen games; parked), the pass map (no forecast improved). The hunch counts don't include them, and counting them would lower "method".

**Claude's ideas (125 scored, 36.5 held, 29% at an average 40%):**

| Kind | Held | Average odds | 80% ranges inside |
|---|---|---|---|
| Combine | 13 of 25 (52%) | 48% | 20 of 24 |
| Other (re-measures, fixes, method checks) | 7 of 16 (44%) | 48% | 12 of 16 |
| Cause (does X move Y) | 10.5 of 31 (34%) | 41% | 19 of 28 |
| Range or calibration | 2 of 12 (17%) | 44% | 7 of 12 |
| New column | 4 of 41 (10%) | 30% | 34 of 40 |

Range ideas are where Claude is most overconfident (44% said, 17% held). New columns are the commonest kind and pay least.

## Audit part 2: results that changed at a second look

Counted by hand from the review files. A "change" is a number, a verdict or a claim that differs after a review, a re-run or unseen games.

| Way | Looks | Changed | Cases (source) |
|---|---|---|---|
| Search loop | 3 laps, each rechecked | 4 | lap 1: a gate "pass" came from zeros filled for missing 2025 values and was thrown out; lap 1: QB lift read as zero because the test held the QB fixed, real when redone; lap 2: the solid gain was already I342/F493 ([`lap1`](../loop/lap1/LEARN.md), [`lap2`](../loop/lap2/LEARN.md)); lap 3: the stack's +2.8% in search was -0.64% on unseen moves ([`lap3`](../loop/lap3/LEARN.md)) |
| Team capital | 2 reviews | 4 | I1080 held, then +0.1% beside a fuller baseline; I1087 "held small", then killed; H288 passes its number and fails as a test ([`EXPLORATION.md`](../team-capital/EXPLORATION.md)); I1089's +1.4% was one lucky fit ([`REVIEW2.md`](../team-capital/REVIEW2.md)) |
| Pass map | 1 review | 3 | H316's "a favoured pair stays favoured" no longer shown; H317 "failed" became "too thin"; I1121 "results don't travel" became "too noisy to say" ([`REVIEW.md`](../maps/pass/REVIEW.md)) |
| Game simulator | 2 reviews | 2 | round one: a late-game check that "passed" missed under a sharper yardstick ([`REVIEW.md`](../game-simulator/REVIEW.md)); round two: the halftime table showed the wrong version ([`REVIEW2.md`](../game-simulator/REVIEW2.md)) |
| Funnel pilot | unseen seasons | 1 (shrank) | +4.0 to +4.2% on 2019-22 was +2.56% on 2023-24; the gain stood |
| Night batches | N25, N27 | 1 | I631: a week interval didn't reproduce (F985, fixed). I1045's overrule is a decision, not a changed result |
| Build (round three) | 1 | 0 | all 5 bets held |

- **15 cases** (retro 14 counted 9 over its window).
- **The reviews bite hardest on new designs** (loop, team capital, pass map), and least on batches and builds, which run a recipe with a written rule.
- Not comparable as rates: a "look" is a lap, a review or a batch, and I did not count how many results each look checked.
- **Most of team capital's came from the baseline or the test design.** The loop's four were one data slip, one test design, one result we already had, and one search that fit its own games.

## Step 5: rehearsal

`explore/retro15_rehearsal.txt`, from saved files, refitting nothing.

| Finding | Re-run | Result |
|---|---|---|
| F1050 (shipped in player-opportunity v3) | saved v3 against v2 histories, 34,920 player-games, 2019-2024 | **Reproduces.** Targets plus carries +3.82% of squared error (98% +3.07 to +4.56), every season +2.1 to +4.9. Carries +4.95%, targets +1.13%. This is all of v3's change, not F1050's two columns alone (+3.46% in the row) |
| F1017 (the simulator's own-5 cell) | pass share own 1-5 against own 16-30 | **Reproduces.** -14.0 points on 2012-2018 (the row says -14.3; my kneel and spike filter may differ); **-14.8 on 2019-2024, which the finding didn't use.** 20+ yard throws and turnovers unchanged in both |

**Contradictions:** I found none that isn't already noted. **This was a keyword scan of the table, not a re-read of its rows.** Two notes to propose: F1001 and F493 are the same evidence twice, not two confirmations; H316's withdrawn repeat should be checked against any row that quotes it. I did not try to break axioms.

## Step 3's list: the quick open ideas

Cheap ones, highest odds first; none run here.

| Id | Odds | What | Home now |
|---|---|---|---|
| I1147 | 50% | the deep-into-a-blitz habit | pass map v2 (not scheduled) |
| I1078 | 45% (Opus) | two sites' prices for the same man | outcome-distributions build |
| I833 | 35% | a contract prior for thin WAR histories | N22 |
| I883 | 35% | the change table on Elo's margin | N23 |
| I920 | 35% (Haiku) | efficiency earns more plays next game | flagged |
| I832 | 30% | scrambles in WAR's QB reader | N22 |
| I587 | 30% | VOE's sums in the game's cone | flagged |
| I786b | 25% | coach pass lean beside draft slot, a better-powered design | N23, kept on the CEO's word |
| I789b | 8% | coach readability beside the close | N23, kept on the CEO's word |

## Step 9's list: proven but not shipped

Checked in `src/` and the registry, not only the logs.

| Id | What | In the code? | Home |
|---|---|---|---|
| I342 | rookies' draft-capital lift | built, **off** (`ranges.py`, `lift=False`), the CEO's call | decided |
| I961, I1060 | QB rushing row, and its carries into QB rushing yards (+2.83%) | row built (`composites/player_opportunity/qb.py`), **nothing reads it** | none named |
| I247 | backup offset by dropbacks seen (+2.53% on backup starts) | **no**: `qb_talent/value.py` uses one flat offset | team-strength, **parked** |
| I54, I41 | QB-change lag; new head coach's defense | **not found** | team-strength, **parked** |
| I384 | backup start lowers pass rate (+2.19% of backup games) | **not found** in pace | team-strength, parked |
| I185 | per-position shrinkage for 4 of 20 rates | **not found** in stabilization's rates | none |
| I612 | passer's earlier depth in context-live (+0.10%) | **not found** | stabilization's next version, which no batch holds |
| I495 | qb-talent's next-game forecast for every rostered QB (+1.09% of passing) | not built | qb-talent's next build, not scheduled |
| I965 | rest-of-season ranges from the blend's own misses | **yes** (`opportunity_quality/horizons.py`) | done |
| I431 | rung 0's cone from earlier misses (+0.09%) | no | "for the simulator's build", but not in its brief |
| I400 | coach effect by down and distance (+0.23% log loss) | not in the shipped rung | game-simulator v2 (I780) |
| I1131 | own-5 playbook cell | no | game-simulator v1 brief |
| I1081, I1082, I1140-I1142 | team-capital's graduates | no | team-capital build |

**Eight graduates have no live home**: I961/I1060, I247, I54, I41, I384, I185, I612 (I495 and I431 are close to it). Five of the eight sit behind a parked or unscheduled project. **Proposal:** one batch wires or re-tests them (I961 with I1060, I185, I612 need no parked project), and the team-strength ones wait for it to unpark or move to that batch.

## What I'd distrust

- **The way-of-working map is by hand** from folder and branch names (`retro15_costs.py`). A session that changed jobs is charged to its folder; all Opus is pooled as orchestration though some of it was a review of one way.
- **Tokens and ideas don't line up in time.** A closure in the window can rest on work before it, and the fantasy build has spent tokens and closed nothing.
- **Kinds were tagged after the results, by one reader.** Method-against-football rests on 6 method hunches.
- **"Cited elsewhere" is weak**: an id in a list counts, and a finding used without its id doesn't.
- **The review-change count has no denominator**, and I chose what counts as a change.
- **The step 9 "not found" rows are keyword searches and a read of the likely file**, not a proof of absence.
- **Exploration's 80% ranges** are mostly "outside, side not recorded" (9 of 17), so which way they miss can't be said.

**Hand-checked against the log rows:** 14 rows (I631, I1045, I1060, I1079, I1083, I1088, I1100, I1121, I1124, I1132, I380, H288, H302, H316); odds and results matched. **Not checked:** the other scored rows one by one, the sizes (inside, above, below), the cost map's folders beyond their names, and the review cases from the funnel pilot and N27 against their files after first reading them.
