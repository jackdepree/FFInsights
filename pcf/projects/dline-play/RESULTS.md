# Results: D-line play (`dline-play`)

> Written by Claude when the build finished (2026-12-01, overnight, after line-play's). Status `validating`. The CEO's answers (2026-12-01: the spot-check, the adjustment, fading priors, no vetoes) are in "The CEO's answers" below. History v2 is run `e460feda`.

**Date:** 2026-12-01 · **Brief:** [BRIEF.md](BRIEF.md) · **Decisions:** [0065](../../docs/decisions/0065-dline-play-build.md) (calls 1-54; 43-54 after the CEO's answers, 2026-12-01) · **Odds:** [build/ODDS.md](build/ODDS.md), written before any result · **MLflow experiment:** `dline-play`, run `99575a2f2c1645fcb40ce6cf345d4427` · **Code:** `pcf.experts.dline_play` (`python -m pcf.experts.dline_play.run <step>`)

## In short

**The front owns a small, real slice of the pass rush, and run defense is the front's stronger half.**
- **The pass rush.** Next game's pressure is mostly the offense's (H153). The matchup (both sides' opponent-adjusted last 8 games, pulled) beats the league's rate by +3.8% of the squared error, and the offense alone gives +2.8%. The defense's side adds +1.07% beside the offense's and beats all 19 shuffled copies.
- **Rung 4 ships.** With line-play's saved forecast in place of the offense's own effect, the matchup gains +1.73% over rung 1's columns (rungs 2 and 3 tied). The defense still adds +1.33% beside it.
- **Run defense.** The front's stuff rate is much more the defense's than the offense's:
  - the defense adds +3.9% next game, beside the offense's +0.6%;
  - +17.6% over the rest of the season;
  - +11.8% next season (2010-2024).
- **Sacks.** The front's part of a sack is small: +0.26% beside the offense's sack habit.

**What ties** (and so doesn't ship):
- last season's prior on the pass rush (it ships for runs, +0.5%);
- PFR's pressures beside sacks and hits;
- the expected front's rushers, the star out and the power mean;
- I260's adjustment against the raw window;
- the time-binned prior;
- trees (−2.25%, below);
- the front's pass rating over the rest of the season and next season, which don't beat their copies.

**Downstream:** the ratings count alone on the rushing board (+0.33%), tie beside efficiency and participation there, and don't count on the passing board.

**Against the frame** (the chess clock: the front runs the QB's clock down; pressure mostly the front's, the sack mostly the QB's; the best rushers lead):
- **Pressure is not mostly the front's.** The frame said "it's mostly the front's". The exploration had already found the offense owns 71% of pressure rate (H153). The build confirms it going forward: the offense's side alone gives +2.8%, the defense's +1.1% beside it.
  - The defense's pull is large: 585-717 dropbacks against the offense's 250. A front's pressure rate needs two to three times as many dropbacks as a line's to mean the same.
  - The clock is mostly the QB's and his line's to keep. The front's push is the smaller hand.
- **The best rushers don't lead, in season.** The frame expected the front to lean to its best rushers (p above 1). The expected front's average, the star out and the power mean all tie beside the team's own window (−0.04%, −0.05%, +0.04%), and the fitted p is 1 in three of six seasons.
  - The team's 8-game window already holds who rushed. A missing star moves the forecast by −0.26 points, a tie.
  - The links are real across seasons (the exploration's H149), but the live team rate carries them.
- **Run defense is the expert's bigger half.** The brief led with pressure.
  - The stuff rate has the largest room (the brief's 10%), and the front owns most of it: offense alone +0.6%, the defense +3.9% beside it.
  - It repeats best: 0.39 season to season, against the pass rating's 0.28.
  - It's the only rating that forecasts the rest of the season and the next season and counts downstream.
- **What matched, one line each:**
  - the sack is mostly the offense's (the front adds +0.26%);
  - the time-binned prior ties (H156);
  - the stand-in agrees with participation (r 0.73);
  - the pass and run pulls differ (I32, ratio 2.5);
  - little pays on the yardstick's next-game yards.

**Scorecard:** `build/*.txt` and MLflow run `99575a2f` · **Vault:** closed (2025 never read) · **Versions tried:** the rungs below, plus I260, I261, I303 and the readings

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | Pass rush, next game: the defense's side beside the offense's, +1.07% (+0.07 to +2.14), copies' best +0.06%, range score +0.43% better; beside rung 4's offense side, +1.33% (+0.54 to +2.17), copies' best +0.09%, range score +0.63% better. Runs, next game: +3.88% (+2.52 to +5.25), copies' best +0.14%, range score +2.08% better. Runs, rest of season: +17.6%, copies' best +0.06%. Runs, next season: +11.8% (+6.2 to +17.2), copies' best +0.42%. Sacks: +0.26% (+0.05 to +0.48), copies' best +0.04%. The front's own pass rating, next game: +1.17%, counts. Every shipped quantity counts. |
| Calibration and range coverage (80% ranges, test seasons) | matchup pressure (rung 4) 79.4%; matchup pressure (rung 1) 81.2%; sacks 80.6%; stuffs 81.3%; the front's pass 81.1% and run 81.4% next game; run rest of season 82.9%; run next season 82.6% |
| Earlier seasons (W14) | No reversal, 2008-2015. Sacks and hits: rung 1 +6.2%, the defense's side +0.99% (+0.09 to +1.96). Stuffs: rung 1 +3.8%, the defense's side +3.0% (+1.8 to +4.2). The sack's front part ties there (−0.18%, −0.51 to +0.17): reported, not blocked. |
| Leakage | All five checks pass (`build/leakage.txt`): code scan; known-at; future deletion (8 cutoffs, 180 rows, 0 moved); test labels; vault |
| Re-run (W18) | A second run of frame, pass, rung 4, runs, sacks, the earlier seasons and the next season matched every gain, interval and verdict. The next season's 19 copies' best moved (its team-season table came back in a different row order, and the seeded shuffle follows row order). Fixed with a sort, rerun twice, and now repeats. |
| Football sanity | Pending the CEO's review |
| CEO spot-check | Pending |

## Hunch verdicts

The brief's hunches (H149-H156) were closed by the CEO on 2026-11-30 ("1a"). The build adds confirmation only and proposes no change:
- **H153** (held): the offense owns most of the pressure going forward too. The offense's side gives +2.8%, the defense's +1.1% beside it. For the sack, the front's part is +0.26%.
- **H149, H150:** the rushers' average, the star out and the power mean tie in season (rung 3). The links the exploration saw across seasons don't add to the team's live window.
- **H156** (held in part): the time-binned prior ties the plain prior (−0.01%).

No new hunches.

## Terms

- **The matchup forecast:** the league's rate in the situation + the offense's effect + the defense's effect, fit walk-forward by weighted least squares. Per dropback (pressure, sacks and hits, sacks) or per designed run (stuffs).
- **The defense's effect (`d_sh`, `d_st`):** the defense's residual allowed over its previous 8 known games, less each opponent's habit before that game (I260's adjustment), pulled toward 0 by k plays.
- **A designed run:** a regular-season rush, no scramble, no kneel. **A stuff:** a designed run for no gain or a loss.
- **The front's own rate (`fpoe`, `fst`):** the matchup's pressure (or stuff) over expected, less the offense's season habit with this game left out. The front's ratings forecast it.
- **The expected front:** the previous game's regulars (40%+ of the team's most defensive snaps) on the pass front: roster DL, or depth-chart DE, DT, NT or OLB.
- **The star out:** the front's top pulled rusher, a regular in 2 or more of its last 4 games, missing from the expected front.

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F312 | The live stand-in for the front's pressure, its sacks and QB hits allowed over expected, agrees with participation's pressure at r 0.73 (0.68 to 0.77) per defense team-season, 0.52 per team-game | `build/standin.txt` | strong | defenses, 2016-2024 |
| F313 | Next game's pressure is mostly the offense's: the matchup gains +3.8% over the league's rate, the offense's side alone +2.8%, the defense's +1.07% beside it (beats 19 copies). Earlier seasons agree (+0.99%) | `build/pass.txt`, `build/earlier.txt` | strong | team-games, 2008-2024 |
| F314 | The defense's pass effect needs a pull of 585-717 dropbacks (2013-2024), against the offense's 250: a front's pressure rate is about two and a half times noisier per play than a line's | `build/run.txt` (I32 section), k from `stabilize` | strong | defenses |
| F315 | Line-play's saved forecast in place of the offense's own effect gains +1.73% (+1.18 to +2.27) on the matchup's pressure; qb-talent's talent ties beside it (+0.20%), and the defense still adds +1.33% | `build/rung4.txt`, `build/pass.txt` | strong | team-games, 2019-2024 |
| F316 | In season, the expected front's rushers (their average, the star out, a power mean) add nothing beside the team's 8-game window (−0.04%, −0.05%, +0.04%); a missing star moves the forecast −0.26 points, a tie | `build/pass.txt`, `build/misses.txt` | strong (a tie) | defenses, 2019-2024 |
| F317 | Run defense is the front's: the defense's stuff effect adds +3.88% beside the offense's (+0.63% alone), +17.6% over the rest of the season and +11.8% next season (2010-2024); last season's run rating adds +0.54% in season | `build/run.txt`, `build/next_season.txt` | strong | team-games, 2008-2024 |
| F318 | The front's part of the sack is small: +0.26% (+0.05 to +0.48) beside the offense's sack habit, 2018-2024; a tie on 2008-2015 (−0.18%) | `build/sacks.txt` | suggestive (one era) | team-games |
| F319 | The front's pass rating doesn't forecast the rest of the season (+4.7%, −0.1 to +9.2) or the next season (+3.4%, −4.0 to +10.8) clearly; it does forecast the next game's front rate (+1.17%) | `build/pass.txt`, `build/next_season.txt` | suggestive (wide intervals) | defenses |
| F320 | Opponent-adjusting the defense's window ties the raw window (pass +0.02%, runs +0.21%, both ties): with 8 games, the schedule's offenses roughly average out | `build/pass.txt`, `build/run.txt` | strong (a tie) | defenses |
| F321 | PFR's pressures, last season's pass prior (weeks 1-4 too), the time-binned prior, yards before contact allowed and trees all tie or lose beside the pass rush's rung 1 or the run rating | `build/pass.txt`, `build/run.txt`, `build/rung4.txt` | strong (ties) | 2018-2024 |
| F322 | On the yardstick, the front's ratings count alone on next game's rushing yards (+0.33%; run defense +0.27%, pass rush +0.13%) and tie beside efficiency and participation (+0.05%); on passing yards they don't count | `build/downstream.txt` | strong | the yardstick's boards, next game |
| F323 | The shipped pressure forecast over-forecasts late in the season (weeks 13+: −0.59 points, −1.13 to −0.06) as line-play's did, but a weeks-13+ term ties (I303, +0.06%) | `build/misses.txt`, `build/late_season.txt` | suggestive | 2019-2024 |

The consistency of the new measures is in [`CONSISTENCY.md`](../CONSISTENCY.md) ("Defensive front, the build").

## The ladder

Pass rush: test seasons 2018-2024 (rungs 3-5, 2019-2024). Runs: 2018-2024. Gains are shares of the rung below's weighted squared error, with 90% intervals over the defense's team-seasons. Per-season gains are in `build/gains_by_season.csv`.

| Rung | Method | Result vs the rung below | Takeaway carried forward |
|---|---|---|---|
| 0 | the league's rate in the situation (season × down × distance × shotgun) | — | |
| 1 | the matchup: the offense's and the defense's pulled, opponent-adjusted last 8 | pass +3.82% (+2.23 to +5.42); runs +4.49% (+2.98 to +6.02) | The offense carries the pass rush, the defense the runs. Adjusting ties raw (I260), so either window works. PFR ties sacks and hits (B13), so the live rating stays on sacks and hits |
| 2 | + last completed season's retrospective rating | pass +0.09%, a tie (weeks 1-4 +0.16%, a tie; time-binned −0.01%); runs +0.54% (+0.04 to +1.04), **clears** | The prior pays only for runs. The pass rush's rung 3 is tested beside rung 1 (rule k) |
| 3 | + the expected front's rushers' average and the star out (power mean variant) | −0.04%, a tie (star out −0.05%, power mean +0.04%) | The team's window already holds who rushed. No player columns in the pass rush |
| 4 | line-play's `pressure_next_game` (and qb-talent's talent) in place of the offense's own effect | +1.73% (+1.18 to +2.27), **clears**; ships as [line-play's forecast, the defense's effect] | qb-talent's talent ties beside line-play (+0.20%), and the offense's own effect ties beside both (+0.08%). The defense still adds +1.33% |
| 5 | trees (histogram gradient boosting) on rung 4's columns | −2.25% (−3.06 to −1.39), **below** | The ladder stops at rung 4 |

## Where it misses

The shipped pressure forecast (rung 4), 2019-2024, actual minus forecast in points of pressure rate (miss-lenses D1 for the weeks; the star and the leaky line are this build's own).

| Lens | Group | Rows | Average miss | 90% interval | Idea |
|---|---|---|---|---|---|
| weeks | 1-4 | 764 | +0.55 | −0.07 to +1.15 | |
| weeks | 5-12 | 1,380 | −0.08 | −0.52 to +0.40 | |
| weeks | 13+ | 1,054 | −0.59 | −1.13 to −0.06 | I303 (killed: the term ties) |
| star | the front's star missing | 510 | −0.26 | −0.91 to +0.44 | (I261 killed) |
| star | the star in the front, or none | 2,688 | −0.06 | −0.43 to +0.32 | |
| line | a leaky line (line-play's top fifth) | 639 | +0.15 | −0.57 to +0.82 | |
| line | the other lines | 2,559 | −0.15 | −0.54 to +0.24 | |

The pattern across weeks repeats line-play's: pressure is under-forecast early and over-forecast late. A late-season term doesn't fix it (I303), and line-play's week-of-season term didn't either (I302). The season's pressure level drifts within the year more than a fixed week effect can follow.

## The case against

- **The pass rush's own slice is thin.**
  - +1.07% beside the offense, with a low end of +0.07%.
  - It's uneven across seasons: 2023 and 2024 carry the most (+2.0%, +2.6%), and 2022 is −0.7% (`build/gains_by_season.csv`).
  - The earlier seasons agree (+0.99%), which is the main reason to trust it, but a smaller pull or a different window could move it to a tie.
- **Rung 4 depends on line-play's history,** which isn't merged yet. If line-play's pressure forecast changes at its spot-check or merge, rung 4's numbers move with it. The rung 1 forecast (`matchup_pressure_next_game_own`) ships beside it for that reason.
- **The run rating's big gains are over the league average,** not beside a strong offense side. The offense's own stuff effect is weak (+0.6%), so any team rate of stuffs would look good. The copies (+0.06% to +0.42%) say it's real, but its size against a better baseline (last season's team stuff rate alone) is smaller: rung 2 adds only +0.54%.
- **The front's own targets take the offense's season habit out with this game left out.** That is a retrospective adjustment of the target, not of an input. If the habit is badly estimated for a team with few games, the target is noisy. It would make the pass rating's rest-of-season test (B14) harder, not leak.
- **Downstream,** nothing counts beside efficiency and participation. The ratings may be telling the boards what they already know.

## Pitfalls

- **The defense's own sacks pull to near nothing.** Their first-season k was about 122,500 plays, so the sack effect is almost all the offense's. Read beside the offense's, it gives a range-score oddity: the range score got 103% worse and the 80% range covered 100%, because the range fit's per-play variance collapsed. It's a reading, not shipped. Use sacks-and-hits for the defense's side.
- **`group_by`'s row order varies between runs.** A seeded shuffle on its output isn't repeatable. Sort first (the re-run found it in the next-season copies).
- **The first season of a pull borrows its own k,** and the defense's 2007 pass k (417) differs from its later 585-717, so the early seasons' pull is lighter. The earlier-seasons check runs on 2008-2015, after it.
- **The star needs a definition with a history.** Taking the top rate among last game's regulars made the star "out" in 25% of games. Requiring 2 of the last 4 games brought it to 16%.

## Not looked at

- **The downstream check beside line-play's ratings** (the brief: "and beside line-play's ratings if they exist"). The boards' efficiency and participation columns already hold most of it, and the ratings tie there. Left for a composite that reads both experts' histories.
- **The sack as pressure × the QB's conversion** (the brief's sacks paragraph). The build reads the sack's front part additively, beside the offense's sack habit, and finds it small. The product belongs to qb-talent's conversion and a composite that reads both.
- **The blitz,** schemes-v2's (closed in the exploration).
- **A full alternating additive fit** (call 10): the one-step adjustment ties raw, so a full fit is unlikely to move much.

## Could be improved

1. **Move the shared walk, gain, shuffle, range and window into a shared module** (rule j, call 39). Two experts now import them from `pcf.experts.line_play`.
2. **The within-season drift of pressure** (weeks 1-4 under, 13+ over, in both builds): a pooled league level updated through the season, not a week term.
3. **Run defense's player side:** free data's player run measures were too weak to see links (exploration). If FTN's charting adds run fits, rung 3 for runs could be tried.

## Don't redo

- The expected front's rushers, the star out and the power mean as in-season inputs beside the team's window (tie, F316).
- Opponent-adjusting an 8-game window (ties raw, F320).
- PFR's weekly pressures beside sacks and hits (both builds).
- The time-binned prior (H156; the exploration and this build).
- A week-of-season term (I302, I303).
- Trees on the matchup's columns (−2.25%).

## The backlog (W17)

| Idea | Odds | Result | Status |
|---|---|---|---|
| I260 the offense-adjusted defense effect | 65%, +0.4% | +0.02% pass, +0.21% runs: ties | **killed** (the adjusted window ships, as the brief's design; open question 2) |
| I261 the star out | 30%, +0.1% | −0.05% (−0.15 to +0.04), a tie | killed |
| I32 (in part) the pass and run pulls | 60% (B18) | ratio 2.48 per play: pass defense needs more pull | held in part; I32 stays in N5 for team-efficiency |
| I303 a late-season term (born from the misses) | 25%, +0.1% | +0.06% (−0.11 to +0.23), 2008-2015 −0.04%: ties | killed |
| I81 | — | Not run: rung 3's star out touches it and ties; its own design is N8's | stays in N8 |

**Fitting ideas not run:**
- **I262** (blitz pressure follows the coordinator) and **I251** (a scheme follows a coach and a season) need the coach table: night batch N7, Coaches and calls.
- **I227** (the opponent in receivers' and backs' next-game forecasts) is a player-board test: night batch N5, which builds the defenses' allowed rates. This build's `d_st` is one input it can read.

## Claude's bets, scored

Held: B1, B3, B7, B8, B10 (alone), B11 (no reversal, as bet), B12, B16, B17, B18, B19, B22, B23. Failed: B2 (I260), B4, B5, B6, B9, B13, B14, B15, B20, B21, I261, I303.

**Against my lean** (held under 50%, or failed over 50%):
- **B7** (40%): rung 4 cleared, +1.73%. Line-play's starter's part of the pressure (its I300) carries the offense better than its raw effect.
- **B10** (35%): the ratings count alone on the rushing board (+0.33%). They tie beside efficiency and participation.
- **B16** (30%): the front's part of the sack counts, +0.26%, on 2018-2024 only.
- **B22** (25%): trees were run (rung 4 cleared), and lost.
- **B2 / I260** (65%): the adjustment ties raw.
- **B4** (55%): the prior ties in weeks 1-4 too.
- **B14** (65%): the pass rating's rest of season is +4.7% but its interval touches zero.
- **B15** (55%): next season ties (+3.4%, −4.0 to +10.8).

The pass side's season-level bets failed where the run side's held. The pass rating's season repeat (0.28) is too low for 7 seasons of test to settle it.

**Sizes outside the 80% range:**
- B7: +1.73% against −0.3% to +1.0%, above;
- B23: +17.6% against +1.5% to +14%, above.

## The CEO's answers (2026-12-01)

The CEO's words, quoted in full in [decision 0065](../../docs/decisions/0065-dline-play-build.md) ("The CEO's answers", calls 43-51):
- **The spot-check:** "Yes, the spot checks should be those suggested for. I think those 4 are good." That is F317 here.
- **Priors:** "ratings should be used as like priors. They should fade in to the first couple of weeks of the next [season]".
- **The adjustment:** "I think it should definitely be adjusted ... because an offensive line and defensive line, their performance is so intertwined, because they're going head-to-head, exactly head-to-head, on every single play."
- **Vetoes:** "I do not have any vetoes".

The odds (D1-D10, S3-S5) were written before these tests (`build/ODDS.md`).

**The spot-check of F317 (run defense is the front's): it holds** (`build/spotcheck_f317.txt`, call 43).
- **The finding:** the defense's stuff effect adds +3.88% (+2.52 to +5.25) beside the offense's, every test season but 2023 (−0.0%) positive (+1.8% to +6.7%).
- **Not the pull:** k from 0 to 1,000 runs gives +3.85% to +3.90%.
- **Not the game's script:** with the stuff rate expected by score band and quarter too, +3.92%.
- **Not the definition:** a stuff at 1 yard or less, target and windows rebuilt, +3.49%.
- **By team:** 2024's second half, rating against actual, r 0.81 over 32 fronts (BUF, CLE, DEN top; CAR, DAL, NO, SEA bottom; TEN the miss).
- Nothing in it changes what ships.

**Rung 4 on line-play's history v2:** the same, to the digit (+1.33% for the defense beside the offense), since line-play's `pressure_next_game` didn't change (call 44).

**The adjustment: the CEO's form against the build's** (`build/adjustment.txt`, calls 45-47).
- **Same idea, different details.** Both take a front's results and subtract what its opponents usually allow. The CEO's form takes the opponents' last 8 games against anyone else, raw, and adds the front's effect to the next opponent's usual rate at weight 1. The build's takes each opponent's last 16 games before that meeting (which can include an earlier game against this same front), shrinks it toward average, and lets the walk weigh the two sides.
- **Fitted, the CEO's form ties the build's:** pressure −0.19% (−0.63 to +0.24), stuffs +0.25% (−0.19 to +0.68, slightly ahead).
- **At weight 1, it loses badly:** −4.3% on sacks and hits, −13.2% on stuffs, against the league average. Eight games of raw rates are mostly noise at full weight. The walk's weights act as the shrinking.
- **Why adjusting ties:** over 8 games a front's opponents mostly average out. The schedule's spread is under half the spread of the fronts themselves (0.012 against 0.028 a dropback), and the adjusted and raw windows correlate at 0.97.
- **Where it helps more:** in the most lopsided third of schedules (+0.09% pressure, +0.41% stuffs, against −0.02% and +0.11% elsewhere, all ties), and for stuffs in weeks 5-8 (+0.85%, the one split that clears). Least in weeks 1-4 (pressure −0.36%, a tie), when the window still holds last season's games.
- **What ships:** the build's adjusted window for both fronts, the CEO's call over rule k.

**Fading priors** (`build/fading_prior.txt`, calls 48-49).
- **Pass: they ship.** Last season's pass rating fading in ties both no prior and the constant prior, on the matchup (rung 4: −0.23%) and on the front's own rating (−0.12%). It ships on `matchup_pressure_next_game` and `front_pass_next_game` under the CEO's rule. It adds nothing measurable. The half-life picked is 1 game since 2021.
- **Runs: last season's rating stays at full weight.** Fading loses to the constant prior (matchup −0.15%, the front's own −0.14%), and the longest half-life is picked every season, as in line-play. `front_run_next_game` now carries last season's run rating at full weight (it ties no prior, +0.44%).

**What ships now (v2, run `e460feda`):**
- `matchup_pressure_next_game` and `front_pass_next_game`: with last season's pass rating fading in;
- `front_run_next_game`: with last season's run rating at full weight (a fade was tried after the merge and dropped);
- the rest unchanged.

Coverage of the 80% ranges on 2018-2024: matchup pressure 79.7%, matchup stuffs 81.3%, the front's pass next game 81.3%, its run next game 81.3%, rest of season 82.9%, next season 82.6%.

**Bets:**
- **Held:** D1 (90%, the same gain; its size was written from a misremembered v1 number, +1.73%, so it missed its range), D3 (85%), D6 (70%), D7 (65%), D9 (65%; both splits tie), S3 (85%), S4 (85%), S5 (70%).
- **Failed:** D2 (20%), D4 (30%), D5 (75%: the run fade lost), D8 (35%: the sum at weight 1 lost, as I leaned), D10 (45%).

**Open questions for the CEO, from the answers:**
1. *(Not answered after the merge: the build's form stays.)* **Switch to your form of the adjustment?** It ties the build's (fitted), reads more plainly, and leaves out rematches with the same front. Switching changes the columns, so it needs its own leakage pass and history. My lean is to keep the build's form and save yours as a reading. Either is adjusted, as you asked.
2. *(Answered after the merge: full weight, after a trial of fading; see below.)* **Last season's run rating stays at full weight all season** in both builds (fading it loses). Is that the prior you meant, or should runs fade anyway?

## The CEO's answers (2026-12-01, after the merge)

- **The run prior: fading was tried at the CEO's ask, then dropped.** The CEO first said "I think we can far away the run prior" (read as "fade away"). The front's own run rating (`front_run_next_game`) faded last season's rating, its half-life capped at 4 games (decision 0065, call 52). It cost:
  - **next game:** −0.46% (−0.78 to −0.14) against the full-weight prior, a tie with no prior (−0.01%);
  - **rest of season:** −1.85% (reported only: that quantity ships without a prior);
  - **next season:** nothing.
- **Then the CEO chose full weight:** "Okay, so based on what you just said, I think we should definitely, let's keep the prior full season, full weight. We don't need to fade it away." `front_run_next_game` is back at full weight (call 54), and history v2 (run `e460feda`) is pinned again. The trial's v3 (run `5cd497c7`) is kept in MLflow, unpinned. `matchup_stuff_next_game` never changed.
- **Your form of the adjustment:** not answered, so the build's form stays.

**Bets (R4, R5):** R4 (70%, the fade loses next game) held, inside my range. R5 (75%, it loses over the rest of the season) held, larger than my range.

## Open questions for the CEO (the build's, answered 2026-12-01)

1. **Rung 4 reads line-play's history, so the merge order matters.**
   - Why: dline-play's best pressure forecast stands on line-play's `pressure_next_game` (run 957d3152). If line-play's spot-check changes it, rung 4's numbers move.
   - Options:
     - (a) merge line-play first, then dline-play, re-running rung 4 if line-play's history changed (recommended, cheap);
     - (b) ship only the rung 1 forecast for now (simpler, −1.7%).
2. *(Answered 2026-12-01: adjusted, the CEO's call over rule k; see above.)* **I260 ties: keep the adjusted window, or go raw?**
   - Why: rule k gives a tie to the simpler side, and the raw window is simpler. The brief agreed the adjusted one ("opponent-adjusted by construction"), and its ratings are what downstream experts read as "the front's own".
   - Options:
     - (a) keep the adjusted window (the brief; the cost is one extra join);
     - (b) go raw (rule k; the ratings then carry the schedule).
   - My lean is (a), since the ratings' meaning is the point, but it's your call under rule k.
3. **Ship the front's pass rating between seasons with no next-season forecast?**
   - Why: `front_pass_season` is a description (last season's rating, the prior), but it doesn't forecast next season (B15 ties).
   - Options:
     - (a) ship it as the season's description and the in-season prior;
     - (b) drop it.
4. **The within-season drift seen in both builds.** Pressure is under-forecast early and over-forecast late. A week term doesn't fix it (I302, I303). Is this worth a night batch on a league level updated through the season, or a closed path?
5. *(Answered: F317, done above.)* **Spot-check:** suggested is F317 (run defense as the front's stronger half), the build's biggest departure from the frame. The alternative is F315 (rung 4 reading line-play).

## Interface card

| | |
|---|---|
| **Inputs** | `play.pbp` (live), `player_game` roster, depth chart, snaps, PFR (live, with their lags), `team_game` schedule; `play.participation` and time to throw (retrospective, last season only); line-play `in_season` history (v2, run bfc3af4e), qb-talent `talent` v2 (read, not shipped) |
| **Outputs** | `outputs/dline-play/in_season/<run>/history.parquet` (keys `game_id`, `team` = the offense, `defteam`): `matchup_pressure_next_game` (rung 4, v2: with last season's pass rating fading in), `matchup_pressure_next_game_own` (rung 1), `matchup_sack_next_game` (per dropback, over expected), `matchup_stuff_next_game` (per designed run, over expected), `front_pass_next_game`, `front_run_next_game`, `front_run_rest_of_season`; columns `d_sh`, `d_st`, `o_sh`, `o_st`, `ravg`, `star_out`. `outputs/dline-play/between_seasons/<run>/history.parquet` (keys `defteam`, `season`): `front_pass_season`, `front_run_season`, `front_run_next_season`. Mean, q10, q50, q90. |
| **Level of detail** | team-game, read from the defense's side (in season); defense team-season (between seasons) |
| **Interval** | weekly, every game, 2010-2024 in the history; between seasons, once |
| **Cadence** | in_season (live) and retrospective (between seasons; feeds the in-season rating only as last season's prior) |
| **Known at** | in season: the kickoff (play-by-play a few hours after each game, snap counts a day after, PFR about 8 days after); between seasons: 1 March after the season |
| **How to use** | The matchup's pressure and stuffs for game-level pressure and run expectations. `front_run_*` for backs' and team rushing over the rest of the season and next season. The defense's pass effect as a small column beside the offense's: most of a game's pressure is the offense's. Don't read the front's pass rating as a season forecast. |
| **Feeds** | line-play (in place of its defense stand-in), qb-talent (the front he faces), context's pressure expectation, team-efficiency, Elo, game script, the market's sack props, the rushing board and skill-over-expected's backs |

## At the merge (2026-12-01)

Merged into main with line-play on the CEO's approval (2026-12-01: "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me."). The spot-check (F317) held and changed nothing beyond the CEO's asks. Status done; the vault stays closed.
