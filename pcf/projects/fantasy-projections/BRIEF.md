# Brief: Fantasy projections v1 (`fantasy-projections`)

**Status:** agreed (the CEO, 2026-12-21: "yes i agree with the brief as drafted") · **Layer:** product · **Cadence:** in_season

> Drafted after the [kickoff](KICKOFF.md) and both [exploration](EXPLORATION.md) rounds. The CEO, round 2: "given that we're tying ECR, that's great. I think we can ship it. It's ready to build, and we can always come back for version 2 and version 3." This build is the **gate-1 candidate** ([ROADMAP.md](../../docs/ROADMAP.md), "Product gates").

## The usual way
The industry builds a **stat line** and scores it: team volume (plays, pass/run split), then player shares (targets, carries), then efficiency, then touchdowns, then the league's scoring rules. Ranges usually come from each player's historical spread by position and tier. The consensus (ECR) averages many experts' ranks and is hard to beat: it beats every box-score baseline PCF has built (`baselines#F9`).

## Analogies
- **Insurance pricing, frequency × severity.** Model how often and how big separately, then multiply. Opportunity is frequency (steady, the player's own); efficiency is severity (noisy). It predicts that composing parts pays most where a player's volume just changed.
- **Weather forecasting, model output statistics.** A physics model builds the raw forecast; a thin fit on its past misses fixes the bias and the spread.

## CEO hunches
The CEO's words as recorded in [HUNCHES.md](../HUNCHES.md). The CEO gives confidence only, no size.

| # | The CEO's words | CEO | Verdict so far |
|---|---|---|---|
| H265 | "I want to use voe and war as inputs and I am 40% confident that those inputs will reduce error." | 40% | **Failed:** -0.27% |
| H266 | "We need to incorporate the defense as an input too, obviously. The opposing defense will influence the effectiveness of the quarterback or any other skill position." ... "I am 30% confident in the defense hunch." | 30% | **Held, very small:** +0.13% beside the closing total; +1.31% beside the box-score lasso |
| H267 | "I am 20% confident that the margin between elo's predicted points and the Vegas implied team points will reduce error." | 20% | **Failed** |
| H268 | "I am 25% confident that the combination of different grains on rates and efficiencies will improve forecasts, such as per drive or per game or per play or per pass or per run." | 25% | **Unclear, leaning held:** pays beside a plain model, not clearly beside the experts |
| H269 | "I am 30% confident that where the experts disagree - both current week and a cumulative sum of past weeks - will forecast the largest variance in performance and efficiency." | 30% | **Held for points (small); failed for yards a touch and the running sum.** Its "pays" test used wrongly cut thirds and re-runs here |
| H270 | "I am 40% confident that ecr overreacts to efficiency rather than volume when it comes to last week's game." | 40% | **Failed, the opposite:** ECR slightly under-reacts to efficiency |
| H271 | "I am 15% confident that roles and archetypes influence the ceiling and floor forecasts of skill players." | 15% | **Failed** for ranges |
| H272 | "I'm about 30% confident that if we're looking at reads and like accuracy and separation and contested catches, that kind of things, is a more high level reporting from FTN or any other source. I think that would kind of show more for a quarterback." | 30% | **Failed** (some columns are QB traits; none paid) |
| H273 | "I would be about 15% confident that if we use our roles and archetypes, plus obviously performance and effectiveness for an individual player that is coming back from an injury, or if they're leaving because of an injury, we can forecast that team's position group better than ECR ... I would guess that ECR doesn't know exactly who's going to take over." | 15% | **Failed:** ECR leads in departure weeks; returns lean our way |
| H274 | "I am 10% confident that a very, very simple neural net will tie or be better than the linear regression. Partly because it can do interaction effects quite well." | 10% | **Held:** the net beats the lasso by 0.59% |
| H275 | "Maybe because neural nets really just work on condensed information and not just the raw data. So maybe we could see if that actually holds to be true, or we can see if neural nets are going to work more and more as we condense more and more data through our experts." | pending | **Open: confidence pending, tested in the build** |
| H276 | "they see how much pressure is being put on the quarterback. Is the run game performing well? If the run game is performing well, that takes off a lot of pressure off the quarterback. The quarterback doesn't have to make really tough throws. They can really lean on the run game to take up the hard yards and the close yardage, and then the quarterback can kind of exploit the defense because now the defense has to focus on the run game." | pending | **Open: confidence pending, tested in the build** |

## Methods
1. **The composed stat line** (R1): arithmetic on the experts' forecasts. Explainable and cheap; assumes the parts multiply cleanly.
2. **A lasso on the line and the experts' outputs:** adds each column on its own; misses combinations.
3. **Exploratory, a small neural net** on the same table: can learn combinations; harder to explain, and its win leans on one season (2022).

The CEO chose to ship the net beside the lasso. A shallow tree and a Kalman filter tied and were dropped.

## What we expect
**The weather service, updated.** The stat line is the physics model, ECR the experienced human forecaster, and the lasso or net the statistics on top. The kickoff expected the physics model to trail the human and need the statistics to catch up. Instead:

- **The physics model alone ties the human** (R1 -0.16%, interval includes zero). The correction layer added nothing, and position-and-tier ranges already held (82%).
- **The human still sees things we don't,** in three places: quarterbacks, players you'd start, and departure weeks.
- **The human with our model beats the human,** by only about 0.5-0.6%.

So the few results we expect:
- The ECR-free models **tie the ECR bar**, the net closest; beating it outright is unlikely.
- The ECR track beats the bar by about **0.1%** (the exploration's 0.5-0.6% shrunk to a fifth). It could come out a tie.
- New inputs add **under 0.5% each** overall; the room is in the three places above.
- 80% ranges hold **75-85%**.
- Nothing here re-fits an expert: a miss in volume, touchdowns or yards goes back to its owner.

Reports explain in detail only what goes against this.

## The noise ceiling
From the exploration (2022-2024, half-PPR):
- **Room:** knowing actual volume would remove 24% of the range score, volume and touchdowns 58% (touchdowns are close to luck), the team's actual points 7% (32% at QB).
- **Repeatability:** points repeat at 0.81-0.90; ECR's misses by player barely do (-0.29 to 0.25).
- **Fit noise:** 0.11% across row orders. Read any gain under about 0.15% as noise.

## The question
For every QB, RB, WR and TE in next week's games: what fantasy points will he score, with a floor and a ceiling, in any scoring format, and can our own numbers beat FantasyPros' consensus?

## Why it matters
It's PCF's first end-to-end product and the charter's "at least as accurate as ECR". A user gets a median, floor and ceiling in their own league's scoring. The misses also show which experts need work.

## Terms
- **Standard terms** ([glossary](../../docs/GLOSSARY.md)): ECR, range score (pinball loss), walk-forward history, known-at, as_of, vault, benchmark, rank-to-points curve, variant.
- **New terms:**

| Term | What it means |
|---|---|
| **Stat line** | A player's forecast passing, rushing and receiving yards, touchdowns, catches, interceptions, fumbles and 2-point plays for one game. Points come from scoring it |
| **ECR bar** | The best of three walk-forward fits of ECR to points: a lasso or ridge on rank, the experts' spread (`ecr_sd`), position and rank band, or the rank-to-points curve. It is what we're judged against. **It carries the best ranges we have, the same as our models** (amended 2026-12-22, below) |
| **ECR-free / ECR track** | Models that never read ECR / models that do |
| **R0** | The box-score lasso: the plain baseline |
| **R1** | The composed stat line: the experts' forecasts multiplied out, nothing fitted on top |
| **R2** | R1 plus a walk-forward correction. It added nothing and is dropped |
| **R3** ("the lasso" below) | A lasso per position on R1 and the experts' outputs |
| **R4** | The best ECR-free rung plus ECR, this week's and past weeks' |
| **Blend (I992)** | ECR bar + k × (ours − bar), k fit walk-forward by position (about 0.2 at QB, 0.35-0.45 elsewhere) |
| **Starter fix** | The expected starting QB gets his team's implied passing TDs times his forecast snap share. R1 had given him only about 61% of them |
| **Opener total** | The opening spread and total, known by Saturday, turned into each team's implied points (2023 on) |
| **Vacated-live** | The expert's forecast of each teammate's snap, target and carry shares when a top player is out |
| **Departure week** | A regular (40%+ of snaps over his last four games) who played the last game doesn't play. Rows are his position group's |
| **Return week** | A regular plays after 3+ team games out |
| **ECR top 36** | Players ECR ranks 36th or better at their position |
| **The miss map** | R1's range score minus the bar's, summed by position, rank, week, news and so on, to show where we lose points. It describes; it isn't a test |

## Builds on
| Project | What we use |
|---|---|
| `player-opportunity`, `participation`, `availability` | Targets, carries, snap share, chance of playing |
| `td-expert` | Touchdowns scored and thrown |
| `crude-forecaster` | Passing, rushing and receiving yards |
| `skill-over-expected` (retrospective, completed seasons only) | Catch rate |
| `elo`, the `openers` table part | Team implied points: Elo before 2023, the opener from 2023 |
| `vacated-opportunity` (`vacated-live`) | Who absorbs an absent player's work |
| `baselines` | ECR, the four box-score baselines |
| `explore/engine.py` (this project) | The walk-forward range code, lifted into the package |

**Already tried, don't redo:**
- **Closed hunches:** VOE and WAR as inputs (H265), the Elo-minus-Vegas gap (H267), role-based ranges (H271), charted QB columns (H272), the role table around injuries (H273).
- **Closed ideas:** the ECR over-reaction correction (I994), ranges by volatility (I996), the Kalman filter (I997), qb-talent's rating (I1000), team-share QB touchdowns (I1001), the news-weeks split (I1003), the shallow tree (I1005), roles plus vacated-live as a bundle (I1006; vacated-live alone graduates).
- **A round-1 result that was an artefact:** "we lose most where the experts disagree" (I993). The thirds were cut with rows that had no `ecr_sd`, so it measured rank. Cut correctly, no third differs.
- **A leak that was caught:** a fitted team-points column shared its name with the real outcome, so R1 saw actual touchdowns and "beat" ECR by 4%. The build keeps the assert and the scramble check.

## Assumptions
| Assumption | How it's handled |
|---|---|
| The experts' walk-forward histories are honest inputs | Gateway and leakage checks; but *which* experts exist was chosen while looking at 2022-2024, so expect less on new seasons |
| The opener is visible at the Saturday run | Known-at rule `espn_openers`; check the live fetch, and fall back to Elo if it's missing |
| Models fit on closing lines can be fed the opener | How the exploration tested it; re-check by season |
| Scoring only players who played is fair | It leaves who-plays untested; the live output carries the chance he plays |
| Depth charts mean the same thing before and after 2025 | They don't quite (weekly to 2024, daily from 2025): check I1012 on both before the vault |
| Every input can be made live | `crude-forecaster` isn't in the live run yet; that's needed before gate 2 |

## Goals
1. **An ECR-free projection that beats ECR:** the peak goal (the CEO: "version 1 should definitely be judged on if we can beat ECR without any input from ECR. That would be the absolute peak goal").
2. **An ECR-aware projection that beats ECR,** shown beside it ("We should have both an ignorant and an aware model so they can show ... why we fail on some things").
3. **Honest floors and ceilings** in any scoring format.
4. **A map of where we lose,** pointing at the expert to fix.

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

## Inputs and outputs
**Inputs:** the table above, each through the `as_of` gateway at the Saturday run (Thursday games at the Thursday run). Expert outputs come only from walk-forward histories (rule e). ECR (Saturday snapshot and earlier weeks) goes to the ECR track only.

**Outputs:** player-game, in the [standard schema](../../docs/ARCHITECTURE.md) (keys, `as_of`, `quantity`, `mean`, `q10`, `q50`, `q90`, `model`, `model_version`, `run_id`, `train_end`, `cadence`).
- **The stat line is stored** (one `quantity` per stat) and **scored at read time**, so every format comes from one forecast.
- **Points and ranges** are saved ready-made for half-PPR, PPR and standard. For a custom format the reader scores the line and builds ranges from the stored walk-forward lines and actuals scored the same way.

**Interface card (draft):**

```yaml
interface:
  inputs: player-opportunity, participation, availability, td-expert, crude-forecaster, skill-over-expected,
    elo, openers, vacated-live; baselines/ecr (ECR track only)
  outputs: stat line and fantasy points per player-game, variants r1, lasso, net, ecr_blend
    (r4 only if it beats the blend); points scored at read time for any format
  grain: player_game (QB, RB, WR, TE; next game)
  interval: q10, q50, q90 from walk-forward misses by position and volume tier
  cadence: in_season
  known_at: the Saturday run (Thursday run for Thursday games)
  model: none until built
  how_to_use: ECR-free variants anywhere; never read an ecr_* variant as a feature that is later
    compared with ECR. Forecasts assume he plays; the chance he plays travels beside them
  feeds: start-sit, the prediction ledger (gate 3), rest-of-season (v2)
```

The registry's `depends_on` for this project (today `outcome-distributions`, `prospects`, `crowd`, `kicker-dst`, none built) is replaced with the real inputs when the build starts.

## How it will be used
- **The CEO's weekly projections** (gate 1), then dashboards for friends (gate 2) and the ledger (gate 3).
- **Start/sit** reads its medians and ranges.
- **Its miss cuts** say which expert to work on next.

## Product gate 1
> **Internal product:** it **matches** ECR (VALIDATION section 6) on 2021-2025, the vault opened once. Claude's odds: 60% by the 2027 draft.

This build is the candidate. Read here: scored on 2022-2024 plus the 2025 vault, because 2021 is the ECR fit's first training season and Saturday snapshots start in 2022.

**Not in gate 1:** kickers and defenses, rest of season, rookie-specific work, outcome distributions beyond these ranges. Weekly automation is gate 2.

## Technical calls (Claude's; the CEO can veto any)
1. **The lasso and net forecast points, not stats.** For half-PPR, PPR and standard they are fit per format. A custom format gets R1's line scored that way plus the model's half-PPR adjustment over R1. That last step is untested: the build checks it on PPR and standard against the direct fits.
2. **The ECR track's base** is picked on the ECR-free walk-forward score before ECR is added.
3. **Team points:** Elo before 2023, the opener from 2023; yard scaling held to 0.7-1.3.
4. **The chance he plays** is carried beside each forecast, not multiplied into the judged number.

## Plan
One build session, run overnight; heavy steps in the background.
1. Package code in `products` (lift the range code), with the gateway, leakage and scramble checks.
2. Ladder steps 0-4, then I1012, then the ECR track.
3. The tests in the table above.
4. The earlier-seasons check, then the vault once.
5. RESULTS.md with the interface card and the case against.

**The case against, to carry into RESULTS:** the ECR track's edge is small (+0.08% in 2023); the net's win over the lasso leans on 2022 and tight ends; "matches ECR" hides QB; departure weeks are flagged at inactives, so a Saturday user can get less than those rows show.
