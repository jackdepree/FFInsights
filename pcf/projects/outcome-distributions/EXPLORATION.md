# Exploration: outcome distributions (`outcome-distributions`)

**Date:** 2026-12-21 · Kickoff: [`KICKOFF.md`](KICKOFF.md) · Scripts: [`explore/`](explore/) · 2022-2024, half-PPR, fantasy-projections' yardstick rows unless said · 2025 vault closed

The **range score** is the average miss of the floor (q10), middle (q50) and ceiling (q90), in fantasy points; lower is better, and "+1%" means 1% lower. Intervals are 90% and resample weeks. A **copy** is the same test with its new input shuffled; there are 19. **Coverage** is how often the 80% range caught the result (the accepted band is 75-85%).

## Summary

- **Better ranges exist.** Letting the floor and ceiling move smoothly with the projection, instead of one width per position and volume group, improves our range score by 1.7% (1.52 to 1.86), in every season. **All of it is below the top 30 at each position.** For the top 30 it is a tie or slightly worse.
- **Main test 1 (beat ECR): ranges don't help.** The new ranges improve ECR's forecast as much as ours (1.9%). Our blend's lead over ECR is 0.53% with them and was 0.51% without.
- **Main test 2 (lineups): not shown, and the test can't see much.** Lineups picked with teammates tied cleared the stand-in bar 8.6% *less* often than with independent draws (-22.9% to +5.7%). A large planted effect wasn't found either, so this is not a clean "no".
- **Tying a QB to his receivers is real** (+0.74% on their summed points, 19 of 19 copies). Without it, their combined ranges are too narrow (73% coverage against 80%).
- **Roles, matchups, game script and combinations don't move a player's range.** H277, H279, H281, H282 and H283 came in tied.
- **H280 is true inside the game** (a dominant first-half defense: +2.3 carries for the lead back over the game), mostly by way of the lead. It doesn't forecast.
- **Go**, narrowly scoped: smooth ranges for lower-volume players, ranges that know the chance he doesn't play, and QB-receiver ties.

## The noise ceiling

| What was measured | Result |
|---|---|
| Hindsight best width per player-season | removes 3.96% of the range score, against 3.42% with players shuffled (largest 3.55%): about **0.55 points** are the player's own |
| Hindsight floor and ceiling apart | 7.20% against 6.41% (largest 6.70%): about **0.79 points** |
| The same, chosen on half his games and scored on the other half | -3.3% to -4.6% (worse than leaving it alone) |
| Calibration room (hindsight width by position, tier and season) | 0.47% |
| Fit noise (past weeks resampled, 8 seeds) | 0.10% of the score |
| Split-half repeat of a player's miss size | QB .28, WR .29, RB .26, TE .02 |
| Tying players, correlations taken in hindsight | QB + receivers +0.74% (0.30 to 1.15); other teammate sums +0.01%; opponents -0.08% |

A player's own width is small and hard to know ahead of time. The pair ceiling equals what I1014 achieved, so there is nothing left to win on those sums.

**Step 1 gate passed:** R1 1.2437 (coverage 82.4%), ECR bar 1.2417 (80.3%), blend 1.2353 (80.6%; reported 1.2354). The bars were also rebuilt from raw data and matched.

## Results

"2022-23" is the choosing seasons. Gains are against the plain twin or current ranges named in each row.

| Id | Claim | Expected (Claude) | Found (90%) | Copies beaten | Coverage | 2022 / 2023 / 2024 | Outcome |
|---|---|---|---|---|---|---|---|
| H277 | Roles help floors and ceilings | +0.1% | -0.04% (-0.14 to +0.07); boom chance +0.03%, dud 0.00% | 13/19 | 81.4% | -0.11 / +0.14 / -0.15 | failed |
| H278 | Some teammates move opposite ways | corr -0.20 | RB1/RB2 volume -0.15 with team totals held, every season 2016-24; pays +0.01% (-0.02 to +0.04) | 15/19 (pays) | 80.5% | | real, doesn't pay |
| H279 | Receivers hedged by script | +0.05% | hedge doesn't repeat (r -0.005); width -0.01% (-0.04 to +0.02) | 3/19 | 81.9% | +0.05 / -0.01 / -0.07 | real for the average receiver only |
| H280 | Dominant defense, more carries | +2.0 carries | +2.3 over the game (1.9 to 2.6); +0.9 after halftime (0.6 to 1.1) | 19/19 (after halftime) | | second half positive in all 9 seasons | held |
| H281 | Role matchups change spread | 0.0% | six pairings -0.02% (-0.05 to 0.00) | 3/19 | 81.5% | -0.02 / -0.04 / -0.01 | failed |
| H282 | Offense combinations | +0.1% | three combinations -0.01% (-0.03 to +0.02); small tree +0.03% | 15/19; 19/19 | 81.7% | -0.02 / -0.01 / +0.01 | failed |
| H283 | Cleaned history narrows ranges | +0.05% rushing | rushing -0.04% (-0.08 to 0.00); widths unchanged | 0/19 | 81.9% | tie each season | failed |
| I1014 | QB and receivers tied | +2.0% | **+0.74% (0.35 to 1.10)** | 19/19 | 79.9% (independent 73.4%) | 0.44 / 1.08 / 0.68 | graduated |
| I1015 | Opponents tied | +0.3% | -0.12% (-0.31 to +0.07) | 0/19 | 82.4% | | killed |
| I1016 | Blend of role scenarios | +1.0% on doubt rows | players who played +0.06% (-0.80 to +0.96); all listed +12.6% (10.5 to 14.7) | 19/19 | 80.9%; **85.8% (above band)** | all listed 10.2 / 11.0 / 16.5 | killed as written; see I1029 |
| I1017 | Touchdown share shapes the range | +0.4% | all +0.06% (-0.02 to +0.15); **QB +0.48% (0.01 to 0.92)** | 19/19 | 80.9% (QB) | QB -0.17 / 1.17 / 0.41 | graduated, QB only, small |
| I1018 | Smooth far tail | +0.4% of tail score | +0.13% (0.05 to 0.21) | not run | 95.2% below q95 | 0.18 / 0.05 / 0.16 | graduated, small |
| I1019 | Simulated stat lines | -0.2% points | same middle -0.50% (-0.77 to -0.24) | not run | 68% | -0.75 / -0.49 / -0.23 | killed |
| I1020 | Spread moves the shape | +0.15% | -0.01% (-0.03 to +0.01) | 8/19 | 81.8% | | killed |
| I1021 | Script sensitivity, any receiver | 0.0% | WR+TE +0.05% (-0.00 to +0.10) | 19/19 | 82.0% | 0.05 / 0.06 / 0.03 | killed (tie) |
| I1022 | Defense strength lifts carries | +0.1% | -0.02% (-0.07 to +0.03) | 3/19 | 82.7% | -0.09 / 0.03 / 0.01 | killed |
| I1023 | Defense role mix on width | 0.0% | -0.02% (-0.08 to +0.04) | 13/19 | 81.7% | -0.05 / 0.10 / -0.11 | killed |
| I1024 | Teammate roles on width | +0.1% | +0.09% (-0.02 to +0.19) | 19/19 | 81.9% | 0.05 / 0.15 / 0.07 | killed (tie) |
| I1027 | Backs hedged too | 0.0% | -0.01% (-0.08 to +0.05) | 7/19 | 82.2% | 0.05 / -0.04 / -0.05 | killed |
| I1028 | Smooth ranges beat steps | +0.3% | **+1.68% (1.52 to 1.86)** | none to shuffle | 81.9% (82.4%) | 1.72 / 1.63 / 1.70 | graduated |

**Planted effects** were found for H277 (width), H278, H279, H280, H281, H282, H283, I1014, I1016, I1020, I1021, I1022, I1023, I1024 and I1027. Two needed fixing first: H283's first plant was mis-scaled, and the boom/dud plant at +8 points of chance was too weak to see (+25 was found). **No planted check** for I1019, I1025 or I1028; I1018 was checked on made-up data with a known tail instead.

### H279 in detail

Measured with team play that the receiver's own targets don't feed, both halves of the CEO's picture show up for the average receiver: per standard deviation of better team play, points per target rise (+0.07 sd) and targets fall (-0.05 sd). Against the final margin both are larger (+0.20 and -0.08), but that includes his own work. Backs show the same. **No particular player keeps it:** a player's hedge size in one half of his games says nothing about the other half.

### H280 in detail

Top fifth of first-half defense, given the spread and the offense's own first half. With the halftime margin added, the part that doesn't run through the lead is shown second.

| | Total effect | Beyond the lead |
|---|---|---|
| Lead back, second-half carries | +0.88 (0.61 to 1.14) | +0.04 (-0.31 to +0.39) |
| Lead back, carries in the game | +2.27 (1.90 to 2.64) | +0.82 (0.34 to 1.31) |
| Lead back, fantasy points | +0.39 (-0.09 to +0.91) | -0.37 (-0.98 to +0.24) |
| Final margin | +10.4 (9.8 to 11.0) | +0.55 (-0.17 to +1.28) |

More carries, not clearly more points. The "game" rows include the first half, where the defense and the carries happen together.

A side result (W32): each standard deviation of a defense's opponent-adjusted EPA *allowed* (higher is worse) went with +0.56 points of margin beyond expected (0.02 to 1.01) in 2022-24. It is small, uneven by season and against the leak direction; no use is claimed.

## Main test 1: do better ranges help beat ECR? (I1025)

Pieces passed to it: the smooth ranges (I1028) and the touchdown share (I1017). Primary version: each forecast gets ranges fit on its own past misses.

| Forecast | Old ranges | New ranges | Gain (90%) | q10 / q50 / q90 | 2024 alone |
|---|---|---|---|---|---|
| R1 (no ECR) | 1.2437 (82.4%) | 1.2276 (80.8%) | +1.29% (0.94 to 1.62) | +6.2 / +0.0 / +0.6% | +2.08% |
| Blend (with ECR) | 1.2353 (80.6%) | 1.2115 (80.6%) | +1.93% (1.59 to 2.24) | +8.1 / +0.4 / +1.0% | +2.62% |
| ECR bar | 1.2417 (80.3%) | 1.2179 (80.5%) | +1.92% (1.55 to 2.26) | +7.9 / +0.7 / +0.4% | +2.38% |

| Against the ECR bar, both with new ranges | All | 2022 / 2023 / 2024 | q10 / q50 / q90 |
|---|---|---|---|
| R1 | **-0.79%** (-1.33 to -0.31) | -0.49 / -1.64 / -0.21 | -0.5 / -1.3 / -0.2% |
| Blend | **+0.53%** (0.33 to 0.74) | +0.51 / +0.22 / +0.89 | +0.4 / +0.4 / +0.8% |

- **R1** falls further behind (it was -0.16%, a tie): the bar gains more from the new ranges than R1 does.
- **The blend** still beats the bar, by the same amount as before. By the letter of I1025 ("either track gains with the interval clear against the bar with the same ranges") that is a yes. By its purpose it is a no: the ranges added nothing to the lead.
- **Secondary version** (R1's new-minus-old ranges added to each forecast): R1 beats the bar by 1.85%, but only because this damages the bar (coverage falls to 76%, its own score -0.27%). Not used.
- **By volume tier** (rank within position and week), new ranges against old:

| | top 12 | 13-30 | 31-60 | below 60 |
|---|---|---|---|---|
| R1 | -0.59% | -0.15% | +1.29% | +4.28% |
| Blend | -1.21% | +0.13% | +1.84% | +6.32% |
| ECR bar | -1.33% | -0.12% | +1.08% | +7.25% |

The top-12 loss is clear for the blend and the bar. A build should use the new ranges only below the top 30, and confirm that split on seasons it wasn't seen on (I1031).

## Main test 2: do tied draws build better lineups? (I1026)

**Stand-ins: prices come from ECR rank, the bar from random valid lineups, the player pool from those who played. No salaries, contests or opponents. It says nothing about profit.** 46 weeks, 20 picked lineups a week.

| | Tied | Independent | Difference (90%) |
|---|---|---|---|
| Picked lineups clearing the top-1% bar, 2022-24 | 3.48% | 3.80% | -8.6% relative (-22.9 to +5.7); 1/19 copies |
| 2022 / 2023 / 2024 | 4.69 / 3.12 / 2.50% | 5.63 / 2.50 / 3.21% | -17% / +25% / -22% |
| Mean points of picked lineups | 99.47 | 100.09 | -0.63 (-1.30 to +0.06) |

| Range score of lineup totals, tied against independent | 2022-24 | 2024 |
|---|---|---|
| Random lineups | 0.00% | 0.00% |
| Picked lineups | +1.35% (-0.73 to +3.46) | +3.05% (0.06 to 6.16) |
| Best-ball rosters | 0.00% | +0.01% |

- Tying picks 1.01 teammate pairs per lineup against 0.85: it changes little.
- **Power:** with a shared passing shock of 6 points planted in the real scores, tying gained +22% (-22% to +70%). The test could not call even that.
- Best ball doesn't change because a random roster rarely holds a tied pair.

## What went against what we expected

- **One river's range did move.** Not from a new input (those came in tied, as expected) but from the shape of the rule (I1028), and from knowing the chance of not playing (I1016).
- **Rivers rising together gave less than expected:** +0.74% against +2%, and it did not turn into better lineups.
- H280 and the small or tied single-player hunches matched.

## The case against

- **The headline gain sits where it matters least.** Players below the top 30 are bench and deep-league players. For starters the new ranges are no better.
- **Part of I1028 is just coarse groups.** Finer rank steps (blocks of 8) get 0.66% of the 1.68%; the lines add 1.03% over those.
- **Many looks.** About 30 tests were run. The narrow "clear" results (I1017 for QBs, I1018, the 2024 lineup totals) could be chance. I1017's QB gain is carried by 2023.
- **Choosing and scoring overlap.** Pieces were chosen on 2022-23 and most numbers include those seasons. 2024 alone agrees for main test 1. 2022-24 has also been scored many times by fantasy-projections.
- **The coverage band is wide.** 75-85% lets through ranges that are a little off; I1014's case rests partly on coverage moving from 73% to 80%.
- **I1016's large number is mostly knowing who won't play,** which the yardstick never scores and a Sunday-morning inactive list gives away. It also over-covers.
- **Lineups:** the stand-in bar, prices and pool could each change the result, and the test is underpowered.

## Checked because it looked surprising

- **I1028's size:** split by tier (above); against finer steps; overwriting all 2024 results left week 1 of 2024's ranges unchanged, so no later result leaks in; the line solver matches an exact solver.
- **I1016's size:** split into players who played and all listed, and into questionable, just back and teammate-ahead.
- **I1019:** simulated ranges forced to the past-misses middle cover only 68%. With their own middle: points -0.19% (tie), rushing yards +1.90% but coverage 86%, so it doesn't count.
- **H280's margin side result:** against the closing spread as well (+0.55), one row per team-game; no leak found.
- **Step 6 columns** were all zeros on the first run (a division by zero blanked the averages). Fixed, with a check that inputs are finite and vary.

## Technical calls (the CEO can veto any)

1. Smooth ranges: per position, lines for the miss on tier, projection/10 and its square root, fit on earlier weeks (quantile regression).
2. Ties: a Gaussian copula on past misses by role pair, pulled toward zero as if by 100 unrelated pairs; single-player ranges unchanged.
3. Roles for ties are depth order (QB1, RB1, ...) by expected volume among players who played. Hunch roles are last season's labels.
4. The touchdown-share column went in for all positions in main test 1, though only QB passed alone (it moves R1 from +1.20% to +1.29%).
5. Main test 1's primary version is own-mean ranges; fixed before scoring.
6. Lineups: QB, 2 RB, 3 WR, TE, FLEX, no defense; cap 47,000 (minimum 42,000); prices from rank; 20,000 random lineups for the bar; 4,000 draws; 20 picks sharing at most 6 players.

## Not run, and why

- **Earlier seasons (2020-21) check** of the smooth ranges: left for the build.
- **The smooth tail inside the lineup test:** main test 2 compares tied against independent with the same single-player ranges.
- **A salary or contest-based lineup score:** no free data.
- **Upper-tail-only opponent ties** (I1015 lifted q90 by 1.3% and hurt q10): thought of after the result; I1032.
- **Per-stat ranges for props:** only I1019 looked at stats.

## Candidate findings (not yet in `FINDINGS.md`)

1. Range width follows the projection smoothly; position-and-tier steps are too coarse for players below the top 30.
2. A QB and his WR1 boom and bust together (normal-score correlation +.32; WR2 +.30, TE1 +.21; opposing QBs +.13).
3. Two backs on a team split the carries (-.15 with team totals held); their points barely move against each other.
4. A dominant defense adds carries mostly through the lead, without clearly adding points.
5. Receivers' efficiency rises and targets fall in good team games on average; no player owns the trait.
6. Role labels, defensive role mixes and offense combinations don't move a player's range beyond projection and volume.
7. Ranges built from simulated stat lines are too narrow around the usual middle.

## Open questions for the CEO

1. The new ranges help bench and deep players and not starters. Is that worth shipping for you (waivers, best ball late rounds), or do only starters matter?
2. Would you collect DFS salaries and contest scores each week from now on, by hand or from a free page? Without them the lineup test stays a stand-in.
3. In your H279 picture, which receivers did you have in mind? It is true on average; a named type (slot, deep, a QB's favorite) would be a sharper test than each player's own history.
4. When you set a lineup, do you look at a player's floor and ceiling, or at who pairs with whom? That decides which of the two builds comes first.

## Go or no-go

**Go.** There is signal: I1028 and I1014 are clear. Proposed v1: smooth ranges below the top 30 (I1031), ranges that include the chance of not playing, calibrated (I1029), QB-receiver ties (I1014), and a lineup score with enough power to see them (I1030). It should not be sold as a way to beat ECR.

---

## Named before running (step 6, written 2026-12-21 before any step 6 test)

Roles are last completed season's labels from `roles-archetypes`. A defense's mix of roles is the share of its defensive snaps, over its previous four games, played by each labelled role. Everything is known before kickoff.

**H281: six pairings** (a player's role × the opposing defense's share of a role), on q10 and q90 only, against the two pieces added without pairing, with opponents shuffled within the week:

1. deep threat × pass rushers
2. deep threat × base defensive backs
3. slot receiver × slot defenders
4. passing-down back × box linebackers
5. early-down back × run defenders
6. inline tight end × box linebackers

The six are tested together as one block; single pairings are printed and counted as six looks.

**H282: three combinations**, on q10 and q90, against the same pieces added without combining, with the teammate piece shuffled:

1. receivers: the QB's past air yards per attempt × the receiver's past average depth of target
2. backs: the back's share of work that is targets × the QB's past scrambles per dropback
3. receivers: the player's projected targets × whether another receiver on his team is projected for 6 or more

Plus one open search: a small quantile tree (depth 3 or less) on the same teammate pieces, refit each season on earlier ones.

## Fixed before the main tests (step 8, written 2026-12-21 before any step 8 score)

**Which pieces go in.** A single-player piece is used only if, on 2022-2023, its 90% interval is above zero and it beats all 19 copies (I1028 has no shuffled copies: its interval alone). A tie between players is used only if it passed the same way in step 3.

**Main test 1 (I1025).** Three bases: R1, the I992 blend and the ECR bar. Primary: each base gets the new quantile lines on its **own** middle, fit on its own earlier misses (where fewer than 200 earlier rows of a position exist, the base keeps its old range; the bar and the blend only have forecasts from 2022). Secondary: the same change in q10, q50 and q90 that R1 gets, added to each base. Reported: each base before and after, and each of our two tracks against the bar **with the same new ranges**; q10, q50 and q90 apart; coverage; 2024 alone and 2022-2024.

**Main test 2 (I1026).** All of these are stand-ins; no salaries or contests are held.
- **Weeks and players:** every week of 2022-2024 in the yardstick rows. Pool: the week's top 20 QB, 40 RB, 50 WR and 20 TE by ECR position rank among players who played (a DFS user knows the inactives).
- **Lineup:** QB, 2 RB, 3 WR, TE, 1 FLEX (RB, WR or TE). No defense.
- **Price stand-in:** floor + (top − floor) × exp(−(rank − 1) / k) by ECR position rank. QB 8000/5000, k 10; RB 9000/4000, k 12; WR 9000/3500, k 18; TE 7000/3000, k 8 (top/floor). Cap 47,000; a valid lineup also spends at least 42,000.
- **Candidates:** 20,000 random valid lineups a week, the same for both methods. The **bar** is the score the top 1% of them actually reached.
- **Picking:** 4,000 joint draws of every pool player, single-player ranges unchanged; teammates tied by role-pair correlations from earlier weeks, or independent; opponents always independent. The target score is the 99th percentile of the independent draws over all candidates (known before kickoff). Each method picks 20 lineups by its chance of reaching the target, no two sharing more than 6 players.
- **Scored:** the share of picked lineups that clear the actual bar (tied against independent), their mean actual score, and the range score of lineup totals (all candidates, and the picked ones). Intervals resample weeks.
- **Best ball, secondary:** 300 random rosters a week (2 QB, 4 RB, 5 WR, 2 TE from the same pool), scored by their best lineup; range score of the weekly total, tied against independent.

---

## Round two: the DFS stacking test

### Rules (written 2026-12-22 and committed before any round-two score was read)

2022-2024, walk-forward, no new data. **Receiver** means a wide receiver or tight end, pooled everywhere; nothing is split by which (I1056 is held).

**Common to every step**
- **Player pool, prices, valid lineup:** as round one (top 20 QB, 40 RB, 50 WR, 20 TE by ECR position rank among those who played; price from that rank; QB, 2 RB, 3 WR, TE, FLEX; cap 47,000, minimum 42,000). Projection: R1.
- **Field:** 20,000 random valid lineups a week, separate from every lineup tested. **Top 1%** = the 99th percentile of the field's actual totals; **top 5%** and **middle** = the 95th and 50th.
- **Relative effect:** (rate with the stack - rate without) / rate without, over the weeks' means. Intervals are 90% and resample weeks.
- **A null world:** each player's miss (actual - projection) is swapped with another player's of the same week, position and volume tier. Every tie between players is gone; each week keeps its scores.
- **A planted world:** a null world plus a shock shared by each team's QB and receivers in the real scores, normal with a stated sd in points.

**Matched swap (step 1, I1055; the main test)**
- 10,000 lineups a week holding a QB and exactly one of his receivers, the pair drawn evenly from all pairs; no one else from that game.
- The receiver is swapped for one of the same position from a game not already in the lineup, within $500 of his price and 1.0 point of his projection, keeping the lineup valid. The up to 3 nearest (price gap/$500 + projection gap) are used and averaged. A lineup with no match is dropped; the share is reported.
- **Balance:** price and projection gaps are reported. The match is bad if the 90% interval for the difference in mean actual points excludes zero.
- **Power, read first:** 200 worlds at each shock of 0, 2, 4, 6 and 8 points. Power is the share of worlds whose interval is above zero; the true effect of a shock is the mean across its worlds. The smallest visible effect is the true effect with 80% power. **If that is above +15% on the top 1%, the main target becomes the top 5%**, decided and committed before the real result is read.
- **Pass:** on the main target, interval above zero, real effect above all 19 null worlds (seeds 1-19), and mean points level. Beating the middle lineup is reported second.

**Step 3 (I1057 and two receivers), only if power is shown.** Same pool, field, matching and power check: (a) a QB and two of his receivers, both swapped (matches from two different games); (b) I1057: a QB, his receiver and an opposing receiver, the opposing one swapped. Each must pass as step 1 does.

**Step 4: does our model pick better lineups (I1030, I1026)?**
- Picking pool: 20,000 valid lineups a week, a quarter each of no stack (no teammate of the QB), QB + 1 receiver, QB + 2, and QB + 1 + an opposing receiver.
- **Tied** and **independent** draws (round one's, 4,000; teammates tied, opponents not) rank the pool by the chance of beating the 99th percentile (95th if the main target changed) of the field under independent draws. **Plain rule:** only lineups holding a QB and his highest-projected receiver, ranked by total projection. Each takes 150 picks, no two sharing more than 6 players.
- Scored against the field: the mean percentile of the picks, and their top-1% and top-5% rates.
- **Planted check:** 3 null worlds and 3 planted worlds at 6 points, with the ties refitted in each world. If tied against independent is not found in the planted worlds, the result is called unreadable.
- **Pass:** tied beats the plain rule on mean percentile with the interval above zero, and beats independent. **A tie goes to the plain rule.** I1026 (tied picks reach the top more often than independent ones) and I1030 (tied ahead on percentile) are answered apart.

**Step 5: best ball, small.** Rosters of 2 QB, 4 RB, 5 WR, 2 TE, 10,000 a week, holding a QB and exactly one of his receivers, with the step 1 swap (no price rules on a roster beyond the match); score = the roster's best weekly lineup; field = 20,000 random rosters; same targets.

**Go or no-go for a lineup tool in v1:** go only if step 4 passes, or if step 1 passes (then the tool is the plain stacking rule, not tied draws).

### Power, read and committed before any real result (2026-12-22)

| Test | Smallest effect seen in 80%+ of worlds, top 1% | Nothing planted |
|---|---|---|
| QB + 1 receiver (I1055) | about +9% (shock 3 pts: +10.8%, 92%; shock 2: +5.3%, 48%) | interval above zero in 6% of worlds |
| QB + 2 receivers | about +25% (shock 2: +17%, 58%; shock 4: +59%, 100%) | 8% (mean +3.1%: a slight lean, so the 19 null worlds matter) |
| Stack + opposing receiver (I1057) | about +15% (shock 2: +8.9%, 57%; shock 4: +33%, 100%) | 6% |
| Best ball | about +7% (shock 4: +6.0%, 77%; shock 6: +12%, 99%) | 10% |

- **The main target stays the top 1%** (I1055 sees under +15% there).
- **Beating the middle lineup is nearly blind:** even an 8-point shock moves it only +0.3%.
- **One change to the rules, forced by the power run:** a shock shared within a team can't tie a stack to the *other* team's receiver, so it planted nothing for I1057. I1057's worlds now use a shock shared by both teams of a game.

### H285's rules (written 2026-12-22 and committed before any tight end or WR1 score was read)

The hold on I1056 was lifted after the pooled results above were read. The CEO's confidence (30%) and Claude's odds are in `HUNCHES.md`.

- **Who:** a team's **TE1** and **WR1** are its highest-projected tight end and wide receiver in the pool. Both arms use the same team-games: the QB's team has both in the pool.
- **The two swaps:** step 1's matched swap with the receiver fixed at TE1, and again fixed at WR1; 10,000 lineups a week each, QBs drawn evenly.
- **The comparison:** the tight end's relative effect minus WR1's (in points of relative effect), target top 1%; top 5% and middle beside it. Intervals resample weeks, both arms together.
- **Pass (the hunch row's):** held if the middle of the difference is zero or better and its interval isn't entirely below zero.
- **Power:** null worlds, then a shock shared by the QB and WR1 only, with a separate shock of the same size on TE1 so the added spread is equal (and the mirror image with TE1 tied). 200 worlds at 0, 2, 4, 6, 8 points. The smallest visible difference is the true one whose interval excludes zero in 80% of worlds. **If that is over 15 points and the rule above isn't met, the proposal is "unclear", not "failed".**
- **Reason (a), touchdown share:** 6 × (receiving + rushing touchdowns) over all points, summed across TE1 games and across WR1 games. Holds if TE1's share minus WR1's is above zero with the interval clear.
- **Reason (b), the QB:** his points minus projection in four kinds of team-game: only TE1 caught a touchdown, only WR1 did, both, neither. Holds if "only TE1" minus "only WR1" is above zero with the interval clear. Shown again with 4 points removed for each touchdown pass to that receiver. Null: 19 shuffles of which QB game goes with which receivers, within season. Planted: +3 points on the QB in "only TE1" games must be found.

### Step 4's planted check and H285's power, committed before their real scores (2026-12-22)

**Step 4 (3 null worlds, 3 with a 6-point shock).**

| Tied minus independent | Null worlds | Planted worlds |
|---|---|---|
| Picks that are QB + 2 receivers | about 27% both ways | **81% tied, 27% independent** |
| Top-1% rate (points of %) | -0.03 to +0.07 | +0.36 to +0.72, clear of zero in 1 of 3 |
| Average percentile | -0.01 to +0.07 | **-2.5 to -0.5**, clearly below zero in 2 of 3 |

- Tied drawing does find a planted tie (its picks change completely), but the gain shows only weakly in the top-1% rate with this many picks.
- **Average percentile is the wrong score for it:** when teammates really move together, chasing the top 1% costs average finish. The pass rule asks for a percentile gain, so it can't be met by a tool that works. The rule stays as written; read step 4 as unable to pass, and the top-1% rate as weak evidence either way.

**H285 (tight end against WR1).** 671 of 920 QB-weeks have both. The smallest difference seen in 80% of worlds is about **30 points of relative effect** either way, and a null world's interval is ±15. Over the 15 set in the rules, so a miss is **"unclear"**, not "failed".

### Results (2026-12-22)

**Short answer: stacking pays for reaching top scores; tied draws don't beat a plain rule. Go for a lineup tool in v1 that uses the plain stacking rule, not tied draws.** 2022-2024, 46 weeks; the 2025 vault stayed closed. All relative effects are against the matched swap, with 90% intervals.

**The matched swaps.** Price, projection and actual mean points came out level (mean points differ by 0.12 at most in every test, no interval excluding zero). 66-81% of lineups found a match.

| Test (top-1% rate) | Stack vs swap | Relative | 2022 | 2023 | 2024 | Null worlds beaten |
|---|---|---|---|---|---|---|
| **QB + 1 receiver (main, I1055)** | 1.34% vs 0.94% | **+43% (+34 to +52)** | +54% | +41% | +34% | 19/19 |
| QB + 2 receivers | 1.82% vs 1.02% | +78% (+54 to +103) | +118% | +63% | +48% | 19/19 |
| Stack + opposing receiver (I1057) | 1.44% vs 1.26% | +15% (+6 to +24) | +21% | **+1%** | +25% | 19/19 |
| Best ball, QB + 1 on the roster | 1.08% vs 0.91% | +19% (+14 to +24) | +26% | +19% | +11% | 19/19 |

- **Top 5%:** +18%, +32%, +8%, +9% in the same order, all clear of zero.
- **Beating the middle lineup:** nothing for one receiver (-0.2%, -0.8 to +0.3) or the opposing receiver; **two receivers lose a little** (-1.8%, -3.1 to -0.5). This target had almost no power.
- Against raw pairs, the size makes sense: a QB and his receiver are both in their top tenth 3.3% of the time against 1.1% if unrelated.

**Step 4, the lineup picker (150 picks a week from a pool holding every stack shape).**

| | Average percentile | Top-1% rate | Top-5% rate |
|---|---|---|---|
| Tied draws | 61.5 | 3.48% | 12.4% |
| Independent draws | 62.3 | 3.39% | 12.6% |
| Plain rule | 60.8 | 3.58% | 12.3% |

- Tied against independent: percentile -0.80 (-1.25 to -0.33), top 1% +0.09 (-0.16 to +0.32). By season, top 1% is -0.17, -0.04, +0.52.
- Tied against the plain rule: percentile +0.72 (-0.21 to +1.64), top 1% -0.10 (-0.64 to +0.42). **A tie, so the plain rule wins.**
- Tied picks moved toward two-receiver stacks (42% against 26%), far less than in the planted worlds (81%).
- **The percentile pass rule was wrong** (my rule): under a planted tie, the working method lowers average percentile. The top-1% rate was the right score and was weak with these picks, so "tied draws don't help" is not proved; they are not shown to help.

**H285: tight end stacks against WR1 stacks (the CEO's hunch). Proposed: held.**

| Top-1% rate | Stack vs own swap | Relative | Extra rate |
|---|---|---|---|
| QB + TE1 | 1.29% vs 0.92% | +41% (+27 to +54) | +0.37 |
| QB + WR1 | 1.37% vs 1.08% | +27% (+14 to +40) | +0.29 |

- **TE1 minus WR1: +14 points of relative effect (-6 to +34).** At least level, which is the pass rule. Top 5%: +5 (-4 to +14). Middle: +0.6 (-1.7 to +2.9).
- By season, top 1%: +16, -2, +30. Not shown to be *better*: the test only sees differences of about 30.
- **Reason (a), touchdowns are a bigger share of a tight end's points: no.** TE1 22.1%, WR1 22.3% (difference -0.2, -2.4 to +1.9). A TE1 scores fewer points (8.4 against 12.2) and fewer touchdowns (0.31 against 0.45) in the same proportion.
- **Reason (b), the QB does better when the tight end scores: no.** QB points above projection:

| Who caught a touchdown | Games | With all his points | Without those touchdown passes |
|---|---|---|---|
| Only TE1 | 118 | +4.4 | -0.3 |
| Only WR1 | 189 | +5.3 | +0.4 |
| Both | 55 | +9.4 | +0.5 |
| Neither | 305 | +0.5 | +0.5 |

  Only TE1 minus only WR1: -0.8 (-2.0 to +0.3); the test could see about 1.7 points. Without the touchdown passes themselves, the QB scores no better in any kind of game.

**The case against.**
- **Prices are a stand-in** (from ECR rank). Real salaries could price a QB's receivers differently and shrink or grow every edge.
- **The field is random lineups.** Real contest fields stack heavily, so the top-1% edge in a real contest is likely much smaller, and nothing here says anything about money: no payouts, no ownership.
- **The base rates are small.** +43% is 0.4 points of percentage.
- **Stacking falls season by season** (+54%, +41%, +34%; best ball +26%, +19%, +11%). Three seasons can't say whether that's a trend.
- **I1057 rests on two seasons;** 2023 shows nothing.
- **H285's pass rule is easy:** "at least level" passes with a comparison this noisy unless the tight end is far worse. The two reasons behind it both failed, and round one's miss correlations pointed the other way (QB with TE1 +.21, WR1 +.32).
- The pooled "receiver" includes every WR and TE in the pool, not only starters.

**Go or no-go for a lineup tool in v1: go, as the plain stacking rule** (stack the QB with his best receiver, then pick by projection; offer a second receiver for top-heavy contests). Step 4 didn't pass, step 1 did, which is the rule written beforehand. No tied draws in v1.

**Not done:** tied draws in best-ball picking (only the swap), and no contest payouts. No new measure for `CONSISTENCY.md`, no new idea (I1058 is free).

### The strategy chat's review of round two (2026-12-22, after the results)

The rules were committed before the scores, the swaps are level, and the nulls find nothing. The proposed verdicts stand. Two additions (`explore/12_plain_rule.py`, after the fact, so it informs the brief and settles nothing):

1. **Step 4 never compared the plain rule with not stacking.** Two equal pools, 150 best-projected picks each: stacked picks reach the top 1% 2.87% of the time, unstacked 2.80% (+0.07 points, -0.55 to +0.71). That's a tie, on a noisy comparison (its null worlds run from -0.49 to +0.78). The sharper version, the matched swap on the lineups the rule picks, does show the edge: **3.61% against 2.76%, +30% (+7 to +55)**, though only 43% of picks found a match, 2023 and 2024 aren't clear alone, and null worlds lean +5%. So the go stands on the swaps. Expect less than the +43% seen on random lineups, and don't claim yet that the tool beats a plain projection list.
2. **"Both of the CEO's reasons failed" was too strong.** The share-of-points test was our reading. As worded, a touchdown is worth more to a tight end against his own average (71% of it, against 49% for a WR1), and the QB does do better when his tight end scores (+4.4 against +0.5). What failed is that either one favors the tight end over WR1.
