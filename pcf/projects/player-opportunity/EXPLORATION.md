# player-opportunity: the exploration

> **Status:** explored 2026-11-30 (the CEO: "Start now"), discovery only, 2016-2024 (the 2025 vault untouched). Four looks in `explore/` (scripts and their outputs; every script re-runs to the same output). **GO.** The verdicts below are proposed; the CEO closes the hunches.

**What we expect** is in `BRIEF.md` (a restaurant's night). Only what went against it is explained in detail below.

## The window and the data (technical calls, for veto)

1. **Rows:** running backs (fullbacks included), wide receivers and tight ends, by the game's roster position, in regular-season games they played (offense snaps above zero). 51,410 player-games over 2016-2024.
   - Every test is **given that he plays**. Whether he plays belongs to participation and availability (F53).
   - The counts match opportunity-quality's on every row.
2. **Targets and carries:** targets are pass attempts with a receiver; carries are rush attempts with a rusher. Two-point tries are left out.
3. **Designed and undesigned (FTN's `read_thrown`, 2022-2024):**
   - designed: the first read (`1`) or a designed throw (`DES`);
   - undesigned: the second read (`2`), a checkdown (`CHK`) or the scramble drill (`SD`).
   - The split is 65% designed, 34% undesigned and 1% unlabelled. By position, undesigned is 24% of receivers' targets, 36% of tight ends' and 63% of backs'.
   - Only three seasons are open.
4. **Snap share:** his offense snaps over the most offense snaps any teammate had that game (snap counts, known live).
5. **History:** his last 8 games played (any team, any season since 2016; for the read types, since 2022). Forecast rows need at least 3 earlier games.
6. **Tests:** walk-forward least squares, each season fit on the seasons before.
   - Test seasons are 2019-2024, or 2023-2024 for FTN.
   - Gains are a share of the baseline's squared error, with 90% intervals from 1,000 team-season bootstrap draws. "Counts" means the interval clears zero.
   - Gains per season are printed beside each pooled gain (W13).
7. **H142's efficiency:** last season's receiving yards over expected per target and catches over expected per target, both from opportunity-quality's expected values, pulled toward zero by 40 targets.
   - Skill-over-expected's only receiving trait is the receivers' catch rate, so these stand in.
8. **H144's chain:**
   - **The team's targets and carries** come from its own last 8, the opponent's last 8 allowed, the team's spread and the game's total (`team_game.pregame`, known before kickoff).
   - **The game-total route:** the game's plays come from both teams' last 8 plus the total. The team's share comes from the gap between the two teams' last 8 plus the spread.
   - **The player's forecast** is the team's forecast × his last-8 share.
9. **H147's backcast:**
   - **The model:** a linear model fit on one league week, the latest before the game. Its inputs are snap share × position, the team's pass rate and the team's targets.
   - **The run back:** it's applied to the player's last 8 games. Its outputs are the mean backcast share and the mean gap (actual minus backcast), for targets and carries apart.
   - **A variant:** trees on the latest 4 weeks, since one week is about 600 rows.
10. **The smoother (exploratory):** a local-level Kalman filter on each player's target and carry share.
    - **Its setup:**
      - the noise-to-drift ratio is picked per position on 2016-2018;
      - the drift is 4× at a season break;
      - a player starts at his position's mean, with the spread between players as his uncertainty.
    - The ratio was picked with each player's own scale, which is a shortcut. The build should fit it by likelihood.
    - **The plain cousin:** a recency-weighted share (an exponential moving average, its weight picked per position on 2016-2018).
11. **H143's chances:** a logistic model per player-play, on 2017-2024 participation.
    - **Scaling:** each play's chances are scaled to sum to 1 across its on-field RB, WR and TE.
    - **Inputs:**
      - position;
      - the role table from his previous season (roles-archetypes: snap share, targets a pass play, carries a run play, depth), with a rookie flag and the position's median when it's missing;
      - the situation (down, distance, red zone, shotgun, score, personnel), crossed with position.
    - **Fitting:** each season is fit on the seasons before.
    - **Coverage:** 97.2% of plays' opportunities went to an on-field skill player. QB carries are left out.
    - **Timing (rule m):** this is the retrospective form, since on-field lists are known after the season.
12. **H145's missing starter:**
    - **A starter** has 60%+ of the team's snaps over its previous 3 games, or is the top back with 40%+. He misses a game after playing the previous one: 792 absences over 2017-2024.
    - **The candidates** are teammates who play and have a share over the previous 3 games.
    - **The next man up** has the highest previous share at the starter's position, other starters aside.
    - **The nearest role** is the Euclidean distance on last season's coordinates z0-z3 (z4 and z5 drift in meaning, per the registry).
    - **Teammates without coordinates** get the farthest distance and a flag.

## The noise ceiling (first)

| Next game's | The position's average, squared error | The hindsight oracle (his same-season mean, the game left out) removes | His last-8 mean removes | Split-half r (odd and even games) |
|---|---|---|---|---|
| Targets | 9.64 | 49.6% | 44.4% | 0.91 |
| Targets + carries | 27.92 | 59.1% | 53.8% | 0.95 |

- **The room beyond the last-8 mean is about 5 points** of the position average's error: roughly 10% of what the last 8 leaves. Every gain below is out of that room.
  - The oracle is this season's mean, not a true ceiling. Within-season drift lets a recency-aware forecast beat it, as the carries results below show.
- **Fitting noise:** the fits are least squares (no seeds), and the trees' seed is fixed.
  - The intervals are game-to-game luck, not fitting noise.
  - Two runs in a row give the same output for every look.

**Re-runs changed nothing that mattered (W18):**
- **Missing starters:** H145's first run needed every teammate to have role coordinates and kept 64 absences. That was a mistake; with the fix there are 691. Its verdict moved from "tie" to "counts".
- **Row order:** two bootstrap inputs were unsorted, which moved two intervals in the third decimal. They're sorted now.
- **The leaky yardstick run:** a first yardstick run (in the second look) joined inputs made only for games the player played, and filled the rest with the median. That told the board who played. It's void, and the fourth look redoes it without the leak.

## The hunches

| # | The bet (short) | The CEO's odds | Pass rule | Result | Proposed verdict |
|---|---|---|---|---|---|
| H141 | Designed opportunities repeat; undesigned ones are noise | 60% | Designed r beats undesigned r for WR and TE (difference above zero); pays if undesigned counted for less beats plain targets | **WR+TE game to game: designed r 0.61, undesigned 0.29**, a difference of +0.33 (+0.30 to +0.35). Per target it holds too: half the signal by 1.6 designed against 2.4 undesigned targets. **Backs: no difference** (0.32 and 0.32). **Pays:** keeping the two apart beats plain targets by +0.15% for WR+TE (+0.04 to +0.27), +0.31% beside snap share, and +0.33% for all three positions (+0.51% beside snaps). Backs tie. An undesigned target is worth 0.82-0.85 of a designed one | **held** (receivers and tight ends; not backs), small |
| H142 | Ability confounds undesigned opportunity | 70% | Undesigned share's link to efficiency beats designed share's (difference above zero); pays if efficiency adds to undesigned targets | Last season's yards over expected per target: designed r +0.27, undesigned +0.25, a difference of −0.02 (−0.07 to +0.04). With snap share taken out: +0.14 and +0.11. Catches over expected: the same. Backs: the same. **Pays:** efficiency adds nothing to next game's undesigned targets (−0.08%, a tie), and nothing to designed (a tie) | **failed** |
| H143 | Opportunity chances, summed, forecast better than counts | 30% | Summed chances beat plain counts (above zero); pays if ranges are no worse calibrated | The model reads plays well. **In place of the counts it loses:** targets −4.7%, carries −2.3%, all opportunities −3.7% (all worse, every season). **Beside the counts it adds:** targets +0.59% (+0.39 to +0.79), all opportunities +0.31%, carries 0. **Ranges:** the chances' own 80% ranges cover 87% and are 4.7 targets wide, against Poisson on counts at 81% and 4.0 wide | **failed** as worded; it adds a little beside the counts (retrospective form only) |
| H144 | Team first: the team's volume, then each player's share | 70% | The chain beats players' own counts (above zero); the game-total step holds only if it beats the offense's direct forecast | **Team volume:** the line and the opponent add about 2-3 points to the team's own last 8 (targets: 7.0% to 8.9% of the league average's error removed). **Players:** carries +1.15% (+0.11 to +2.14), +1.30% beside snaps; targets +0.33% (−0.09 to +0.75), a tie; all opportunities +0.51% (−0.05 to +1.08), a tie, but +0.64% (+0.09 to +1.19) once both sides have snap share. His own counts still add beside the chain (+0.33%). **The game's total first:** targets −0.07% (worse), carries and all opportunities tie | **held in part:** carries yes, targets a tie, the game-total step failed |
| H145 | The closest role takes a missing starter's snaps; efficiency decides the rest | 40% | The nearest role's snap gain beyond the next man up is above zero | **691 absences.** The nearest role adds beside the next man up: +0.62% of the snap-gain error (+0.12 to +1.05). The next man up matters more: +11.3 points of snap share against +2.5 for the nearest role (plus +1.0 for each unit closer). **The efficiency half fails:** a stand-in's undesigned gain doesn't follow his efficiency (r −0.03, −0.10 to +0.05, 348 stand-ins). His designed gain follows the starter's designed targets (r +0.24, +0.16 to +0.31): the role passes down, not the skill | **held in part:** the role half yes, small beside the next man up; efficiency no |
| H146 | Schemes design the spread; random opportunity is spread the same everywhere | 70% | Designed concentration repeats season to season, **and** undesigned concentration differs between teams no more than 19 shuffled copies | **Designed concentration is a team trait:** split-half r 0.77 (copies' best 0.33); season to season r 0.35 (+0.10 to +0.53). **But undesigned concentration is one too:** split-half r 0.47 against the copies' best 0.29; season to season 0.19 (−0.03 to +0.35). Same coach against a new coach: 51 and 13 team pairs, too few to read | **failed** as worded (the second half); the designed half held |
| H147 | The backcast: today's model run over the past, and the gap | 25% | The pair adds beside the counts and the control (above zero) and beats 19 copies; pays if the same on the yardstick | **Own test:** all opportunities +0.07% (+0.01 to +0.14), targets +0.20%, carries +0.04%, beside the chain, counts, snaps and the control. 19 copies: best −0.01%. The tree version is the same. **Yardstick:** beside his last-8 share and the control, the pair adds +0.23% to receiving yards (+0.12 to +0.35) and +0.43% beside participation. Rushing: 0 beside crude, +1.16% beside participation. **But the simpler cousin, his last-8 share per snap, adds the same** (+0.27%, +0.77%; rushing +1.16%), and the pair adds nothing beside it (+0.00%, +0.00%; rushing −0.04%) | **held, small; the simpler share per snap carries it** (rule k: the simpler side ships) |

**Claude's odds before the tests** (`HUNCHES.md`), on each claim as worded: H141 65%, H142 60%, H143 45%, H144 60%, H145 35%, H146 35%, H147 20%.

## The methods

1. **Counts by type** (H141, H142, H146; 2022-2024).
2. **Opportunity chances** (H143): the play-level model is good at reading plays. Its log score a play is −0.24 for carries against −1.59 for an even split, and −1.58 against −1.61 for targets. But a target's receiver is hard to call from the situation and last season's role.
3. **Team first** (H144).
4. **The backcast and the smoother** (H147 and Claude's exploratory method).
   - **The smoother's level beats the recency-weighted share:** targets +2.07% (+1.81 to +2.31), carries +1.00%, all opportunities +1.51%, in every season.
   - **The recency-weighted share beats the last-8 share on carries** (+5.7%), not on targets (a tie).
   - **The smoother's gap (its backward pass) adds nothing beside its level:** −0.09% on all opportunities. What pays is the forward filter: a recency weighting that starts a new player at his position's mean.
5. **The missing starter** (H145).

## The fourth look: the yardstick (next game's receiving and rushing yards)

Every board row (player × game, whether or not he played it) gets the player's state after his last game played before it. Each input is scored beside his last-8 share and the control, with 19 copies shuffled within each week.

| Added input | Receiving, beside crude | Receiving, beside participation | Rushing, beside crude | Rushing, beside participation |
|---|---|---|---|---|
| The base itself: last-8 share + the control | +0.81% | +0.29% | +2.72% | +1.31% |
| H147's backcast pair | **+0.23%** (+0.12 to +0.35) | **+0.43%** | +0.01% (tie) | **+1.16%** |
| His last-8 share per snap (the simpler cousin) | **+0.27%** | **+0.77%** (+0.60 to +0.95) | −0.02% (tie) | **+1.16%** (+0.83 to +1.50) |
| The backcast pair, beside the share per snap | +0.00% | +0.00% | +0.00% | −0.04% |
| The smoother's level (and gap) | +0.08% | +0.05% | −0.10% | −0.03% |
| The recency-weighted share | +0.05% | +0.02% (tie) | −0.17% (tie) | −0.04% (tie) |

Bold rows count: the interval clears zero, and the gain beats all 19 copies.

**What it says:**
- **The backcast is opportunities per snap in disguise.** A model fit on today's week says what share a player's snaps should earn. The gap is how much more (or less) he got per snap. The plain ratio, share over snap share, carries all of it.
- **It's a player's trait** (the first look's last section, added after this one; `CONSISTENCY.md`).
  - Receivers' and tight ends' targets per snap repeat 0.74 season to season (split halves 0.75, game to game 0.35).
  - Backs' carries per snap repeat 0.85 (0.93 and 0.70).
- **It pays most beside participation,** whose snap forecast it multiplies: forecast snaps × opportunities per snap. That's the last step of the CEO's H144 chain ("forecast the opportunity share for each player based on their forecasted snaps share").
- **The smoother and the recency-weighted share don't carry to the yardstick.** The crude forecast already weights recent games (its last-4 inputs), so the recency the own tests found is already in PCF's baseline.

## Against the frame (a restaurant's night)

**What matched, one line each:**
- Designed targets repeat more than undesigned ones, by more than expected (+0.33 r, where we guessed +0.15).
- The game's total adds nothing beyond each offense's own forecast.
- The nearest role adds little beyond the next man up.

**What went against it:**
- **Recency is the big lever for carries in the own tests, and none of the hunches named it.**
  - A back's carry share moves fast (committees, injuries, a new lead back).
  - A recency-weighted share beats the last 8 by +5.7% on next game's carries. The last game's share minus the last-8 share alone adds +5.9% beside the chain.
  - The smoother's level beats the recency-weighted share by another +1.0% on carries and +2.1% on targets, mostly by starting new players at their position's mean.
  - **On the yardstick it is already there:** the crude forecast's last-4 inputs carry it, and neither the smoother nor the recency-weighted share adds beyond them.
  - The reservations book is rewritten from week to week for backs, and PCF already reads the latest page.
- **Opportunities per snap is the new lever:** share over snap share, beside participation's snap forecast, adds +0.77% to receiving yards and +1.16% to rushing. The CEO's backcast found it, and the plain ratio carries it. In the frame, it's how many guests a table seats per hour it's open.
- **Undesigned targets don't follow skill.** The frame had walk-ins going to the waiter who clears tables fastest. They don't: undesigned share links to efficiency no more than designed share does. A checkdown goes where the play sends it (the back, the tight end), and that is a team habit (H146's second half) as much as a designed target is.
- **The chance model loses in place of counts, by 3.7%.** The frame expected a tie.
  - Counts know this season's role.
  - The play-level model knows last season's role table and the situation.
  - It adds only beside the counts (+0.3%).
- **The team-first chain pays on carries, not targets.** The line and the opponent move a team's runs (game script) more than its targets.

## The backlog (ideas that fit this data)

- **I191** (usage momentum, rest of season): its next-game cousins were tested here, as the control and the recency-weighted share. Recency pays on carries, strongly, and not on targets. Its own test (a 6-game snap trend, rest of season) stays in the build.
- **I152** (role drift, next season) and **I5** (rookies improve in-season) fit the build's next-season and rookie rows. The smoother's start at the position mean touches I5, but isn't its test.
- **I149** (players add up to their team, rest of season) is left to the build. H144's chain is its next-game first half.
- **I138, I51 and I220 with H135** are about who plays, so they're outside these rows (given that he plays). They stay in the build.
- **I183, I189, I213, I214, I215, I252 and I253** (N2's and N12's graduates on the play mix and the tax) feed the team volume, H144's first step. They stay in the build.
- **I145** needs the CEO's yes, and **I184, I203 and I250** fit the next-season and range work. They stay in the build.

## The case against

- **Three seasons of FTN.** H141, H142 and H146 rest on 2022-2024, with 2023-2024 as the test seasons. FTN's read is a charter's judgment from the film, not the play call.
- **Given that he plays.** Every own-test row is a game the player played. The yardstick (fourth look) is the only test that includes the games he missed.
- **The smoother's setup is a shortcut.** Its ratio was picked with a scaling shortcut on 2016-2018. Part of its gain over the recency-weighted share could be the start at the position mean, which a plain shrinkage would also give. The build should test shrinkage alone.
- **The chance model is one model.** A richer one, using this season's role, could beat the counts. "Failed" here is for this form.
- **H145's starter rule is arbitrary** (60% of snaps over 3 games). Its gain is small, and 2024's is negative (−0.5%).
- **Many rows were printed, and several gains are tiny** (+0.07%, +0.15%). With about 60 comparisons, one or two "counts" could be luck. The ones to trust are those with every season positive, or near it.
- **The fourth look wasn't pre-registered as a look,** though H147's pays rule named the yardstick.

## Go / no-go

**GO.** Opportunity has room (about 10% of the last-8 mean's error), and four levers pay:
- **Opportunities per snap beside participation's snaps:** the yardstick's clearest gain (+0.77% receiving, +1.16% rushing). The CEO's backcast found it; the plain ratio ships.
- **The team's volume from the line and the opponent,** for carries (+1.2% to +1.3%). It counts on the yardstick only in the void first run, so the build re-scores it without the leak.
- **Designed and undesigned targets kept apart,** for receivers and tight ends (+0.15% to +0.5%; 2022 on).
- **Recency, with a start at the position mean,** on the own tests. The yardstick's crude forecast already has it, so it matters only where a model lacks it.

**Closed here:** efficiency as the driver of undesigned targets (H142), the chance model in place of counts (H143), the game's total first (H144's step), and the undesigned spread as chance (H146's second half).

**What the build would be** is drafted after the CEO's reading.
