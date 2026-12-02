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
