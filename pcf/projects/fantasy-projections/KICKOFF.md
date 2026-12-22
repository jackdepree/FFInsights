# Kickoff: fantasy projections v1 (`fantasy-projections`)

> Strategy chat, 2026-12-21. The CEO: "Merge retro 13 and kick off fantasy-projections v1". This was chosen over `prospects` after the CEO asked when to build the public and production products. The roadmap's checkpoint at the 2027 draft is "a first end-to-end product (weekly fantasy projections with uncertainty) working on historical data."

**The question:** for every QB, RB, WR and TE in next week's games, what fantasy points will he score, with a floor and a ceiling, in any scoring format (PPR, half, standard, custom)? And how far are those points from ECR?

**Why v1 skips the registry's dependencies.** The registry lists `outcome-distributions`, `prospects`, `crowd` and `kicker-dst` as inputs, and none of them is built. v1 is deliberately thin. It uses only what is done, and each missing piece stays a named gap. Its other job is to show which experts move the final number (experts are feature makers).

## The usual way

The industry's projections (FantasyPros' sources, ESPN and the sites behind ECR) build a **stat line**, then score it.
1. **Team volume:** plays, then the pass/run split.
2. **Player shares:** targets and carries.
3. **Efficiency:** yards per target and per carry, catch rate.
4. **Touchdowns:** from red-zone shares or from yards.
5. **Score the line** with the league's rules.
- **Ranges** are usually a floor and a ceiling from each player's historical spread, often by position and tier.
- **Consensus** (ECR) averages many experts' *ranks*, and it is hard to beat: F9 shows ECR beats every box-score baseline PCF can build (range score 1.382 against the lasso's 1.446, 2022-2024).

**PCF's version** of the stat line, from built experts:

| Line | Source (done) |
|---|---|
| Targets, carries next game | `player-opportunity` (snaps × share per snap × team volume) |
| Who plays | `availability`, `participation` |
| Yards (pass, rush, receiving) | `crude-forecaster`'s lasso, or opportunity × an efficiency rate |
| Touchdowns (scored, thrown) | `td-expert` |
| Receptions | targets × catch rate (`skill-over-expected`, F14) |
| Interceptions, fumbles, 2-pt | **gap**: season rates, shrunk |
| Ranges | **gap** (`outcome-distributions` is unbuilt): walk-forward residual quantiles by position and tier, as the baselines did (79-81% held, F12) |

## Two analogies

1. **Insurance pricing: frequency × severity.**
   - Actuaries don't model the total claim cost directly. They model how many claims (frequency) and how big each one is (severity) separately, then multiply.
   - The two parts have different stability: frequency is steady, severity is noisy.
   - In football, opportunity is frequency and efficiency is severity. F1 and F36 say the share is the player's and steady, while efficiency is noisy.
   - **It predicts** that composing parts beats a direct points model mainly for players whose volume changed: a new team, a new role, an injury ahead of them.
2. **Weather forecasting: model output statistics.**
   - Physics models give raw forecasts that are biased and too sure of themselves. Forecasters fit a thin regression of the observations on the raw outputs, which corrects the bias and sets the spread.
   - In football, the composed stat line is the raw model, and a small calibration layer on its walk-forward misses fixes the bias and the ranges.
   - **It predicts** that the layer's gain is mostly in the ranges and the extremes (the high-volume players), not the middle.

## The data menu (W30)

| Data | Years | Known at | Note |
|---|---|---|---|
| Each expert's walk-forward forecasts (player-opportunity, crude-forecaster, td-expert, availability) | 2016-2024 (+2025 vault) | the Saturday run | the stat line's parts |
| nflverse weekly player stats | 1999- | after the game | actual fantasy points, any format |
| FantasyPros ECR (weekly, rank-to-points curve) | 2021-; Saturday snapshots 2022-2024 | Saturday | the bar (`baselines/ecr`) |
| Baselines: last 4 games, season so far, last season, lasso | 2016- | Saturday | VALIDATION section 6 |
| Collected prop lines (The Odds API) | 2026 season only | as collected | a live check later, not v1's yardstick |

- **Data wall (W26):** everything is observable. Fantasy points are counted from box scores.
- **Not on the menu:** kickers and DST (`kicker-dst` unbuilt; v1 leaves them out), and rookies' first game beyond what player-opportunity already gives from draft-slot.

## Technical calls (Claude's; the CEO can veto any)

1. **Positions:** QB, RB, WR and TE. Next game first; rest of season is v2.
2. **Two tracks** (the CEO, 2026-12-21: "Yes run two tracks where one incorporates ecr and the other is ignorant"). The **ECR-free track** (R0-R3) never reads ECR and must **match** the ECR bar: the 90% interval of the range-score gap includes zero or is better (VALIDATION section 6). The **ECR track** (R4: the best ECR-free rung plus ECR inputs, this week's and past weeks', all known before kickoff) must **beat** the ECR bar. The ECR bar is the better of the isotonic rank curve and the CEO's lasso or ridge on ECR (rank, ecr_sd, position, band), fit walk-forward for PPR and half-PPR.
3. **Scoring:** the stat line is stored and scored at read time, so every format comes from one forecast. The yardstick is half-PPR, with PPR and standard reported.
4. **Ranges:** walk-forward residual quantiles (q10, q50, q90) by position and volume tier.
5. **The yardstick:** the range score on Saturday-run rows, 2022-2024 (ECR's rows), with 2025 as the vault, opened once. All four box-score baselines are reported too.
6. **Ladder:**
   - R0, ECR-free baselines (the lasso);
   - R1, the composed stat line;
   - R2, R1 plus the calibration layer (analogy 2);
   - R3, a direct lasso on the experts' outputs, to test whether composing beats it (analogy 1);
   - R4, the ECR track (call 2).

## The CEO's first answers (2026-12-21, word for word)

> "We should fit a lasso or ridge regression on ecr to predict ppr and half-ppr to compare with our projections. I would be interested in using past ecr ranking as inputs to the forecast, as long as there is no leakage of course. I want to use voe and war as inputs and I am 40% confident that those inputs will reduce error. We need to incorporate the defense as an input too, obviously. The opposing defense will influence the effectiveness of the quarterback or any other skill position. Can you give me your ideas so that I can create my own hunches alongside your ideas?"

How each part landed (recorded 2026-12-21 as H265 and H266; the two-track call is call 2 above):

- **The ECR regression (a technical change, taken).** Today's ECR baseline maps rank to points with an isotonic curve per position (`pcf.baselines.ecr`). The CEO's version is a lasso or ridge on ECR's rank, the experts' spread (`ecr_sd`), position and rank band, fit walk-forward per position for PPR and half-PPR. Whichever of the two scores better becomes **the ECR bar**, so the bar only gets harder.
- **Past ECR as an input (decided: two tracks).** It's point-in-time safe: last week's ranking, and even this week's Saturday snapshot, are known before kickoff. But under VALIDATION section 6, a product that reads ECR must **beat** ECR, not match it. It also limits training to 2021 on. The CEO chose two tracks. The ECR-free ladder stays judged on matching, and a rung R4 (the best ECR-free rung plus ECR inputs) is judged on beating the ECR bar.
- **VOE and WAR reduce error: H265, the CEO 40%.** The data-wall check: all observable (VOE's job values are last season's, `use_in` = season + 1; WAR has an in-season unit-game projection and player-season ratings). Claude: **35%**, that the pair beside the best rung without them improves the half-PPR range score; middle +0.3%, 80% -0.3% to +1.0% (a new column, but mostly a talent prior that the experts' rolling inputs already carry). What's known: WAR adds +1.01% on the team-yards yardstick beside the crude forecaster (F741), and non-QB values barely follow a mover (F442).
- **The opposing defense: H266, the CEO 30%** (Claude 35%; I991 was folded into it). What's known: the opponent's shrunk allowed yards per carry added +0.43% on rushing, but nothing on receiving (I227, N5); qb-talent's +2.7% next-game gain came mostly from the opponent's allowed rate. The obvious-input check: the Vegas implied team total (already in the data) prices the defense, so the defense is tested beside it (I991).

## Claude's ideas (2026-12-21, in `IDEAS.md`, homed in this exploration)

Each has Claude's odds and size on the half-PPR range score (lower is better; "+" means less error), against the best rung without it, 2022-2024 Saturday rows.

| Id | Idea | Odds | Middle (80% range) |
|---|---|---|---|
| I990 | **The market's implied team total** (from the closing spread and total) as the team-volume anchor in the stat line: points expected for the team, split by each player's TD and yardage shares | 70% | +1.0% (+0.2% to +2.5%) |
| ~~I991~~ | *Folded into H266.* **The defense beside the market:** the opponent's shrunk allowed rates by position (yards a target, a carry, a dropback; TDs allowed) add beyond I990 | 35% | +0.3% (-0.2% to +0.9%) |
| I992 | **A disagreement blend:** ECR bar + k times (ours minus ECR bar), k fit walk-forward per position. Beats the ECR bar (the R4 track) | 55% | +1.0% (-0.3% to +2.5%) |
| I993 | **Where the experts disagree, ECR is worst:** our edge over ECR grows with `ecr_sd`, highest tercile against lowest | 60% | gap 2 points of range score wider (0 to 5) |
| I994 | **ECR overreacts to last week:** the ECR bar's miss leans against last week's points minus the 4-game mean; correcting it helps | 45% | +0.4% (-0.2% to +1.2%) |
| I995 | **Frequency × severity:** the composed line's gain over the lasso is mostly in players whose volume just changed (new team, a starter ahead injured, role change) | 50% | 2× the average gain in that group (1× to 4×) |
| I996 | **Ranges by the player's volatility** (role-table archetype and his own past spread) instead of position and volume tier: 80% ranges land 77-83% and the range score improves | 55% | +0.5% (-0.2% to +1.2%) |
| I997 | *Exploratory:* **a Kalman filter for share and efficiency** (each player's true level drifts week to week; the filter learns how fast) instead of rolling windows. Assumes smooth drift; jumps (injuries, trades) break it, and per-player state costs a bit more | 30% | +0.4% (-0.5% to +1.5%) |

## Claude's earlier odds (held until the hunches, now written)

- R1 matches ECR (the gap's 90% interval includes zero or better): 55%; gap +1.5% (80% -1% to +4.5%)
- R1 beats ECR outright: 12%
- R1 beats the lasso: 85%
- R1 beats R3 (composing beats a direct lasso): 45%
- R2's gain over R1 is mostly in the ranges: 65%
- R2's 80% ranges hold 75-85%: 75%
- Where we disagree most with ECR, we're right more than half the time: 40%

## The CEO's hunches (2026-12-21, word for word; rows in `HUNCHES.md`)

| Id | The CEO's words | CEO | Claude |
|---|---|---|---|
| H265 | "I want to use voe and war as inputs and I am 40% confident that those inputs will reduce error." | 40% | 35%, +0.3% (-0.3 to +1.0) |
| H266 | "The opposing defense will influence the effectiveness of the quarterback or any other skill position." ... "I am 30% confident in the defense hunch." | 30% | 35%, +0.3% (-0.2 to +0.9); 65% beside the lasso alone |
| H267 | "I am 20% confident that the margin between elo's predicted points and the Vegas implied team points will reduce error." | 20% | 15%, +0.1% (-0.2 to +0.4); scored on players, team points and team yards (W32) |
| H268 | "I am 25% confident that the combination of different grains on rates and efficiencies will improve forecasts, such as per drive or per game or per play or per pass or per run." | 25% | 30%, +0.3% (-0.3 to +0.9) |
| H269 | "I am 30% confident that where the experts disagree - both current week and a cumulative sum of past weeks - will forecast the largest variance in performance and efficiency." | 30% | 55% (top third misses 15% more, 5% to 30%); 30% that the running sum adds beyond this week's |
| H270 | "I am 40% confident that ecr overreacts to efficiency rather than volume when it comes to last week's game." | 40% | 35%, +0.3% (-0.2 to +0.9); plain twin I994 |
| H271 | "I am 15% confident that roles and archetypes influence the ceiling and floor forecasts of skill players." | 15% | 40%, +0.2% (-0.2 to +0.7); broader twin I996 |

All seven are observable in free data (the data-wall check is in each row).

## What we expect (W16)

**The analogy: the weather service.** The composed stat line (R1) is the physics model: it builds the week from parts (team points, shares, efficiency, touchdowns). ECR is the experienced human forecaster, who reads the same sky plus the news. The correction layer (R2) is model output statistics: a thin fit on past misses that fixes the bias and the spread. Weather offices found that the model plus statistics catches the human on average but rarely beats them alone, and the human with the corrected model beats both. So we expect:

- **R1 lands near ECR** but a little behind it (about 1.5% worse on the range score), and clearly ahead of the lasso.
- **R2 closes most of the gap,** mostly through the ranges: 80% ranges land 75-85%.
- **R4 (ours plus ECR) beats ECR** by about 1%, its gain coming from the weeks where we disagree and the experts disagree with each other (H269, I993).
- **The team-points anchor (I990) is the largest single input;** the defense, VOE and WAR, Elo's gap and more grains each add 0.5% or less.
- **The parts feed, not redo:** player-opportunity gives volume, td-expert touchdowns, the crude forecaster yards. This project shouldn't re-fit any of them; where it misses, the miss goes back to the expert that owns it.

Only results against this frame get detail in reports.

## Next

A Sonnet session runs the exploration on 2022-2024: the noise ceiling first, then the planted-effect check, then each hunch and idea above, ending in go or no-go.
