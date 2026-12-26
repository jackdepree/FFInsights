# The run page's tests: the CEO's eight run hunches (run 2026-12-26)

Sonnet 5.6 session, branch `claude/run-page-tests-b4f07f`, from `main`. Rules and odds: [`RP_rules.md`](RP_rules.md),
committed (`183b118a`) before any scored run. Seasons end at 2024; the 2025 vault stayed closed. Expected values are fit on
earlier seasons only. Scripts `rp_*.py`, printed output beside each as `.txt`. **The verdicts closed as proposed on 2026-12-26 (W39).**

## In plain words

- **One lost block ruins the run (H337): failed.** With the average man the same, a line with a much weaker weakest man got no
  more runs stuffed. The test would have seen half a point of stuff rate. "Weak" here means cheap, late-drafted and
  inexperienced, not a missed block on a play.
- **A running QB opens room for the back (H339): failed as worded.** The same back on the same team in the same season, with
  the run call held, gained no more beside the more running QB (-0.04 yards, -0.12 to +0.04, per 2.2 extra QB runs a game).
  One side reading, between seasons, points the CEO's way.
- **The other six: we couldn't see it.** Stuffs on the line (H328), an 8-yard run shared equally (H332), add a blocker (H329),
  two blockers (H331), the two-way tight end (H330), vision and balance (H338). In each, the test was too weak to tell.
- **Two leans worth knowing:** teams put fewer men in the box against a two-way tight end, and runs with him gain a bit more
  (not clearly). Broken tackles and yards after contact follow a back to a new team; yards before contact don't show that.
- **Nothing forecasts better.** No new column should ship.

## The table

| Row | Odds and size, before | Result | Proposed verdict |
|---|---|---|---|
| H328 stuffs are the line's | CEO 45%; Claude 50% line over back, 20% held by rule | stuff share: back **54%** (37 to 73), line **34%** (10 to 53), QB 2%, caller 7%; line minus back -0.21 (-0.58 to +0.14) | **couldn't see it** |
| H329 add a good run blocker | CEO 15%; Claude 30% | only 17 bad teams added one; smallest gap the test could see 0.208 yards a carry, above the 0.20 bound; no gap read | **couldn't see it** |
| H330 two-way tight end | CEO 20%; Claude 25% | **+0.14** yards a run (+0.00 to +0.27), beats 89.7% of shuffles (95% needed); +0.2 found 59% of the time | **couldn't see it** |
| H331 it takes two | CEO 30%; Claude 25% | 5 teams added two, 12 added one; smallest visible gap 0.39; no gap read | **couldn't see it** |
| H332 8+ yards in equal parts | CEO 20%; Claude 10% | back **53%** (37 to 69), line **24%** (5 to 44), caller **23%** (6 to 41) | **couldn't see it** |
| H337 one lineman ruins it | CEO 30%; Claude 20% | weakest man **-0.05** points of stuffs per step (-0.32 to +0.22); +0.5 found 95% | **failed** |
| H338 vision and balance | CEO 50%; Claude 30% | both against vision +4.4% (-1.5 to +10.3), against balance -0.2% (-3.1 to +2.6); planted skills found 12% | **couldn't see it** |
| H339 running QB helps the back | CEO 55%; Claude 60% (+0.2 yards), 35% with the call held | **-0.04** yards (-0.12 to +0.04); +0.2 found 100% | **failed** |

Intervals are 90%. Claude's ranges before the run: H328 line minus back +0.15 (-0.15 to +0.50), **missed low**; H330 inside;
H332 line share 45% (25 to 65), **just missed low** at 24%, back and caller inside; H337 inside; H338 inside; H339 the row's
+0.2 (0 to +0.4) **missed**, the call-held +0.12 (-0.05 to +0.30) inside.

## H328: stuffs (`rp_shares.py`)

- 92,268 backs' runs, 2017-2024; 18.3% stopped at or behind the line. "Over expected" holds situation and men in the box.
- One man one step better: back 1.87 points of stuff rate, line (all five) 1.53, caller 0.56, QB 0.33.
- Draws where the line is above the back: 19%; back above line: 81%. Neither reaches the 90% the rule asks.
- **Of everything fitted,** the front (defense-season) is 52%, back 21%, line 14%, tight ends and fullbacks 11%, caller 2%,
  QB 1%. Counting ends and fullbacks as blockers, as the earlier split did, blockers (25%) edge the back (21%). That reading
  is not the rule.
- The lasting part of one run is 1.2%. The other 99% is the matchup on the day and luck.
- **Planted:** line 50, back 20 came out held 7 of 20 times (35% power); equal shares came out held 2 and failed 4 of 20. A
  real line-first split of that size would usually read as nothing.
- **Movers (reading):** a back who changed team kept little of his stuff rate (r +0.14, -0.02 to +0.30, 84 pairs); his new
  team's earlier stuff rate told a bit more (+0.27, +0.06 to +0.45). A line with three or more of its five back and a new lead
  back kept its stuffs (+0.34, +0.19 to +0.49, 89 team pairs); with fewer back, +0.22 (-0.05 to +0.45). These lean to the
  line; the split above leans to the back. Team stuffs include the scheme and the division's fronts, so the two aren't the
  same question.

## H332: an 8-yard run (`rp_shares.py`)

- 103,647 runs, 2016-2024; 16.2% gained 8 or more. Shares among line, back and caller; with the QB counted too: back 45%,
  line 21%, caller 20%, QB 14%.
- **The "held" half of the rule could never have fired.** Made-up data with exactly equal thirds came out held 0 of 20 times
  (failed 2). The rule asked each 90% range to sit inside 15 to 55%, and the split is not that precise. A made-up line-first
  split came out failed 13 of 20 times. The real split is neither, so the verdict is *couldn't see it*; the CEO's equal
  thirds are not ruled out, and not shown.
- **Against the earlier split** (`CREDIT_DEEPER_RULES.md` A: blockers 48, back 31): that was yards capped at 10, with tight
  ends and fullbacks counted as blockers. Here the target is 8+ and the line is linemen only. Of everything fitted here, line
  plus ends is 21% and the back 24%. The two runs don't agree on who is first, and the earlier one's cruder rebuild also put
  the back first.

## H337: the weakest man (`rp_lineman.py`)

- 4,181 team-games, 2017-2024. Quality = cap share, draft slot and past snaps, equal weights.
- Stuffs per standard step: average quality -0.23 points (-0.53 to +0.04); shortfall of the worst man -0.05 (-0.32 to +0.22).
  Beats 46.6% of shuffles.
- **Planted:** 0.25 points per step found 42% of the time, 0.5 found 95%, 1.0 100%; nothing planted, 2%.
- **Positive control:** average quality goes with more yards before contact (+0.06 per step, +0.02 to +0.10), so the quality
  stand-in does measure something.
- **The odd one:** at equal average, a *bigger* shortfall went with *more* yards before contact (+0.06, +0.02 to +0.09),
  the opposite of a weak link. One reading: the same average with one weak man means four better ones.
- Games where only the worst man is a backup: stuffs -0.67 points against expected (-1.35 to -0.02); no backup: -1.32
  (-1.73 to -0.89); one backup, not the worst: -0.36 (-0.92 to +0.21).
- **Pays:** no (-0.02% of squared error on next game's stuff rate).

| Season | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|
| shortfall slope (points) | +0.20 | -0.48 | -0.76 | -0.19 | +0.14 | +0.15 | +0.21 | +0.15 |

## H329 and H331: adding blockers (`rp_blockers.py`)

- 66 bad team-seasons (bottom 11 in backs' yards before contact, 2018-2023). Added a good proven starter: none 49, one 12,
  two 5. Added any proven starter: none 14, one 24, two or more 28.
- The changes from season to season spread 0.30 yards a carry, so the gap needed to show was 0.208 (H329) and 0.394 (H331).
  The bound written beforehand was 0.20, so H329 stopped by 0.008. The rule was followed; no gap was read.
- With any proven starter (a reading), 0.223 and 0.206: also too coarse.
- "Better than a back or a new caller" and "one isn't enough" were not tested.

## H330: the two-way tight end (`rp_tightend.py`)

- Label from the season before; 18 to 27 two-way ends a season. 42,283 runs with exactly one tight end; 130 team-seasons had
  both kinds.
- Two-way minus one-way, same team-season: +0.14 yards (+0.00 to +0.27). Power: +0.2 found 59%, +0.3 89%, nothing 5%.
- **Box:** 0.13 fewer men (-0.18 to -0.08), situation held. Claude gave this 40%.
- Readings, none clear: across teams +0.03; points a run +0.020 (-0.000 to +0.041); all plays +0.014; dropbacks -0.002;
  play-action extra +0.006; games he misses -0.04 yards (-0.15 to +0.06, 433 games).

| Season | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|
| two-way minus one-way (yards) | +0.03 | +0.46 | -0.06 | -0.06 | +0.41 | +0.34 | -0.09 | +0.09 |

## H338: vision and balance (`rp_back.py`)

- 375 back-seasons, 172 scored pairs (target seasons 2020-2024). Vision and balance are unrelated to each other (r 0.01).
- Against the average alone, both together +4.2% (-2.3 to +10.5): all of it from balance (+4.4; vision -0.2). Added to past
  yards over expected, +0.85% (-2.7 to +4.1): **pays: not shown.**
- **The test is weak:** skills each correlating 0.25 with next season are called held 12% of the time, 0.35 52%.
- **Do they follow him?** Balance repeats +0.29 on the same team and +0.42 (+0.20 to +0.60) on a new one. Vision repeats
  +0.23 on the same team and +0.05 (-0.27 to +0.34, 45 movers) on a new one: vision as measured may be partly the line's.
- Beside size, speed and carries (140 pairs with a forty time), vision and balance alone did better (+9.4%, +1.9 to +16.3);
  adding them to size-speed-carries +3.9% (-4.4 to +11.8). A reading, not the rule.
- **The CEO's names** (read last): Jonathan Taylor's vision ranked 92nd, 71st, 67th, 17th, 88th percentile 2020-2024.
  Kenneth Walker's balance 65th, 51st, 63rd (2022-2024): above the middle, not near the top. The top of the career balance
  list is Derrick Henry, J.K. Dobbins, Nick Chubb; of vision, Phillip Lindsay, Breece Hall, Christian McCaffrey.
- **The pass-blocking bonus can't be tested:** nobody charts a back's pass blocking on free data.

| Season scored | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| both against average | +5.6% | +3.5% | +9.9% | +0.6% | +5.7% |

## H339: the running QB (`rp_qbrun.py`, `rp_qbcheck.py`)

- 103,360 backs' runs, 2016-2024. The QB's running is his designed runs a game in his other starts (mean 1.2, sd 1.5).
  180 of 288 team-seasons had more than one starting passer.
- Call held: -0.040 yards a carry per 2.2 more QB runs (-0.121 to +0.042), beats 22.5% of shuffles. Call not held: -0.043.
  Stuffs, points and box: nothing. Yards before contact, game level: -0.026.
- **Planted:** +0.1 found 60%, +0.2 100%, nothing 6%.
- **Checks added after the run (not pre-registered):** the QB's number constant within his season, -0.037 (-0.12 to +0.05);
  only team-seasons with two passers, -0.049 (-0.13 to +0.03). Same answer.
- **Between seasons** (same back and team, 297 pairs): **+0.149 (+0.058 to +0.223)** per step. A reading, with calls not held
  and a whole off-season of other changes; it agrees with H365's neighboring-season +0.5 points a game in direction.
- **Against the exam's +0.35 yards** (games a running QB started, calls and opponents not held, 23 team-seasons): this test
  uses the QB's usual running over all team-seasons, and finds nothing that size within a season.
- **Pays:** no (+0.08% on next game's backs' yards, -0.19 to +0.35; 4 of 7 seasons better).

| Season | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|---|
| slope, call held | +0.11 | -0.20 | -0.10 | +0.04 | +0.05 | -0.19 | -0.04 | -0.27 | +0.11 |

## Consistency (new measures)

| Measure | Week r | Season r | Verdict |
|---|---|---|---|
| Vision (a back's yards before contact beside his teammates') | 0.18 | 0.12 | trait, weak across seasons (low end 0.002) |
| Balance (broken tackles and yards after contact) | 0.17 | 0.26 | trait |
| Line shortfall (average quality minus the worst man) | 0.96 | 0.36 | trait (mostly the same men starting) |
| Tight end's share of designed runs on the field | 0.84 | 0.58 | trait |
| Tight end's share of dropbacks on the field | 0.93 | 0.69 | trait |
| Tight end's targets a dropback on the field | 0.48 | 0.53 | trait |

## The case against

- **Six "couldn't see it" out of eight is mostly a statement about our tests.** H332's rule could never have said held, and
  H328's found a planted line-first split a third of the time. Both rules should have been power-checked before committing.
- **H337 failed on stand-ins.** The claim is about a lost block on a play. Pay, draft slot and snaps measure who a man is, not
  what he did on that snap. A line whose weak man is a fine player on a rookie deal reads as "weak".
- **H339's within-season design leans on backup games.** The QB number moves mostly when the starter changes, and backup games
  differ in more than legs. A threat that a team builds into its whole offense is absorbed by the team-season. The
  between-season reading disagrees, so "failed" means "not within a season, with the call held".
- **Holding the call may hold part of the effect:** if a running QB lets a team call better runs, that is held away. The
  call-not-held reading (-0.04) says it isn't hiding much.
- **H330's within-team comparison** often pits the two-way man against a weaker backup, so the +0.14 and the lighter box may be
  the better player, not the ambiguity.
- **H328's random-effects shares** move with choices (what counts as a blocker, how the expected rate is built). The earlier
  split and this one put different players first.

## What wasn't checked

- 2025 (the vault). Seasons before 2016.
- No second, independent implementation of the two share fits. Their sampler kept 22 to 39% of draws over three chains;
  convergence wasn't tested further. The planted runs used shorter chains than the real run (500 draws against 1,500).
- The gap between these shares and the earlier split wasn't reconciled.
- H329's and H331's added linemen weren't checked by name against news (week-1 rosters and snap counts only).
- Pays for H328, H329, H330, H331, H332 was not tested, as the rules said.
- `main` lacks two retro-15 fixes (VOE's run defense on runs only; WAR counting QB runs, decision 0114). No VOE or WAR output
  was read; everything here is from play-by-play, participation, PFR, rosters and contracts.

## What was seen before the run

The "Seen" notes in the rows, the run exam's answers, the earlier split's results A, and the findings each row names. Listed in
full in `RP_rules.md`.

## Lines on the run page these would change (`maps/run/RUN_MAP.md`, not edited)

1. **Arrow 14** ("QB's legs → his back's holes: Not measured (H339)"): measured. No gain within a season with the call held
   (-0.04 yards per 2.2 QB runs, -0.12 to +0.04); between seasons +0.15 (a reading).
2. **Step 2** ("one man losing his gap can ruin it (the CEO; H328, H337)"): a weaker weakest man doesn't go with more stuffs
   (H337 failed on stand-ins); the line's share of stuffs couldn't be settled (H328).
3. **Step 3** (vision): yards before contact beside teammates' repeats weakly (season 0.12) and isn't shown to follow him.
4. **Step 4** (balance): repeats 0.26 a season and follows him to a new team (+0.42); forecasts no clear amount.
5. **Where our evidence disagrees, 1** (is a stuff the line's?): still open; a joint split leans to the back (54% against 34%,
   not clear), and the movers reading leans to the line.
6. **Where our evidence disagrees, 2** (can you buy a blocker?): tested, too few teams to see.
7. **The case against this map** ("vision, one lost block, and the running QB" have no test): now tested as above.
8. A new line is possible under step 1: two-way tight ends draw 0.13 fewer men into the box (a reading).

## Technical calls (CEO may veto any)

See [`docs/decisions/0123-run-page-tests.md`](../../../docs/decisions/0123-run-page-tests.md). No publish steps: no pinned
version, champion or shipped output changes.

## What changed in code

- `src/pcf/validation/attribution.py`: expected values from earlier seasons, the crossed-effects shares fit, grouped
  residualizing; tests in `tests/validation/test_attribution.py`.
- `projects/retro/batches/rp_*.py`: the batch's scripts.

## Ideas

None recorded. Nothing here both has 30% odds and would change a shipped output.
