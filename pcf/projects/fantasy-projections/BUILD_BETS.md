# Build bets: `fantasy-projections` v1

Written before any build run (2026-12-23). Every odds, size and pass rule below is copied from the
[brief](BRIEF.md) (and, for the hunch rows, [HUNCHES.md](../HUNCHES.md)) by script; none is rewritten.
H275 and H276 read "pending" in the brief's hunch table; the CEO's odds (40%, 25%, given 2026-12-21)
and Claude's are in their HUNCHES rows and the test table, so they run.

## Tests
No bar in [VALIDATION.md](../../docs/VALIDATION.md) changes. The yardstick is the half-PPR range score on Saturday-run rows ECR ranked (Sunday and Monday games), 2022-2024, with 2025 as the vault. PPR and standard are reported. Intervals are 90%, resampling weeks.

| | Success | Failure |
|---|---|---|
| **ECR-free track, peak goal** | The whole interval of the gain over the ECR bar is above zero | (a miss here alone doesn't stop shipping) |
| **ECR-free track, to ship** | It **matches** the bar: the interval includes zero or is better | Entirely worse than the bar |
| **ECR track, to ship** | It **beats** the bar: the whole interval above zero | A tie or worse: the ECR bar ships in its place |
| **Box-score baselines** | Beats all four: 4-week average, season so far, last season, lasso | Any it doesn't beat ships instead |
| **Ranges** | 80% ranges hold 75-85% overall (70-90% per position) | Outside that |

**Ties go to the simpler model** (rule k). Simplest first: R1, then the lasso, then the net; on the ECR track the blend, then R4.

**Every run reports three cuts** beside the total: **QB** (-3.6% in the exploration), **ECR top 36** (-1.8%) and **departure weeks** (-3.4%). They're reported, not pass conditions. Gains are also saved per season and per position (W13).

**The earlier-seasons check (W14):** the walk starts at 2019, so the ECR-free rungs are also scored on 2019-2021 against the rung below and the box-score baselines, with Elo for team points. A reversal there blocks shipping. ECR has no earlier seasons, so the ECR comparisons can't use this check.

**The vault:** 2025 opens **once**, at the end, after every model and input is final, and is reported as it comes out.

**Amended 2026-12-22: the strongest ECR bar** (the CEO: "We should try to beat the strongest version of ecr"). The table above is unchanged, but the bar it names is stronger:
- Every model and the bar get ranges from the same method: position-and-tier steps or smooth lines on the projection (I1028, `outcome-distributions`), whichever scored better **for that model** on earlier weeks. So ECR never loses because its ranges were coarse.
- **What it changes:** the exploration's tie was R1 -0.16% with coarse ranges on both. With smooth ranges on both, R1 is **-0.79% (-1.33 to -0.31)**, entirely worse, so R1 alone would not ship today. The blend still beats the bar, +0.53% (0.33 to 0.74). The opener, vacated-live and the net aren't in that R1, and their bets add up to about +0.2%, so the ECR-free track is now **more likely than not to miss its ship test**.
- The exploration's numbers elsewhere in this brief use the coarse ranges. The build reports both bars once, so the change can be traced.

## The ladder
Each rung takes the one below's lessons. A new input stays only if it beats its rung without it and beats shuffled copies of itself.

| Step | What it is | What it takes from below | Exploration (2022-24) | The build's bet |
|---|---|---|---|---|
| 0 | R0: box-score lasso and the three averages | | the lasso trails the bar by 5.6% | |
| 1 | **R1**, with the starter fix and the opener total (I990) | Volume holds the room; position-and-tier ranges (they alone lift R0 by 3.5%) | ties the bar (-0.16%); opener +0.39% | opener +0.1% (a fifth, W38). The fix is a **bug fix**, shipped whatever it scores (it's about +0.1% at QB) |
| 2 | **The lasso** (R3) | R1 and the experts' columns as inputs; no correction layer (R2 added nothing) | ties R1 | ties R1 |
| 3 | **The small net** (H274), alongside the lasso | The same table and rows, so only the method differs. One hidden layer, 8 or 16 units, weight decay, early stopping, five seeds | +0.59% over the lasso; ties the bar | +0.1% over the lasso (a fifth) |
| 4 | **Vacated-live** columns, on both | The departure-week loss; the role table is left out (added nothing) | +0.16%; +0.86% in departure weeks | +0.03% overall, +0.2% in departure weeks (a fifth) |
| 5 | **Who takes over** (I1012): the depth chart's next man, and who took the work last time | Vacated-live recovers about a quarter of the departure gap | not tested | see below |
| 6 | **The ECR track:** the blend (I992) and R4 on the best ECR-free rung | The final ECR-free rung as its base, fixed from its walk-forward score before ECR is added | blend +0.51%, R4 +0.60%; a tie between them | blend +0.1%, R4 +0.12% (a fifth). Simpler wins a tie: the blend |

Both the lasso and the net are published and judged on the harness. The headline ECR-free number is the simplest of R1, lasso and net that nothing higher beats with the interval clear.

**Left out of v1:** VOE, WAR, the role table, qb-talent's rating, charted QB columns, the Elo-Vegas gap, the Kalman filter, role-based ranges, the R2 correction. The **opposing defense** (H266, held very small: +0.13% beside a team total) passed, so it is tried again as columns on the lasso and the net, and stays only if it beats shuffled copies there.

## What the build tests
Every open idea homed here, and the two new hunches. Odds and sizes are the rows' own; none is rewritten.

| Row | Claim | Odds | Size (middle, 80%) | Pass rule |
|---|---|---|---|---|
| I995 | Composing pays most where volume just changed | 50% | 2× the average gain (1× to 4×); not shrunk, it's a ratio (exploration: 1.0-1.4×) | R1's gain over the lasso on changed rows against all rows, 2019-2024 (no ECR needed) |
| I1004 | ECR's edge is early season and new faces | 55% | weeks 1-4 carry 2× their share (1× to 3.5×); a share, not shrunk | The gap's share against the rows' share, with its interval |
| I1010 | The net on the fixed line plus vacated-live beats R1, interval clear | 45% | row: +0.3% (-0.2 to +0.8). **Build bet +0.1%** (W38: its pieces measured about +0.5% together) | Against R1, 2022-2024, then the vault |
| I1011 | A QB's missing receivers and linemen add to his projection | 25% | +0.2% on QB (-0.3 to +0.9); not measured, not shrunk | QB rows, beside shuffled copies |
| I1012 | Who takes over adds in departure weeks, interval clear | 40% | +0.8% there (-0.3 to +2.0); not measured, not shrunk | Departure rows beside vacated-live, against shuffled copies |
| H275 | Nets work on condensed, not raw, information | CEO 40%, Claude 40% | the net's edge over the lasso on the expert table minus its edge on the raw table: +0.4 points of range score (80% -0.4 to +1.2); a method on the same data, so it can lose | The same small net and lasso on R0's raw box-score columns and on R3's expert columns: the net's edge is larger on the expert table, interval above zero |
| H276 | A working run game makes the QB's week easier | CEO 25%, Claude 20% | +0.2% on QB rows (80% -0.3% to +0.9%), a new column | The team's run-game forecast and the matchup pressure as QB columns beside the net, against shuffled copies. Its plain twin is I1013 (the matchup pressure alone, no run-game condition: Claude 30%, +0.2% on QB, -0.3% to +0.8%) |

- **H275 and H276 are not run until their odds are written** (the charter's "every bet states its odds first").
- **H269's "pays" test re-runs** with the thirds cut correctly.
- **A planted-effect check** (W37) comes before any new null.
- **Other open ideas** that fit this data but are homed elsewhere (I8 and I6 at N11, I945 at D13, I941 waiting on prop lines) are listed in the report with why they didn't run (charter, "Every build runs the backlog").

## The hunch rows, as recorded

| # | Date | Who | Project | The usual way | Our bet | CEO's confidence and expected size | Claude expected | How it was tested | Verdict | Size | Real? | Pays? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H266 | 2026-12-21 | CEO | fantasy-projections (home: fantasy-projections' exploration) | Matchup is a ranking nudge; the team total carries most of it | **The opposing defense changes how well every skill player does**: "We need to incorporate the defense as an input too, obviously. The opposing defense will influence the effectiveness of the quarterback or any other skill position." Confidence given 2026-12-21: "I am 30% confident in the defense hunch." Data wall: observable (opponent allowed rates from play-by-play; team-efficiency's defense EPA; dline-play's matchup pressure; VOE's defense sums) | 30% (no size) (the CEO, 2026-12-21) | Claude **35%** on the claim as worded: the opponent's shrunk allowed rates by position add to the best ECR-free rung (which carries the Vegas total if I990 graduates); middle +0.3% (80% -0.2% to +0.9%). Side bet: **65%** that they add beside the lasso with no Vegas total. **For it:** the opponent's allowed yards a carry +0.43% on rushing (I227), qb-talent's opponent rate. **Against it:** receiving got nothing (I227); the closing total already prices the defense. Takes I991's place | The exploration: by position, beside the best rung and beside the lasso alone; planted-effect check first (W37) | **held, very small** (fantasy-projections' exploration, 2026-12-21; closed as proposed, the CEO, 2026-12-21: "I don't object to any of your proposed verdicts") | +0.13% (+0.04 to +0.22) beside the closing total, beats 19 of 19 copies but near the fit noise (0.11%); side bet beside the lasso alone +1.31% (+1.00 to +1.64): held. Inside Claude's range | yes | barely; clearly beside a model with no team total |
| H269 | 2026-12-21 | CEO | fantasy-projections (home: fantasy-projections' exploration) | The range comes from the player's history and position | **Where the experts disagree, the performance varies most**: "I am 30% confident that where the experts disagree - both current week and a cumulative sum of past weeks - will forecast the largest variance in performance and efficiency." Data wall: observable (ecr_sd per week from 2021) | 30% (no size) (the CEO, 2026-12-21) | Claude **55%**: this week's ecr_sd and its running sum over past weeks forecast the size of the miss (points and yards a touch) beyond position and rank band; middle: the top third of disagreement misses 15% more than the bottom third (80% 5% to 30%). Side bet: **30%** that the running sum adds beyond this week's. Pays (ranges on the ECR track): +0.3% (-0.1% to +0.8%) | The exploration: absolute miss on ecr_sd now and summed, beside position and band; ranges widened by it, on the R4 track | **held for points (small); failed for yards a touch and the running sum** (fantasy-projections' exploration, 2026-12-21; closed as proposed, the CEO, 2026-12-21: "I don't object to any of your proposed verdicts") | the most disputed third misses 6% more (+1 to +11) at tight rank; yards a touch +3% (-2 to +8); the running sum +0.09%; ranges by disagreement -0.7%. Claude's 15% middle: below it | yes, small | no **Note (round 2, 2026-12-21):** the pays test (ranges by ecr_sd third, -0.7%) used thirds cut wrongly (I993's correction); the verdict on points (tight rank control) stands, and the pays test re-runs in the build |
| H275 | 2026-12-21 | CEO | fantasy-projections (home: fantasy-projections' build) | A neural net is a method choice judged case by case; on football data it has lost to the lasso (F47) | **Neural nets work on condensed information, not raw data, and work better the more our experts condense**: "Maybe because neural nets really just work on condensed information and not just the raw data. So maybe we could see if that actually holds to be true, or we can see if neural nets are going to work more and more as we condense more and more data through our experts." Data wall: no new data; the same rows with raw box-score columns against the experts' columns | 40% (no size) (the CEO, 2026-12-21: "h275; 40%. h276; 25") | Claude **40%**: the same small net beats the lasso by more on the experts' columns (R3's table) than on the raw box-score columns (R0's table), the difference's interval above zero; middle +0.4 points of range score (80% -0.4 to +1.2). **For it:** the net won on 18 condensed columns (H274) and VOE's net on play-level data lost (F47). **Against it:** R0's table is also small and per game, not raw plays, so the contrast is weaker than the claim | The build: the same small net against the lasso on R0's raw box-score columns and on R3's expert columns; the gain on the expert table larger | open | | | |
| H276 | 2026-12-21 | CEO | fantasy-projections (home: fantasy-projections' build) | A QB is judged on his own passing efficiency and the opponent | **A working run game makes the quarterback's week easier, and ECR sees it**: "they see how much pressure is being put on the quarterback. Is the run game performing well? If the run game is performing well, that takes off a lot of pressure off the quarterback. The quarterback doesn't have to make really tough throws. They can really lean on the run game to take up the hard yards and the close yardage, and then the quarterback can kind of exploit the defense because now the defense has to focus on the run game." (conditional: the QB's efficiency given the run game; a plain twin follows with the odds.) Data wall: observable (rushing EPA and success, line-play's run blocking, dline-play's matchup pressure; pressure in play-by-play) | 25% (no size) (the CEO, 2026-12-21: "h275; 40%. h276; 25") | Claude **20%** on the claim as worded: the team's run-game forecast (rushing EPA and success, line-play's run blocking) and dline-play's matchup pressure, as QB columns beside the net, improve QB rows; middle +0.2% (80% -0.3% to +0.9%). **Plain twin:** I1013. **Against it:** qb-talent's opponent rate and the team total already carry much of the game environment; round 2's QB information columns added nothing | The build: the team's run-game forecast and the matchup pressure as QB columns, beside the net | open | | | |

## Addendum, 2026-12-24: the rerun on `player-opportunity` version 3
The CEO, in the build chat: "Merge player-opportunity, publish it, and rerun fantasy on it". Written
before any scored v3 result. **Seen when writing:** round three's own results (F1050-F1053: volume
+3.46% of squared error, PPR points from volume +0.78%, backs most, 2019-2024) and which columns of
this build's frame changed (no scores). Same procedure, rules and seeds as the v2 run; the blend
stays on the lasso. All sizes are v3 less v2 on the same 12,650 yardstick rows, 2022-2024, half-PPR
range score; all bets are Claude's.

| Bet | Middle | 80% range | Odds the 90% interval sits above zero |
|---|---|---|---|
| Lasso | +0.20% | −0.05% to +0.50% | 55% |
| ECR blend (on the lasso) | +0.07% | −0.03% to +0.22% | 40% |

Narrower side bets: RB gains most on the lasso (70%); at tight end the blend stays behind ECR (85%);
no ladder choice, kept or killed column, or hunch verdict changes (80%).

## Addendum, 2026-12-26: the blend's base moves to the net
The CEO, in the build chat: "Switch the fantasy blend to the neural net". Written before the net blend
is scored in PPR or standard scoring, or on 2021. **Already seen:** half-PPR 2022-2024 (+0.87%
against the ECR bar, 90% 0.57 to 1.15, mostly 2022), the lasso blend in all three formats (PPR
+0.66%, standard +0.81%) and the net against the lasso without ECR. All bets are Claude's, on the
12,650 yardstick rows, 2022-2024, as a gain in the range score.

| Bet | Middle | 80% range | Odds the 90% interval sits above zero |
|---|---|---|---|
| PPR: net blend against the ECR bar | +0.90% | +0.60% to +1.20% | 95% |
| Standard: net blend against the ECR bar | +1.10% | +0.80% to +1.40% | 97% |
| PPR: net blend over the lasso blend | +0.25% | −0.05% to +0.55% | 40% |
| Standard: net blend over the lasso blend | +0.25% | −0.05% to +0.55% | 40% |

Side bets: tight end stays behind ECR in PPR (85%); on 2021 the net blend does not reverse against
the ECR bar (90%); the gain over the lasso blend is smaller in 2023-2024 than in 2022 (70%).
