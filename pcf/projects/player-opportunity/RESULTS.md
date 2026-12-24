# Results: Player opportunity (`player-opportunity`)

> Written by Claude at the build's end, 2026-11-30 (night). Every number is from the scripts and outputs in `build/`; the odds were written first ([`build/ODDS.md`](build/ODDS.md), commit 0587183). Technical calls: [decision 0066](../../docs/decisions/0066-player-opportunity-build.md), 36 calls for the CEO's veto.

**Date:** 2026-11-30 · **Brief:** [BRIEF.md](BRIEF.md) · **MLflow experiment:** `player-opportunity` · **Run:** `3eb90c49c3e6446b9cea9af222e5184b` (v1; not yet registered as champion: that waits for the merge)

## In short

Next game's targets and carries for every rostered back, receiver and tight end come from **participation's snap forecast × his pulled share per snap × his team's forecast targets (carries)**, the team's volume forecast from its own last 8 and the opponent's last 8 allowed. Against his last-8 counts it removes **11% of the squared error on opportunities** (targets plus carries, games he played, 2019-2024, every season), and the team's volume adds **another 1.9%**. The betting line adds nothing beside the opponent, so the Saturday form ships. Designed and undesigned targets apart (rung 3) tie, so the ladder stops at rung 2. On the yardstick the shipped forecast adds **+1.4% to receiving yards and +3.7% to rushing yards beside participation**. The 80% ranges are too narrow for backs (72% by the exact measure).

**Against the frame** (the restaurant's night):
- **The walk-ins don't need their own book.** The frame expected designed and undesigned targets to forecast apart (H142 held in the exploration). In the build, with the team's covers and the table's share already in, the split adds nothing (+0.01%; +0.11% even reading FTN without its two-week lag).
- **The table's booked share is mostly "the tables open tonight".** Rung 1's whole gain over the counts is participation's snap forecast: the counts plus that snap forecast tie rung 1 (−0.18%), and rung 1 with his own last-8 snap share in its place loses to the counts (−0.54%). The per-snap share still pays on the yardstick beside participation (+0.46% receiving, +1.24% rushing).
- **Team first was worth more than expected:** +1.9% on opportunities, not about +1%.
- Matched in one line: the night's covers × the table's share is the right shape (rung 1 clears the counts on every season), and it reads snaps, the opponent and the pull rather than redoing them.

**Scorecard:** MLflow run 3eb90c49 (`ladder.txt` logged) · **Vault:** closed (2025 never read) · **Versions tried:** rungs 0-3 plus the line and Saturday forms; 2 logged runs (71fc0c1c superseded: it lacked the per-snap rates)

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | Rung 1 against rung 0: opportunities +10.99% (+9.90 to +12.14), copies' best −43.4%. Rung 2 (Saturday) against rung 1: +1.91% (+1.48 to +2.31), copies' best −0.56%. Range score: rung 2 < rung 1 < rung 0 for every position (opportunities: 0.709, 0.716, 0.765) |
| Calibration and range coverage | 80% ranges, randomized: targets 77-80%, carries (backs) 72.8%, opportunities (backs) 72.1%, (WR) 76.7%, (TE) 78.8%. Inclusive: 80-98%. **B7 failed** for backs (too narrow) |
| Leakage | Every state from games played strictly before (tested); FTN's 14-day cut; the shipped rows as_of the Saturday run, 0 of 558,779 at or after kickoff; train_end ≤ as_of asserted; I259's coverage check 1.000/1.000 on every frame; the vault unread |
| Earlier seasons (W14) | 2014-2015 with stand-ins: rung 1 against rung 0 −0.67% (−1.57 to +0.26), rung 2 Saturday against rung 1 +0.31% (−0.50 to +1.08): ties, no reversal |
| Football sanity (CEO review date) | Pending: backs get the most from the opponent (carries +2.75%), the line helps yards but not volume, rookies are under-forecast all season |
| CEO spot-check (2026-12-01): what was checked | Rung 2's team volume (the opponent's last 8 allowed): `build/spotcheck_team_volume.txt`. Windows hold only earlier games (0 of 500 mismatches); the weights make football sense; of rung 2's +1.91%, the fitted own volume carries +1.61% and the opponent +0.28% (+0.12 to +0.45; carries +0.64%, targets a tie). What ships doesn't change |

## The bets (odds written before any result)

| # | Bet | Odds | Result | Size against the range |
|---|---|---|---|---|
| B1 | Rung 1 beats his last-8 counts on opportunities | 65% | **Held**: +10.99% (+9.90 to +12.14), all 6 seasons | Far above (+0.6%, −0.2 to +1.5): participation's snap forecast is most of it |
| B2 | Rung 1's per-snap rate counts on receiving beside participation | 80% | **Held**: +0.46% (+0.35 to +0.58), copies' best +0.01%, all 6 seasons | Inside (+0.2 to +1.4) |
| B3 | The same on rushing | 80% | **Held**: +1.24% (+0.83 to +1.65), copies' best +0.04%; 2024 only +0.08% | Inside (+0.3 to +2.2) |
| B4 | Rung 2 clears rung 1 on carries | 60% | **Held**: +2.75% (+1.93 to +3.52), all seasons | Above (−0.2 to +1.8) |
| B5 | H145's chain counts on rushing without the leak | 55% | **Held**: rung 2 Saturday +3.65% (+3.04 to +4.24) beside participation; +2.33% beside the per-snap rate too | Above (−0.2 to +1.0) |
| B6 | Rung 3 clears rung 2 on WR/TE targets | 40% | **Failed**: +0.01% (−0.12 to +0.13) | Inside (−0.15 to +0.5) |
| B7 | 80% ranges cover 75-85% for every position | 65% | **Failed**: backs 72% (randomized); WR/TE carries 96-98% inclusive | |
| B8 | A rung reverses on the earlier seasons | 10% | **Didn't happen** (ties) | |
| B9 | Each shipped rung beats its 19 copies | 90% | **Held** (rung 1 copies' best −43.4%, rung 2 −0.56%) | |
| B10 | FTN's lag costs rung 3 half its gain or more | 45% | **Held, on ties**: +0.11% without the lag, +0.01% with it | |
| B11 | Unconditional beats given-he-plays on every rostered row | 95% | **Held**: opportunities +18.62% (+17.12 to +20.16) | |

**Went the wrong way:** B6 and B7 (I gave rung 3 40% and the ranges 65%). Sizes: B1, B4 and B5 landed above their ranges (I underrated participation's snap forecast and the opponent).

## Hunch verdicts

The brief's hunches were closed by the CEO after the exploration. What the build adds:

| # | Hunch | Build evidence |
|---|---|---|
| H142 | Designed opportunities repeat; undesigned ones are noise | Real (the exploration), but **doesn't pay in the build**: rung 3 ties rung 2 (+0.01%). The coefficients: receivers' designed +0.03, undesigned −0.09 beside the shipped forecast |
| H145 | Team first | **Pays more than the exploration showed:** rung 2 +1.91% on opportunities (+2.75% carries, +1.39% targets), every season; on the yardstick +3.65% rushing, +1.36% receiving beside participation. The game's total first wasn't rebuilt (it failed in the exploration) |
| H148 | The backcast (opportunities per snap carries it) | The per-snap rate counts on both boards beside participation (B2, B3) |
| **H135** (**failed**, closed by the CEO 2026-12-01) | After a bye, starters play more and backups less, because they're rested (Claude's 40% on "the heaviest-used third gain 1+ point more than the lightest") | Starters off a bye beat participation by +0.22 (lightest third), +0.54 (middle), +0.34 (heaviest) points of snap share: heaviest minus lightest +0.12 points (−1.60 to +1.66), not 1+. Backups behind the heaviest-used starters lose more (−2.52 points against −0.30 behind the lightest): a side note in the hunch's direction, not tested for chance. I220's correction ties (call 28) |

## Terms

- **Opportunities per snap:** his recency-weighted share of the team's targets (carries) over his recency-weighted snap share, pulled toward his position's rate by n/(n + k), n his weighted snap-games.
- **The Saturday form:** rung 2 without the betting line, made at participation's Saturday run. The kickoff form adds the line (known at kickoff).
- **Unconditional forecast:** the forecast given he plays × participation's chance he plays; its range mixes a point at 0.
- **Randomized coverage:** the share of outcomes whose randomized PIT falls in 0.1-0.9; exact for a count under a right model, where inclusive coverage (a count on a bound counts) overstates.

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F340 | Participation's snap forecast × his pulled share per snap × his team's last-8 volume beats his last-8 counts by 11% of next game's opportunity error | `ladder.txt`: targets +6.88%, carries +10.46%, opps +10.99% (+9.90 to +12.14); unconditional +9.19%; all 6 seasons; copies' best −43.4% | strong | RB, WR, TE, 2019-2024 |
| F341 | Forecasting the team's volume from its last 8 and the opponent's last 8 allowed adds 1.9% more; the line adds nothing beside the opponent | Rung 2 Saturday against rung 1: opps +1.91% (+1.48 to +2.31), carries +2.75%, targets +1.39%; the line beside it +0.09% (−0.04 to +0.24) | strong | all positions; most for backs' carries |
| F342 | On its own target, rung 1's gain is participation's snap forecast: counts plus that forecast tie rung 1 | Rung 1 against counts + participation's snaps: opps −0.18% (−0.60 to +0.24) | strong | next game, given he plays |
| F343 | Without participation's snap forecast (his own last-8 snap share instead), rung 1 loses to the counts | Stand-in form on 2019-2024: opps −0.54% (−1.08 to −0.02); 2014-2015 −0.67% (a tie) | strong | 2014-2024 |
| F344 | Multiplying by the chance he plays removes 18.6% of the error on every rostered row | B11: opps +18.62% (+17.12 to +20.16) | strong | every rostered row |
| F345 | Designed and undesigned targets apart add nothing beside the shipped forecast, with or without FTN's lag | Rung 3: +0.01% (−0.12 to +0.13) with the lag, +0.11% (−0.02 to +0.21) without; 2023-2024, WR and TE | suggestive (2 seasons) | WR, TE, 2022 on |
| F346 | Negative binomial 80% ranges are too narrow for backs' carries and opportunities, about right for targets | Randomized coverage: RB carries 72.8%, RB opps 72.1%; targets 77-80%; WR/TE carries 81%; the shipped history uses them | strong | 2019-2024 |
| F347 | On the yardstick, the shipped forecast adds +1.4% to receiving yards and +3.7% to rushing yards beside participation | `yardstick.txt`: +1.36% (+1.14 to +1.58), +3.65% (+3.04 to +4.24), copies' best ≤ +0.02%, every season; beside the per-snap rate too: +0.90%, +2.33% (`backlog_boards.txt`) | strong | next game |
| F348 | The line helps yards, not volume: with it the yardstick gains more though volume ties | Receiving +1.65% vs +1.36%, rushing +3.81% vs +3.65% beside participation; volume +0.09% (a tie) | suggestive | next game |
| F349 | Rookies are under-forecast all season, not more late: about 0.15 opportunities a game | I5: games 1-8 +0.159 (+0.070 to +0.255), after game 8 +0.151 (+0.011 to +0.277); veterans +0.012; rookie terms tie (+0.27% on rookies' rows) | suggestive | rookies, 2019-2024 |
| F350 | `active` recalibrated on listed rows sharpens the chance he plays, carried by 2022-2024 (flagged small) | I138: log loss on listed rows +12.43% (+9.49 to +14.98); opps on listed rows +3.97% (+1.57 to +6.56), every row +0.43% (+0.17 to +0.71); 2019-2021 −0.0 to −0.3%, 2022-2024 +0.6 to +1.5% | suggestive | listed players |
| F351 | The opponent defense's faced pass rate and shotgun rate add to the team's carries forecast, not its targets, and barely reach players | I183: team carries +0.31% (+0.06 to +0.56; copies' best +0.08%); team targets +0.16% (a tie); players' opps +0.05% (+0.00 to +0.11), targets and carries tie | suggestive | team-games, 2019-2024 |
| F352 | N2's faced-rate forecast holds on the earlier seasons and in both halves of the season, more late | I252: pass rate over expected +1.1% (2010-2017), +1.3% (weeks 1-9), +2.5% (10 on); shotgun +1.7%, +1.3%, +3.4%, all clear | strong | defenses, 2010-2024 |
| F353 | The play-mix tax on the receiving board ties on the forecast-weather seasons | I215: 2022-2024 +0.02% (−0.10 to +0.13); 2019-2021 +0.28% (+0.15 to +0.40) | suggestive | receiving, next game |
| F354 | The schedule part's team-board gain is in the play-mix taxes, not yards a play; dome alone counts on 2019-2024 | I253: three play-mix taxes +0.86% (+0.29 to +1.44), yards a play's −0.01%; dome +0.85% (copies' best +0.35%; 2018 short of its copies), rest −0.09%, prime time −0.00% | suggestive | team yards board |
| F355 | Usage momentum's rushing gain is in rung 1's per-snap rate | I191: beside participation +0.28% (+0.12 to +0.45; 2021 +1.35% carries it); beside participation and carries a snap −0.13% (−0.26 to −0.00) | suggestive | rushing, rest of season |
| F356 | Neither the season trend, the weather or schedule tax, nor the chance the last QB starts adds to the team's targets or carries | I213 −0.07%; I214 weather +0.43% targets (a tie), schedule −0.18%; I51 +0.02%, −0.07% | suggestive | team-games, 2019-2024 |
| F357 | Plain shrinkage toward the position's rate ties or beats the local-level smoother; a k per role doesn't beat a k per position | I257: the smoother −0.56% on opps (−1.03 to −0.07); I189: carries −0.30% (−0.57 to −0.05), targets and opps tie | suggestive | the pull |

## The ladder

| Rung | Method | Result vs the rung below (opportunities, given he plays) | Takeaway carried forward |
|---|---|---|---|
| 0 | His last-8 counts | — | |
| 1 | Participation's snap share × pulled share per snap × team's last-8 volume | +10.99% (+9.90 to +12.14) | The gain is the snap forecast (F342); the per-snap rate pays downstream (B2, B3) |
| 2 | Rung 1 with the team's volume forecast (own last 8, opponent's allowed); Saturday form | +1.91% (+1.48 to +2.31) | The line ties beside the opponent: no line (rule k) |
| 3 | Rung 2 with designed and undesigned targets apart (WR, TE, 2022 on, FTN's lag) | +0.01% (−0.12 to +0.13) | Stops the ladder |
| 4 | Trees | Not run (rung 3 didn't beat rung 2) | |

## Where it misses

Not run through `pcf.validation.misses` (the scorecard harness doesn't know this composite yet). From the build's own looks: rookies are under-forecast by about 0.15 opportunities a game all season (F349); backs' ranges are too narrow (F346); 2024 rushing gains are the smallest (B3 +0.08%, rung 2 on the board +1.76%). Each is an idea below.

## The backlog

| Idea | Verdict | Odds and size |
|---|---|---|
| I5 | **Killed:** the miss is real but flat (rookies under-forecast about 0.15 a game in both halves); the rookie terms tie (F349) | 35% miss clear: held; 20% fix clears: failed; +0.27% inside the range |
| I138 | **Confirmed, flagged small** (carried by 2022-2024; F350); not swapped in for v1 (call 34) | 65%: held; +3.97% inside (0 to +5); all rows +0.43% above (−0.05 to +0.3) |
| I51 | **Not confirmed here:** ties on the team's volume and players (F356); stays graduated for its own claim (a calibrated chance) | 30% and 20%: failed; +0.02% inside |
| I220 | **Killed:** the off-bye correction ties (+0.27%, −0.33 to +0.83; opps +0.09%) | 35%: failed (scored on squared error of the share, the row named the range score: disclosed) |
| H135 | **Failed**, closed by the CEO (2026-12-01) | Claude's 40%: failed |
| I183 | **Confirmed on team carries, flagged small**; ties on players (F351); not added in v1 (rule k on the players' target) | 45% team targets: failed (carries counted); 25% players: failed; +0.16% inside |
| I252 | **Graduated:** clear on 2010-2017 and in both halves (F352) | 70% and 55%: held; +1.1 to +3.4% inside or at the top |
| I189 | **Not confirmed:** k per role ties or loses (F357) | 35%: failed; −0.11% below the range |
| I213 | **Not confirmed for players:** the trend ties the team's carries (F356); its runs-baseline graduation stands | 55%: failed; −0.07% inside |
| I214 | **Not confirmed for players:** neither part counts on the team's volume (F356); its environment graduation stands | 35% and 20%: failed; +0.43% inside |
| I215 | **Doesn't ship** (the weather rule): ties on 2022-2024 (F353) | 25%: failed; +0.02% inside |
| I253 | **Killed** (read 1 fails: it's the play mix, not yards a play; read 2 holds by its test: none of the three beats its copies on both windows, though dome alone counts on 2019-2024; F354) | (1) 45%: failed; (2) 30%: held |
| I257 | **Killed (shrinkage holds):** the smoother ties on targets and carries and loses on opps (F357) | 60% tie: held on targets and carries; the smoother's edge −0.56%, below the range |
| I258 | **Not run:** H144's play-level model refit with this season's role is a session of its own (call 32) | |
| I259 | **Graduated:** `score_input` flags the void frame (coverage 0.84 played, 0.00 not) and passes every fixed frame (1.000/1.000) | 90%: held |
| I246 | **Void as run:** qb-talent's history covers only games the QB played (I259 flags it) and is stamped at kickoff (call 30); re-homed (I343) | 65%: no verdict |
| I191 | **Confirmed beside participation, flagged small** (2021 carries it again), but **adds nothing beside rung 1's carries a snap** (F355) | 35%: held; +0.28% inside |
| I203, I149, I152, I184, I250 | Not run: the brief's second round (rest of season, next season) | |
| I145 | Not run: needs the CEO's yes | |

## The case against

- **Rung 1's 11% is mostly participation's.** On its own target the per-snap structure adds nothing beyond participation's snap forecast (F342), and without that forecast rung 1 loses to the counts (F343). The composite's own new parts are rung 2's +1.9% and the per-snap rate's yardstick gain. If participation's snap forecast is off live (it was fit on the same seasons the composite is scored on, walk-forward), this composite inherits it.
- **The earlier-seasons check is weak.** 2014-2015 use stand-ins (no participation forecast), so they can only test the stand-in form, which loses on the test seasons anyway. Ties there say little.
- **Ranges aren't honest for backs.** 72% where 80% is promised. A product reading q10-q90 for a lead back's carries gets too narrow a range.
- **The alpha pick is near-flat.** 0.1 and 0.2 won on every season, but the gains between weights are small; the choice could be noise.
- **Rung 3 had two test seasons.** FTN's read starts in 2022 and the vault is closed, so "designed targets add nothing" rests on 2023-2024 (8,645 rows).
- **The line on yards.** The kickoff form gains more on the yardstick (F348), so a product made at kickoff should read `*_kickoff`; the Saturday form leaves that on the table.
- **I138's gain is recent-only.** Swapping it in would add +0.43% on every row, carried by 2022-2024; 2019-2021 lose a little.

## Pitfalls

- **Give the board's training seasons the input too.** The first yardstick run gave inputs for 2019-2024 only; the board trains from 2016, so its 2019 fold saw none and every 2019 gain read 0.
- **`score_input` can't score "beside" a frame column** (only beside expert groups); doing it by hand is in `backlog_boards.py`.
- **A history made only for games played is the void frame again** (I246). Check coverage on played and unplayed rows before trusting any downstream history (`coverage_check`).
- **Roles-archetypes' `group` is the position group, not the role:** read `role`.

## Not looked at

Trees (rung 4); the rest of season and next season (the second round); vacated-live's share changes when a teammate is out (it feeds here, not tested beside the shipped forecast); opportunity-quality's value per chance; reconciliation of players to the team (I149).

## Could be improved

1. **Backs' ranges:** a dispersion by usage tier or role (I340).
2. **I138's chance** in the unconditional forecast (+0.43% on every row) if the CEO accepts a recent-only gain.
3. **Rookies' level** (I342).
4. **I183 on the team's carries** once players show it.

## Don't redo

- Designed and undesigned targets as a forecast input beside the team's volume (F345), until FTN has more seasons.
- The line beside the opponent for volume (F341).
- A k per role for the pull (F357), the smoother against shrinkage (F357), an off-bye snap correction (I220), the season trend, the tax and the QB chance on the team's volume (F356).

## Interface card

| | |
|---|---|
| **Inputs** | `player_game` (roster, snaps, game_status, injury), `team_game` (schedule, pregame), `play` (pbp, ftn) through an in-season gateway view; participation's histories (trees_week 2abc96bc, active 1a540654) |
| **Outputs** | `outputs/player-opportunity/<run_id>/history.parquet` (run 3eb90c49), keyed gsis_id, game_id. Shipped: `targets`, `carries`, `opps` (unconditional) and `*_if_plays` (given he plays), mean and q10-q90 (negative binomial, mixed with 0 for not playing); `team_targets`, `team_carries`; `targets_per_snap`, `carries_per_snap` (means). Beside: `*_kickoff` (with the line), `*_rung1` |
| **Level of detail** | player-game (rostered RB, WR, TE) |
| **Interval** | every rostered game, 2019-2024 walk-forward (each season fit on earlier ones from 2016) |
| **Cadence** | in_season |
| **Known at** | participation's Saturday run (the day before kickoff); `*_kickoff` at kickoff |
| **How to use it** | As the volume feature for yards, fantasy points and props: the unconditional mean for projections, `_if_plays` beside a separate chance he plays. Backs' q10-q90 are too narrow (72%): widen before betting on them. Train only on the history (rule e) |
| **Feeds** | fantasy projections and start/sit; td-expert; props; vacated-live; the game simulator; the crude forecaster (I145, with the CEO's yes) |

## Open questions for the CEO

1. **Should the composite's chance he plays be the recalibrated one (I138)?** It adds +0.43% on every row, but only 2022-2024 carry it (2019-2021 lose a little). A yes makes v1.1; a no keeps participation's chance.
2. **Do products made at kickoff read the line form?** The Saturday form ships (the line ties on volume), but the line helps yards on the yardstick (F348). Keeping both saved costs nothing; the question is which one products read.
3. **H135: close as failed?** The heaviest-used starters don't gain more off a bye than the lightest (+0.12 points, −1.60 to +1.66). Backups behind heavy starters do lose more (−2.52 against −0.30 points), which may be worth its own claim.
4. **Is rung 1 worth keeping when counts plus participation's snaps tie it?** It ships because the per-snap rate pays on the yardstick (+0.46%, +1.24% beside participation); the plain form would be simpler on its own target.
5. **One spot-check:** suggested: rung 2's team volume (the opponent's last 8 allowed), the composite's own biggest gain.

## The CEO's answers (2026-12-01)

Relayed word for word by the build chat.

1. **I138's recalibrated chance he plays:** "I do not think we should use the recalibrated chance that someone plays because it's on such a limited scale. If it was like from 2022 all the way to now, then obviously I would say yes, because we can hopefully continue to use it. But because it's only for those couple of years, those 3 years, I do not want it. It's like inflates those data for those years, and then after that we can't even use it, so it's just not really super great. We can always keep it and just use it if we want to stress test something. Maybe we have a bunch that this would fit under, and we want to test a bunch. But for production, for the build, it should not be."
   - The shipped chance he plays stays participation's (call 34 unchanged). I138's walk-forward chance is saved as a stress-test reading only: `build/save_i138_reading.py` writes `<interim>/player-opportunity-build/i138_recalibrated_chance.parquet` (2017-2024, 56,632 rows). Nothing in production reads it (decision 0066, call 37).
2. **The spot-check:** "Yes, the spot checks should be those suggested for. I think those 4 are good." For this build: rung 2's team volume (the opponent's last 8 allowed). See "The spot-check" below.
3. **H135 (relayed later the same day):** "I think we can close it. I think it's fine. It seems like the information you figured out seems like points in the direction that's not true. You can mention why it's not true, and you can also mention what you did not test, because maybe in the future we might want to test that, or I'll have another hunch that kind of reflects the same idea. We can look at this hunch for a baseline or more information or whatever. So you can close it as failed. That's fine."
   - **Closed as failed.** Why it isn't true: heavily used starters gain about the same off a bye as lightly used ones (heaviest third minus lightest +0.12 points of share, 90% −1.60 to +1.66), so rest (stamina) isn't what moves starters' snaps off a bye.
   - **What wasn't tested**, kept as a baseline for a later hunch on the same idea:
     - backups behind the heaviest-used starters losing more off a bye (−2.52 points of share against −0.30 behind the lightest): in the hunch's direction, but not tested for chance;
     - rest measured as the starter's snaps in the games just before the bye, rather than his last-8 season share;
     - a player returning from injury off the bye (his first game back after the week off);
     - efficiency off a bye (yards or EPA a snap), not only snaps;
     - the bye's place in the season (early against late) and whether the opponent is also coming off a bye.
4. **Technical calls and the merge:** "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me. And then after everything, after all the projects, we can push to GitHub." Calls 1-36 stand. Questions 2 and 4 got no separate answer, so under "no vetoes" the build's calls stand: the Saturday form ships with the line form saved, and rung 1 is kept.

## The spot-check: rung 2's team volume (2026-12-01)

The CEO picked the composite's biggest gain: the team's volume from its own last 8 and the opponent's last 8 allowed (F341). The script is `build/spotcheck_team_volume.py`, its output `spotcheck_team_volume.txt`.

- **The rows.** Take 2023 week 10, Baltimore against Cleveland. Baltimore's last 8 averaged 29.2 targets and 33.5 carries. Cleveland's last 8 allowed 25.5 and 24.0. The forecast is 29.8 targets and 28.8 carries (own volume only: 31.0 and 29.7); Baltimore got 23 and 24. The opponent pulls the forecast toward what it allows, and the fit pulls every team toward the league.
- **Point in time.** 500 random test team-games were recomputed by hand from games with an earlier kickoff, and 0 mismatched. Every window holds the last 8 games of each side before kickoff (through week 8 it reaches into last season, as designed).
- **The weights make football sense** and barely move from 2019 to 2024:
  - targets: own targets +0.46 to +0.52, opponent's allowed targets +0.10 to +0.15;
  - carries: own carries +0.37 to +0.39, opponent's allowed carries +0.28.
  The opponent matters most for the run game, as the build found (backs' carries gained most).
- **The alternative: the team's own last 8 only, no opponent.**
  - Team level: the opponent adds +0.83% for targets (+0.51 to +1.15) and +1.64% for carries (+0.97 to +2.24), on top of own-only.
  - Player level, of rung 2's +1.89% on opportunities over rung 1:
    - **+1.61% (+1.24 to +1.97) is the fitted own volume.** It's the team's last 8 pulled toward the league, against rung 1's raw last-8 mean.
    - **+0.28% (+0.12 to +0.45) is the opponent.** Carries +0.64% (clear); targets +0.04% (a tie).
- **What would change the answer.** By week of season, the opponent's part for carries is largest in weeks 1-4 (+3.13%, +1.62 to +4.67), when both windows still hold last season's games. A season-only window would lose exactly those early-season rows. Targets' part is a tie in weeks 1-4 and clear after.

**The verdict: nothing changes in what ships.** The opponent's part is real but small (+0.28% on opportunities). Most of the "+1.9% from the team's volume" is the volume being fitted and pulled toward the league. F341's wording gave the opponent the credit. It now says where the gain comes from (FINDINGS, F341).

## At the merge (2026-12-01)

Merged into main on the CEO's approval (2026-12-01: "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me."). The spot-check (rung 2's team volume) held and changed nothing that ships. Conflicts with line-play and dline-play (IDEAS, FINDINGS, KNOWLEDGE, CONSISTENCY, NIGHT_BATCHES, HUNCHES) kept both sides; the hunch tally was recounted (154 hunches: CEO 70/62/17/5). Status done; the vault stays closed.


---

# The second round: rest of season and next season (2026-12-06)

> Written by Claude at the round's end. Every number is from `build2/*.txt`; the odds were written first ([`BUILD_BETS.md`](BUILD_BETS.md), commit 37776f5; I191's addendum 358cddb, before its run). Technical calls: [decision 0077](../../docs/decisions/0077-player-opportunity-round-2.md), 24 calls for the CEO's veto. **Run:** `07ce31971c704fc7a97c3c75973d0475` (MLflow `player-opportunity`; not registered as champion until the merge). **Vault:** closed (nothing reads a season after 2024). **I145 not run** (the yardstick change waits for the CEO's yes).

## In short

- **Rest of season ships rung 2** (participation's rest-of-season snap forecast × his pulled share per snap × the team's Saturday volume forecast): it removes **11.6%** of the squared error of his last-8 counts on opportunities per team game over the rest of the season (+9.9 to +13.4, every season 2019-2024), and the team's volume adds **2.2%** more (+1.4 to +2.9). On the yardstick's rest-of-season boards, beside participation, it adds **+2.2% receiving and +3.8% rushing** (copies' best +0.01%).
- **Next season ships rung N1, the plain one:** his last two seasons' rates, linear, **+4.1%** over last season's rate (+2.4 to +5.8, every season). Nothing built on it paid: aging's snap share as a composition (**−5.2%**), aging's shares as inputs (I203, tie), the role table's level (tie) and drift (I152, loses to the level).
- **I149 (players add up to their team) pays on the boards and loses on its own target:** −2.4% on rest-of-season opportunities (clear below 0), +0.28% receiving and +1.38% rushing on the boards in place of rung 2. It is saved beside, not shipped.
- **Next game, four small wins:** backs' ranges by usage tier fix coverage (I340), draft capital lifts rookies (+1.7%, I342), the line counts beside the shipped forecast on both boards (+0.2%, I341), and the chance model's summed chances add +0.3% beside the counts (I258).

**Against the frame** (the restaurant's night; round 1's, extended): the night's covers × the table's booked share held again for the rest of the season (R1 +11.6%, R2 +2.2%, every season), and the walk-ins stayed out. **Against what the frame expected:** the next season doesn't repeat the night. Booking next season's tables from the floor plan (aging's snap share) and the covers loses to simply reading last year's two books (N2 −5.2%). The frame said the structure should help at a longer horizon; it doesn't, because aging's share carries the same information the last two seasons already carry (F148 again) and loses it in the product.

**Scorecard:** MLflow run 07ce3197 · versions tried: R0-R3, N0-N3 and the ideas' variants (`build2/`) · **Vault:** closed.

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | ROS R1 against R0 opportunities +11.60%, copies' best −137.9%; R2 against R1 +2.17%, copies' best −169.1%. Range score (opportunities): R2 < R1 < R0 for RB, WR, TE (RB 0.883, 0.892, 0.964). Next season N1 against N0 +4.08%, copies' best −122.5%; range score 0.4813 against 0.4951 |
| Calibration and range coverage | ROS 80% ranges: R2 RB 83.6%, WR 83.0%, TE 81.8% (S9 held). Next season N1: RB 82.8%, WR 83.1%, **TE 86.2%** (N11: TE just over 85%) |
| Leakage | `build2/leakage.txt`: participation's rest forecast stamped at or after kickoff 0 of 63,775; aging's forecasts after 1 March of the target season 0 of 25,516; role rows after it 0 of 4,806; saved histories: train_end after as_of 0, as_of at or after kickoff 0 of 447,606; every ROS state from games strictly before (round 1's tested states) |
| Earlier seasons (W14) | **A flag on ROS R1, from the stand-in form only:** 2014-2015 (no participation forecast yet) R1 against R0 **−1.66% (−2.94 to −0.17)**, a reversal; R2 against R1 ties (−0.18%). 2017-2018, which the walk forecasts with participation's forecast: R1 **+12.39%** (+9.15 to +15.31), R2 **+1.55%** (+0.42 to +2.82). Next season, 2016-2018 trained from 2015: N1 +2.09% (−0.22 to +4.45) a tie, no reversal; N2 ties (−2.23%); N2b −1.95% (−3.95 to −0.06) reverses (it doesn't ship) |
| Football sanity | Pending the CEO: ROS gains are largest for backs' carries on the boards, receivers gain most from the team's volume (WR +3.45%); next season's TE gain from two seasons is the largest (+7.1% over last season's rate); rookies are not rows |
| CEO spot-check | Open (suggested below) |

## The bets (odds written before any result)

| # | Bet | Odds | Result | Against the range |
|---|---|---|---|---|
| S1 | R1 beats R0 on ROS opps, every season | 85% | **Held**: +11.60% (+9.89 to +13.36), every season +10.4 to +13.8 | Inside (+6 to +18) |
| S2 | R2 clears R1 | 50% | **Held**: +2.17% (+1.39 to +2.93); targets +3.11%, carries +2.50%; seasons +0.6 to +4.2 | Just above (−0.3 to +2) |
| S3 | R1/R2 count on `receiving_rest` beside participation | 55% | **Held**: R1 +1.14% (+0.87 to +1.41), R2 +2.16% (+1.86 to +2.49); copies' best +0.01% (2020 R1 −0.72%) | R2 above (+0.1 to +2.2) at the top |
| S4 | The same on `rushing_rest` | 65% | **Held**: R1 +3.04%, R2 +3.79% (+3.09 to +4.49); copies' best +0.01% | Inside (+0.3 to +4.5) |
| S5 | I149: reconciled beats unreconciled R2 on ROS opps | 45% | **Failed**: −2.40% (−4.14 to −0.74); targets −1.96%, carries −2.52% | Below (−0.5 to +1.5) |
| S6 | MinT beats plain proportional scaling | 35% | **Failed (a tie by construction)**: the fitted variance has b = 0, so the two are the same forecast (+0.00%) | Inside |
| S7 | I149 counts on the ROS receiving board | 35% | **Held**: R3 in place of R2 +0.28% (+0.10 to +0.45); rushing +1.38% (+0.59 to +2.13) (not bet) | Inside (−0.2 to +0.9) |
| S8 | I412: backups' share over-forecast by 1+ point after a bye | 30% | **Failed, the other way:** participation under-forecasts both backups (forecast minus realised −1.98 points, −2.50 to −1.49) and starters (−1.69, −2.49 to −0.92); no backup-only effect. The step ties (+0.09%, −0.12 to +0.30; copies' best +0.01%) | Inside |
| S9 | ROS ranges cover 75-85% per position | 55% | **Held** (RB 83.6, WR 83.0, TE 81.8) | |
| S10 | A shipped ROS rung reverses on the earlier seasons | 10% | **Happened on 2014-2015's stand-in form** (R1 −1.66%); not on 2017-2018 (+12.4%). See the flag | |
| N1 | N1 beats N0 | 80% | **Held**: +4.08% (+2.44 to +5.77), every season +2.1 to +5.8; targets +3.81%, carries +3.66% | Inside (+1 to +8) |
| N2 | N2 (composition) beats N1 | 45% | **Failed**: −5.19% (−8.55 to −1.55), 5 of 6 seasons negative; N2b (N1 + the composition) +0.39% (−1.43 to +2.39), a tie (targets +1.31%, clear; carries −0.65%) | Below (−1 to +3) |
| N3 | I203: aging's shares beside the pulled rate, beating 19 copies | 40% | **Failed**: +0.83% (−0.90 to +2.69), copies' best +0.15%; 2019-2020 −3.2% | Inside (−0.3 to +1.8) |
| N4 | I152: role drift adds beside the level | 35% | **Failed**: −0.71% (−2.37 to +0.97); the level alone vs N1 +0.41% (a tie); copies' best −0.14% | Inside |
| N5 | I152's gain is larger under 26 | 50% | **Held in direction, neither clear** (years in the league ≤ 2 as the proxy): +1.97% (−0.18 to +4.34) against −3.62% (−5.66 to −1.46) for 3+ years | |
| N6 | I250: the QB room's rotation clears aging's shipped rung on 2016-2024 | 45% | **Failed**: +0.83% (−1.06 to +2.61), copies' best +0.22%; earlier seasons +3.71% (+1.12 to +6.31, copies' best +0.17%) | Inside |
| N7 | I413 (a): the share carries through a QB change within 0.05 of r | 55% | **Held**: r 0.679 after a QB change against 0.717 with the QB staying (−0.038) | |
| N8 | I413 (b): a play-caller change drops it more than a QB change | 35% | **Held in direction, size under the bet:** r 0.661 against 0.737 (−0.077) against −0.038: 0.039 more (80% 0 to 0.12: inside) | |
| N9 | I413 (c): an owner-change shrink adds on next season's targets | 25% | **Failed**: targets +0.51% (−0.92 to +1.93), opps +0.23% (−1.66 to +2.07), copies' best +0.07% | Inside |
| N10 | I184: forecast attempts in the noise term improve the range score over last season's | 45% | **Held, small:** range score +0.39% better (no interval; backs' coverage 82.8% against 78.8%) | Short of −2% (−5 to +0.5 improved) |
| N11 | Next-season ranges cover 75-85% per position | 50% | **Failed by a hair**: TE 86.2% (RB 82.8, WR 83.1) | |
| N12 | N2 or N3 reverses on 2015-2018 | 10% | **N2b reversed** (−1.95%, −3.95 to −0.06) on 2016-2018; N1, the shipped rung, ties | |
| G1 | I340: a dispersion per usage tier brings backs' coverage to 75-85% | 60% | **Held**: carries 79.8% (from 77.5%), opps 80.4% (from 77.8%) randomized; every tier 79-81%; range score −1.84% and −1.58% | Inside (−3 to +0.5) |
| G2 | I341: the line counts beside the shipped forecast | 55% | **Held on both boards**: receiving +0.19% (+0.09 to +0.28), rushing +0.15% (+0.03 to +0.28); copies' best +0.01%; its range score gets slightly worse (−0.16%, −0.18%) | Inside (−0.1 to +0.6) |
| G3 | I341: beside opportunity-quality's `xfp_ppr` | 35% | **Held**: +0.18% (+0.08 to +0.28), +0.15% (+0.05 to +0.25) | Inside |
| G4 | I342: draft capital clears on rookies | 40% | **Held**: +1.69% of rookies' squared error (+1.11 to +2.24), every season +1.0 to +2.5; against a plain rookie shift +1.64%; the shift alone +0.04% (a tie); copies' best +0.06% | Inside (−0.3 to +2) |
| G5 | I343: qb-talent's QB part for every rostered QB passes the coverage check | 80% | **Held** (0.996 / 0.982; the saved next-game forecast: 0.991 / 0.000, flagged) | |
| G6 | I343/I246: it counts on the passing board | 55% | **Failed**: +0.49% (−0.12 to +1.05), copies' best +0.26%; seasons −1.2 to +2.9 | Inside (+0.1 to +2) |
| G7 | I258: chances with this season's role tie or beat the counts in place of them | 25% | **Failed**: opps −1.98% (−2.52 to −1.44), targets −2.49%, carries −1.28% (the exploration's last-season role: −3.7%) | |
| G8 | I258: beside the counts they add | 30% | **Held**: opps +0.30% (+0.20 to +0.41), targets +0.51%, carries +0.03% (a tie); 80% ranges for targets cover 87.0% (Poisson: 80.8%) | Inside (−0.2 to +1.0) |
| G9 | Every shipped rung beats its 19 copies and adds no noise | 90% | **Held** (R1, R2, N1 above) | |
| G10 | The point-in-time checks pass | 95% | **Held** (`leakage.txt`) | |
| M1 | I191: momentum adds to R2's ROS opps | 25% | **Failed**: +0.06% (−0.04 to +0.16), copies' best +0.00% | Inside |
| M2 | I191 counts on the rushing rest board | 40% | **Failed**: +0.00% (−0.04 to +0.04), copies' best +0.17%, "adds noise" on the range score | |
| M3 | I191 counts on the receiving rest board | 25% | **Failed**: +0.00% | |

**Went the wrong way:** S5 and N2 (I gave the structured rungs 45%: they lose, and N2 by a lot), S8 (the effect isn't in backups: participation under-forecasts everyone after a bye), N4, N6 and G6. **Went my way and above the size:** S1 (the rest-of-season snap forecast is the whole gain, as in round 1), S2 and G4.

## Hunch verdicts

None of the CEO's hunches was open for this round; round 1's stand. H145 (team first) pays again at the longer horizon: the team's volume adds +2.2% on ROS opportunities and its reconciliation adds on both rest boards.

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F480 | Rest-of-season opportunities: participation's rest-of-season snap forecast × his pulled share per snap × the team's last-8 volume beats his last-8 counts by 11.6%; the team's Saturday volume forecast adds 2.2% | `ros.txt`: R1 +11.60% (+9.89 to +13.36), targets +10.23%, carries +10.66%; R2 +2.17% (+1.39 to +2.93); every season 2019-2024; RB +12.1%/+1.8%, WR +11.1%/+3.5%, TE +8.0%/+2.0%; 2017-2018 +12.4%, +1.6% | strong | RB, WR, TE, 2017-2024, rest of the regular season |
| F481 | On the stand-in (no participation forecast), R1 loses to the counts on 2014-2015 | R1 against R0 −1.66% (−2.94 to −0.17); R2 against R1 −0.18% | strong | 2014-2015; the same finding as F343 at the longer horizon |
| F482 | On the rest boards the shipped ROS forecast adds +2.2% to receiving yards and +3.8% to rushing yards beside participation | `ros2.txt`: R2 +2.16%, +3.79%, copies' best +0.01%; R1 +1.14%, +3.04% | strong | rest-of-season yards per game, 2019-2024 |
| F483 | Making players add up to their team (I149) loses on rest-of-season opportunities but adds on the boards; MinT equals proportional here | opps −2.40% (−4.14 to −0.74); boards in place of R2 +0.28% (+0.10 to +0.45) receiving, +1.38% (+0.59 to +2.13) rushing; the variance fit gives b = 0 | suggestive | ROS, 2019-2024 |
| F484 | A bye doesn't trim the rotation: participation under-forecasts the snap share of backups and starters alike after a bye, and a post-bye step ties | forecast minus realised −1.98 points (backups), −1.69 (starters); step +0.09% (−0.12 to +0.30) | suggestive | the games after the bye (I412 killed) |
| F485 | Usage momentum (the 6-game snap-share trend) adds nothing to the rest of the season beside participation or rung 2 | ROS +0.06% (−0.04 to +0.16); boards +0.00%, +0.00% | suggestive | rest of season (I191 killed here) |
| F486 | Next season: his last two seasons' rates, linear, beat last season's rate by 4.1% | `nextseason.txt`: N1 +4.08% (+2.44 to +5.77), every season; RB +4.2%, WR +2.9%, TE +7.1%; earlier seasons 2016-2018 +2.09% (a tie) | strong | RB, WR, TE rostered the season before, 2019-2024 |
| F487 | Aging's snap share as a composition loses to the last two seasons; as inputs it ties; the role table's level and drift add nothing | N2 −5.19% (−8.55 to −1.55); N1b +0.83% (copies +0.15%); levels +0.41%; drift −0.71% | suggestive | next season, opportunities per game (I203, I152 killed) |
| F488 | The role drift's sign is nominally younger-player first, but neither group clears | years in the league ≤ 2: +1.97% (−0.18 to +4.34); 3+: −3.62% (−5.66 to −1.46) | suggestive | next season, a proxy for age |
| F489 | The QB room's rotation helps the earlier seasons and ties the test seasons | I250: 2016-2024 +0.83% (−1.06 to +2.61); 2010-2015 +3.71% (+1.12 to +6.31); copies' best +0.22%, +0.17% | suggestive | QB touch share, next season |
| F490 | A player's target share carries across a QB change almost as well as without one, and drops more when a play-caller changes | r 0.717 (QB stayed), 0.679 (QB changed); 0.737 (OC and HC stayed), 0.661 (either changed); 1,865 stayers, 2014-2024 | suggestive | players who stayed on one team with 15+ targets; the QB label is known after the season (disclosed) |
| F491 | An owner-change shrink doesn't help next season's forecast | I413 (c): targets +0.51% (−0.92 to +1.93), copies' best +0.07% | suggestive | next season |
| F492 | Backs' ranges: a dispersion per usage tier brings coverage to 80% | randomized 79.8% (carries), 80.4% (opps) from 77.5% and 77.8%; range score −1.84%, −1.58% | strong | RB, next game |
| F493 | A rookie's draft capital lifts the next-game forecast; a plain rookie shift doesn't | +1.69% (+1.11 to +2.24) on rookies' rows, every season; the shift +0.04%; copies' best +0.06% | strong | rookies, next game, 2019-2024 |
| F494 | The line adds to yards beside the shipped volume forecast and participation, also beside opportunity-quality's xfp | receiving +0.19% (+0.09 to +0.28), rushing +0.15% (+0.03 to +0.28); beside xfp +0.18%, +0.15% | suggestive | next game, known at kickoff, after the board's Saturday moment |
| F495 | qb-talent's talent, joined to every rostered QB (one game stale), doesn't count on the passing board | +0.49% (−0.12 to +1.05), copies' best +0.26% | suggestive | passing, next game; not qb-talent's full forecast |
| F496 | The chance model's summed chances add a little beside the counts with this season's role, and lose in place of them | in place: opps −1.98%; beside: opps +0.30% (+0.20 to +0.41), targets +0.51%; chance-based ranges for targets cover 87% | suggestive | next game, rows with 3+ earlier games |

**Rows I'd add to the shared tables** (the build chat logs them at merge): FINDINGS F480-F496 above (numbered clear of N5's F430-F433 and the VOE branch's; the build chat renumbers at the merge if needed); IDEAS closures: **I149** killed on ROS opportunities (graduated flagged as a board input: S7), **I152** killed, **I184** graduated small (ranges), **I191** killed, **I203** killed, **I250** killed for the test seasons (earlier-seasons help stays a note), **I258** graduated small (beside the counts), **I340** graduated, **I341** graduated small, **I342** graduated, **I343 and I246** killed in the form run (talent-only; the full forecast is a qb-talent session), **I412** killed, **I413** killed (its descriptive halves F490 stay); new ideas below; NIGHT_BATCHES row for `player-opportunity`: second round run; CONSISTENCY: ROS and next-season opportunity rates (r of next season's rate against last: not measured here).

## The ladders

| Rung | Method | Against the rung below (opportunities) | Takeaway carried |
|---|---|---|---|
| ROS R0 | last-8 counts × share of recent games played | | |
| ROS R1 | participation's rest snap share × pulled share per snap × team's last-8 volume | +11.60% (+9.89 to +13.36) | the rest forecast is most of it |
| ROS R2 | R1 with the Saturday team volume forecast | +2.17% (+1.39 to +2.93) | **ships** |
| ROS R3 | R2 reconciled to the team (MinT = proportional) | −2.40% (−4.14 to −0.74) | beside, not shipped; pays on the boards |
| ROS trees | not run (R3 didn't beat R2) | | |
| Next N0 | last season's rate | | |
| Next N1 | his last two seasons, linear | +4.08% (+2.44 to +5.77) | **ships** |
| Next N2 | aging's snap share × rate × team volume | −5.19% (−8.55 to −1.55) | stops the ladder |
| Next N2b / N3 | N1 plus the composition; plus roles' level and drift | +0.39% (tie); drift −0.71% | tie, then lose |
| Next trees | not run | | |

## The case against

- **ROS R1's gain is participation's.** As in round 1 (F342), the product's value is the rest-of-season snap forecast, not the per-snap structure; the check against "counts plus participation's forecast" wasn't repeated for the rest of the season. On the boards the composite does add beside participation (+2.2%, +3.8%), but a plain "counts + participation's rest snap share" input may match it. **That is the first thing I'd test next.**
- **The earlier-seasons flag is real in the one place it can be scored.** 2014-2015 can only test the stand-in, so the reversal says "don't ship the stand-in form", not "the shipped form reverses"; 2017-2018 are two seasons trained on one or two earlier ones. A suspicious reader should treat R1's 12% on 2017-2018 as the weaker of the two checks (thin training).
- **The next season's sample is small and noisy:** about 560 players a season, 3,457 test rows; gains of 1-4% have wide intervals (N1 +2.4 to +5.8 is the narrowest result of the part). The role table starts in 2016, so every rung trains on 2017 on (2-7 seasons) and N2's loss may be partly that thin training; N2 trained from 2015 (aging's snap share exists from 2016) was −2.2% (a tie) on 2016-2018.
- **I149's sign flips with the rows.** On every rostered row it loses (−2.4%); on the boards' rows (participation 50%+) it wins (+0.3%, +1.4%). I did not find the cause (suspects: low-usage rows where scaling adds error, κ fit on all games). Its MinT weights collapsed to proportional (b = 0), so the "two methods" are one.
- **I413 reads labels known after the season** (who started at QB, who stayed): its descriptive finding F490 isn't a forecast input, and its shrink test (c) is an upper bound that still tied.
- **I343 wasn't run as worded** (talent-only, one game stale) and **I258 scores on the exploration's rows**, not the build's frame. Neither verdict says anything about the full forms.
- **Ranges for TE next season (86.2%) are slightly wide** and backs' ROS ranges were fit but not by tier (I340 was next game only).

## Pitfalls

- **A rest-of-season outcome must be unconditional and trained on every row.** Training only on games played (round 1's walk) would make a missed game vanish from the target.
- **`score_input` frames must cover the board's training seasons** (2016 on) and pass I259's check; the reconciled frame missed 2016 at first and was refused (coverage 0.894 / 0.837).
- **The variance model can collapse** (b = 0): then MinT is proportional scaling; test it before claiming two methods.
- **A walk that scores range quantiles needs earlier seasons' forecasts too:** `range_walk` on test seasons only returned nulls for 2019.

## Not looked at

Trees at either horizon (no rung beat the one below); next season for rookies and for players who changed teams (the team volume is last season's team's); I149 at the next-season level; a plain "counts + participation's rest snap share" control for ROS; qb-talent's full next-game forecast on every rostered QB; the vault.

## Ideas not run, with reasons

I145 (the CEO's yes). Other open ideas that name this build: **I256** (waits for 2026's forecast-weather seasons: N11), **I384** (the team's pass rate after a backup start: homed in team-strength's build), **I68** (N4), **I229** (closed by N2; I250 is its follow-up, run). I246 ran as G6 (above). No other open idea fits this build's data.

## New ideas (odds written now, before any test; the build chat logs them)

| # | Idea | Odds and size |
|---|---|---|
| New 1 | **A plain control for ROS:** his last-8 counts plus participation's rest snap share as inputs, against R1 and R2 (the obvious-input check at the longer horizon) | 55% it ties R1 on ROS opps; R1's edge +0.3% (80% −0.5 to +1.2) |
| New 2 | **I149 by row type:** reconcile only the regulars (participation 50%+) and leave low-usage rows alone | 50% it loses to R2 on all rows by less than 1%; boards +0.2% (80% −0.1 to +0.6) |
| New 3 | **A second pull for next season's rates** (his last two seasons pulled toward his position's mean by the stabilized k, not a free linear fit) | 40% it ties N1; +0.5% (80% −0.5 to +1.5) |
| New 4 | **Play-caller change as a next-season input** (OC or HC changed, known by 1 March) beside N1, on targets | 30% it counts; +0.4% (80% −0.3 to +1.2) |
| New 5 | **Draft capital for next season's rookies' rows** (the first-season opportunity rate per game from pick), a new rows kind for the next-season ladder | 60% it beats the position's mean for rookies; +8% of rookies' squared error (80% +2% to +16%) |
| New 6 | **qb-talent v3: its in-season model fit for every rostered QB game** (the fair I343) | 50% it passes the coverage check and counts on the passing board; +0.5% (80% −0.2 to +1.5) |

## Interface card (added to round 1's)

| | |
|---|---|
| **Inputs** | Round 1's rows; participation's `lasso_rest` history 2de0578d; aging's `next_share` 4118d457 and roles-archetypes 696a3f0b (next season) |
| **Outputs** | `outputs/player-opportunity/ros/07ce3197…/history.parquet` (keys gsis_id, game_id): `ros_targets`, `ros_carries`, `ros_opps` (mean, q10-q90; per team game, unconditional), beside `*_rung1` and `*_reconciled` (means). `outputs/player-opportunity/next_season/07ce3197…/history.parquet` (keys gsis_id, season, with `input_season`): `next_targets`, `next_carries`, `next_opps`, beside `*_n0` |
| **Level of detail** | player-game (ROS), player-season (next season) |
| **Interval** | ROS 2018-2024 walk-forward; next season 2019-2024 (trained from 2017) |
| **Cadence** | ROS in_season; next season retrospective (1 March) |
| **Known at** | ROS participation's Saturday run; next season 1 March |
| **How to use it** | ROS: the rest-of-season volume feature for fantasy and futures (unconditional: already includes the chance he misses games); next season: the opportunity prior for dynasty and drafts. **ROS ships on the CEO's go-ahead for the W14 flag (stand-in form).** Reconciled columns are for products that need players to add up to a team |
| **Feeds** | fantasy projections, dynasty values, futures, game-simulator |

## Open questions for the CEO

1. **The earlier-seasons flag (W14) on ROS rung 1: ship, or hold?** On 2014-2015, where only the stand-in exists, R1 loses to the counts (−1.66%); on 2017-2018, where participation exists, it wins +12.4%. I think it should ship (the stand-in isn't what ships), but the rule says a reversal blocks without your go-ahead.
2. **Is "I149 as a saved reading, not the shipped forecast" right?** It loses on its own target and wins on the boards; a product that needs players to add up to the team can read it. The alternative: ship it for rows with participation 50%+ only (New 2).
3. **Next season: is plain N1 acceptable as what ships,** given that aging's share and the role table add nothing at that horizon (I203 and I152 killed)?
4. **Spot-check, suggested: the ROS reconciliation's sign flip** (−2.4% on every row, +1.4% on the rushing board): I'd walk through one team-game's rows to find where it goes wrong, since it is the round's least explained result. Alternatives: the I342 draft-capital rows, or N2's −5.2%.
5. **New ideas 1-6 above:** which do you want first? (Taste call: your instinct before my pick.)

## The control and the reconciliation spot-check (2026-12-06, after the second round)

The CEO's answer to the round's open question 1, relayed 2026-12-06: *"Yes please run the control first and then ship. Please spot check the reconciliation sign flip."* Odds C1-C4 and S11 are in `BUILD_BETS.md` (Addendum 2, committed before the control ran). Code `build2/control.py`, `build2/spotcheck_reconcile.py` (outputs `.txt` beside). Decision 0078.

### The control: how much of R1's +11.6% is the structure?

The control (C) = his last-8 counts × his share of games played, plus participation's rest snap share, plus the counts rescaled by rest share ÷ last-8 share, all in one least-squares fit (same rows, same training as R1). It has no pulled share per snap and no team volume.

| Comparison (opportunities per team game, 2019-2024, 90% interval) | Gain | Verdict |
|---|---|---|
| C over R0 (counts) | +12.37% | more than R1's +11.60% |
| R1 over C | −0.88% (−1.94 to +0.14) | tie (the control is at least as good) |
| R2 over C | +1.31% (+0.32 to +2.34) | clear; targets +2.44% clear, carries +1.34% tie; WR +2.00%, TE +2.65% clear, RB tie |
| Earlier seasons 2017-18: R1 over C / R2 over C | −0.14% tie / +1.42% (−0.28 to +3.02) tie (targets +3.18% clear) | no reversal |
| Earlier seasons 2014-15 (stand-in rest snap): C over R0 / R1 over C | −0.10% tie / −1.56% tie | **C does not reverse** |
| Boards, receiving: C / R1 / R2 beside participation | +1.13% / +1.14% / +2.16%; R2 beside participation **and C** +1.16% (+0.95 to +1.36) | R2 adds |
| Boards, rushing: C / R1 / R2 | +2.15% / +3.04% / +3.79%; R2 beside participation and C +1.83% (+1.42 to +2.25) | R2 adds |
| Copies (19 shuffles of the team-volume input) | best ≤ +0.01% | nothing from noise |

**Verdicts on the odds.** C1 (C ties R1) held. C2 (R2 still beats C) held (+1.31%, I had +2.0%). C3 (C captures ≥ 90% of R1's gain) held and then some: it captures all of it (+12.37% against +11.60%). C4 (R2 adds beside participation and C on the boards) held (receiving +1.16%, rushing +1.83%, both above my 50% middles).

**Plain reading.** Almost all of R1's +11.6% is participation's rest-of-season snap forecast; the structure (pulled share per snap × team volume) adds nothing to it on its own. What still adds is the team's Saturday volume forecast: R2 beats the control by +1.3%, about 60% of the +2.2% that R2 added over R1. A control plus the team volume (post hoc, not in the odds) is *worse* than R2 by −1.1% (R2 over it +1.13%, 90% +0.14 to +2.13): the structure matters once the team volume goes in.

**What ships.** **R2** (decision 0078). The tie rule would have shipped the simpler control over R1; but the control loses to R2 clearly, and R2 is the shipped form already. The W14 flag was on R1 (−1.66% on 2014-15's stand-in); the control does not reverse there and R2's gain over the control is a Saturday-volume gain, so the CEO's go-ahead on the reversal is used and recorded, not needed to rescue R1. The saved history (run 07ce3197) already contains R2 as `ros_*` and R1 beside.

### Spot-check: the reconciliation's sign flip

*Question (I149): reconciled, the ROS forecasts lose −2.40% on opportunities, but the same forecasts gain +0.28% (receiving) and +1.38% (rushing) on the boards. Where does the sign flip?*

**Two team-games, end to end (2023 week 5, targets per team game over the rest of the season; κ for targets 0.998).**
- *LA (Rams).* Team forecast 32.5, κ × T = 32.42. The 13 rostered players' forecasts summed 39.15 (too high by 6.7); reconciling shared the cut by variance weights (WR1 8.47 → 7.02, WR2 6.80 → 5.63, TE 5.10 → 4.23 …). Their actual rest-of-season targets summed 31.08. The cut went the right way (error on the sum 8.1 → 1.3), but it fell on the regulars in proportion to size, including WR1, who was right (8.31 actual).
- *NYJ (Jets).* Team forecast 32.8, κ × T = 32.75; forecasts summed 29.93, lifted 2.8 to 32.75 (WR1 8.08 → 8.84, a back 2.70 → 2.95). Actual sum 36.62: the lift went the right way, but the backs who actually took more (6.54 actual for one) got a fraction of it.

Both look good game by game. The sign flips in aggregate because of a bias, not a weighting accident:

**Where it flips.** Over all 2019-2024 team-games, the players' forecasts sum **2.23 targets per game below κ × T** on average, and the players' *actual* rest-of-season targets sum 2.19 below κ × T as well. The forecasts were right on average; the target κ × T was too high. κ (0.998 for targets) is the skill players' share of the team's targets *in that game*; the forecast target is the *rostered-at-this-game* players' share over the rest of the season, which is lower (about 0.94) because later signings, practice-squad call-ups and rookies, who are not rows yet, take part of the rest-of-season volume. So the reconciliation adds about 2.2 targets a game of mean bias to rows that already summed right. It shows in the means: regulars' mean forecast 5.59 → 6.01 against 5.70 actual; the rest 1.98 → 2.15 against 1.87.

**By row (R3 against R2, opportunities, 90% interval):** rest-snap forecast ≥ 0.3 (regulars) −4.28% (−7.00 to −1.84), n 18,534, 64% of R2's squared error; ≥ 0.5: −7.68% (−11.40 to −3.90); below 0.3: +0.92% (−1.02 to +2.97), a tie. By position among regulars: RB −5.39%, WR −2.50%, TE −1.44% (tie). Per season: loses most in 2020-2021 (−5.6%, −7.2% when the alternative reconciles only regulars). Carries have their own κ (0.859): carries −4.74% on regulars, +0.70% on the rest.

**Verdict on S11 (the sign flip is row weighting: loses on rest share < 0.3, wins on regulars): failed, and reversed.** The loss is on the regulars, where the weight is. I had the direction wrong; the variance weights are not the cause (a proportional version is the same, since fitted b ≈ 0).

**The alternative.** Fit κ on the rows' own rest-of-season totals over the team's forecast, earlier seasons only (0.93-0.94 targets, 0.82-0.84 carries): **reconciliation then ties R2** (−0.46%, 90% −1.74 to +0.80; per season +0.61, −2.45, −2.32, +0.87, +0.78, +0.03), and beats the original reconciliation by +1.90% (+1.13 to +2.67). So the sign flips because of the κ definition; fixed, the reconciliation is neutral on ROS opportunities.

**Why the boards disagree (the part I did not settle).** The boards score yards per game of players participation gives ≥ 50% of a snap, a different row set and unit, with the forecast beside participation's own; I did not re-score the boards with the corrected κ, so I cannot say whether their +0.28% and +1.38% are the same bias helping a different truth (their yard rates already include the missing late-joiner share the opportunities target lacks) or real. The regulars-only opportunity check above (−4.3% to −7.7%) points at the boards' gain being a property of those scores' row set and unit, not a reconciliation merit.

**What would change the answer.** (a) A corrected-κ reconciliation re-scored on the boards: if it adds there too (> +0.3%/+1.4%), I149 would graduate for the boards product only. (b) A κ per team-season from earlier games of the same season (team-specific share). Neither changes what ships: R2 is not reconciled, the reconciliation adds nothing measured on the target this model forecasts, and the boards' gain is small and unexplained.

**Rows for the shared tables (not edited here).** F497: R1's rest-of-season gain is the participation snap forecast; the control ties R1 (−0.88%), and R2 beats the control +1.31%. F498: reconciliation's sign flip is κ's definition (game share 0.998 vs rest-of-season rostered share 0.94); fixed it ties R2 (−0.46%). Idea I149 spot-checked: keep killed for ROS, reconciliation-on-the-boards (a) above is the only open thread. New idea 7: re-score the boards with the corrected κ (≈ 1 hour).

---

# The third round: the team adds up (2026-12-23)

> Written by Claude at the build's end. Numbers are from the scripts and outputs in `build3/`; the bets were written first ([BUILD_BETS3.md](BUILD_BETS3.md), commit 4ff59f3b). Technical calls: [decision 0113](../../docs/decisions/0113-team-adds-up.md).

**Brief:** [BRIEF_round3.md](BRIEF_round3.md) · **Run:** `4acff84698fc42cfa32b43f521be9534` (history v3, `rung4_pies`; merged and pinned 2026-12-24) · **Vault:** closed

## In short (round three)

Making a team's players add up to the team **ships**. On next game's targets plus carries (2019-2024, games he played) the new forecast removes **3.8% of the old one's squared error** (98% 3.1 to 4.6), every season. Almost all of it is **backs' carries** (+5.0%). PPR points from the volume get **1.1% closer**. Those seasons chose the columns, so that confirms the wiring and is **not new evidence**. The fresh evidence is 2026, weeks 1-15, read once: **+4.3%** for what ships (+4.1% for the two columns).

## The bets

| Bet | Odds | Result |
|---|---|---|
| R3-1 the rung ships | 90% | **Held** |
| R3-2 better on 2026's games | 80%, +2.2% (80% +0.3 to +4) | **Held**: +4.07%, just above the range |
| R3-3 fantasy points better (I1090) | 80%, +1% (80% 0 to +2) | **Held**: +0.78%, inside |
| R3-4 room rank adds (I1091) | 50%, +0.3% (80% -0.1 to +0.7) | **Held**: +0.38%, inside |
| R3-5 ranges meet the bands | 75% (mine, not the brief's) | **Held** |

## The tests

Share of the other side's squared error removed; 2019-2024, 34,920 player-games, given he plays; 98% intervals from resampling whole weeks.

| Test | Targets | Carries | Both (the pass rule) | Verdict |
|---|---|---|---|---|
| Two columns against shipped | +0.72% (0.44 to 1.01) | +4.74% (3.71 to 5.86) | **+3.46%** (2.80 to 4.16) | pass, no season reverses |
| Plain team pie (I1079) against shipped | +0.46% | +4.74% | +3.17% (2.57 to 3.81) | |
| Two columns against the plain pie | +0.26% (0.00 to 0.52) | 0.00% | +0.29% (0.09 to 0.48) | two columns over the plain pie |
| Room rank beside the two columns | +0.42% | +0.21% (-0.15 to 0.60) | +0.38% (0.12 to 0.64) | pass, included |
| **What ships** (two columns + room rank) against the old | +1.13% | +4.95% | **+3.82%** (3.09 to 4.60) | |

19 shuffled copies of the two columns all lose (best -0.06%).

**Gain per season** (both targets; full tables in `build3/*_seasons.csv`):

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| Two columns | +2.46 | +3.25 | +4.10 | +4.85 | +3.28 | +1.73 | +3.20 |
| Room rank beside | -0.15 | +0.59 | +0.33 | +0.01 | +0.32 | +0.39 | +0.66 |
| What ships | +2.32 | +3.82 | +4.42 | +4.86 | +3.59 | +2.12 | +3.84 |

2018 is the earlier-season check (W14; trained on 2017 alone): no reversal. Room rank ties there.

**By position** (what ships): backs +5.40% (4.26 to 6.59), receivers +0.96% (0.49 to 1.50), tight ends +1.19% (0.47 to 1.94).

**The package reproduces the pilot.** Its two columns equal the pilot's on 56,632 rows (difference 0), and the pilot's exact form gives +2.56% on 2023-2024 (98% 1.59 to 3.57, the pilot 1.58 to 3.57). The shipped rung differs on purpose: no old-forecast column, fit from 2017 (+2.49% on 2023-2024).

## Fantasy points (I1090)

PPR points from the volume, the same points a target and a carry on both sides (the position's averages from earlier seasons). Error is the root mean squared error in points a game.

| | Two columns against old (the bet) | What ships against old | Error, old → two columns |
|---|---|---|---|
| All | +0.78% (0.52 to 1.04) | +1.08% (0.80 to 1.39) | 5.706 → 5.684 |
| Backs | +1.66% (0.91 to 2.46) | +2.03% | 6.007 → 5.957 |
| Receivers | +0.34% (0.11 to 0.58) | +0.64% | 6.192 → 6.182 |
| Tight ends | +0.48% (0.00 to 1.02) | +0.63% | 4.389 → 4.378 |

## Ranges

I340's method around the new middle, rookie lift off. q10-q90 covers **78-80% overall and 77-81% by position** (randomized; bands 75-85 and 70-90). Counting both ends it reads 85-99%, as before. `build3/ranges.txt`.

## The 2026 read

Read once, after everything else was committed (commit a2ecf35d; `build3/read2026.txt`): **224 games, weeks 1-15, 4,962 player-games**. Neither the pilot nor the build had scored 2026.

| Against the old forecast | Targets | Carries | Both (98%) |
|---|---|---|---|
| **Two columns (the bet)** | +0.70% | +5.84% | **+4.07%** (2.14 to 6.39) |
| Plain team pie | +0.43% | +5.84% | +3.72% (2.02 to 5.74) |
| What ships (with room rank) | +1.17% | +5.67% | **+4.30%** (2.46 to 6.41) |

- **Every week gains** (two columns: +0.3% to +11.8%; week 1 is the largest).
- **By position** (two columns): backs +6.01% (3.04 to 9.08), receivers +1.20% (0.01 to 2.63), tight ends -0.28% (-1.14 to 0.70), a tie.
- **PPR points from the volume:** two columns +1.29% (0.78 to 1.94), backs +2.66%, receivers +0.88%, tight ends +0.11%; what ships +1.39%.
- **R3-2: held.** +4.1% against a middle of +2.2%, just above the 80% range (0.3 to 4).
- **What it isn't:** the snap forecasts and chances of being active are today's replay of each week's Saturday run, not numbers published then.

## Technical calls (veto any before the merge)

All nine are in [decision 0113](../../docs/decisions/0113-team-adds-up.md). The ones to look at: room rank ships, not just the two pies (call 2); the live run now waits for participation's chance he is active (call 6); the old forecast is kept beside the new one as `*_rung2` (call 5).

## The case against

- **The columns were picked on these seasons.** The pilot chose them on 2019-2022 and read 2023-2024 once. The build's +3.8% is that choice again, not a second test.
- **The size moves by season.** 2023 gave 2.1%, 2026 so far 4.3%; don't plan on either end.
- **2026 is one part-season,** and its tight ends don't gain.
- **It is a backs' carries fix.** Receivers and tight ends gain about 1%, and fantasy points for them under 0.7%.
- **The points test uses average points a touch**, so it says the volume got closer, not that fantasy projections will by the same amount.
- **I1079's published +1.21% (F1004) understated the plain pie**, which was fit from 2016 where its column is empty. From 2017 its carries are identical to the carry pie, and the two columns beat it by only 0.29%, all of it targets. A vetoer who wants the simpler model loses little.

## Slips and fixes

- The plain pie's first read was fit with an empty season in F1004 (above); a test now checks that no training season has an empty input.
- `ruff format` over two folders rewrote 12 unrelated files; reverted before committing.

## What wasn't run

- **Rest of season and next season** (out of scope; I149 failed there).
- **The 2025 vault** (closed).
- **The yardstick** (beside participation on receiving and rushing yards): not in the brief's tests; a fair next check.
- **The misses lenses** and **a consistency check** of the new columns: they are rearrangements of the forecast, not a new trait.
- **The pies at kickoff** (with the line): `*_kickoff` stays the old rung.
- **Backlog ideas near this data:** I256 (the tax on the passing and receiving boards) belongs to night batch N11, after 2026; I1099 (poor run defense in team carries) is homed in the loop's leftovers batch and changes the team volume under the pies, so it should run on its own; I1098 (a quarterback's lift in receivers' season projections) is a season question.

## Interface card (what changes)

| | |
|---|---|
| **Inputs** | as before, plus participation's `active` forecast in the live run |
| **Outputs** | `targets`, `carries`, `opps` and `*_if_plays` are the new rung (`rung4_pies`); `targets_rung2`, `carries_rung2`, `opps_rung2` are the old means; `*_kickoff`, `*_rung1`, team quantities unchanged |
| **Interval** | 2019-2024 walk-forward (each season fit on earlier seasons from 2017) |
| **How to use it** | as before; a team's players now add up to the team, so don't rescale them again |

## Publish steps (run 2026-12-24 by the build chat, on the CEO's approval)

1. Copy this worktree's `pcf/data/outputs/player-opportunity/4acff84698fc42cfa32b43f521be9534/` to the main checkout's `pcf/data/outputs/player-opportunity/`.
2. Pins to move: `registry.yaml` `player-opportunity.history_runs` add `3: 4acff84698fc42cfa32b43f521be9534`; `src/pcf/validation/adapters/truth.py` `PO_RUN` (line 27) to `player-opportunity/4acff84698fc42cfa32b43f521be9534/history.parquet`. `fantasy-projections` should read the same run.
3. The live change (the new rung, and waiting for `participation/active`) takes effect at the merge.
