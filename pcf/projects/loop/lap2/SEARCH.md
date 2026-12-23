# Scrimmage 2: the search log (Sonnet session, 2026-12-23)

Lines are written **before** their batch is read and scored. **Odds** = my chance the try passes the search bar
(random columns pass about 9%). **Direction** = what more of the column should mean for next game's yards, beside
our forecast. Coverage is the share of receivers' (WR) and tight ends' (TE) rows holding a real, non-zero value.

## Batch 1: the CEO's claims, as worded (lines written before the reading and the scoring)

| # | try | claim | direction | odds | WR / TE coverage |
|---|---|---|---|---|---|
| 1 | t01_h298_sacks | H298: the starter's sack rate (last 16 games), his accuracy (CPOE) beside | sacks fewer; CPOE more | 15% | 100 / 100% |
| 2 | t02_h299_open_beyond_role | H299: separation beyond depth role and team-mates (backs left at 0) | more | 14% | 75 / 54% |
| 3 | t03_h300_open_unused | H300: last season's separation beyond last season's targets per dropback on field (backs left at 0) | more | 12% | 39 / 22% |
| 4 | t04_h301_opp_cushion | H301: next opponent's usual cushion (defense's number, backs get it too) | fewer | 12% | 99 / 99% |
| 5 | t05_h302_expected_and_gap | H302: expected yards from separation, and real minus expected (backs left at 0) | expected more; gap fewer | 30% | 64 / 46% |
| 6 | t06_h303_snaps_back | H303: snaps down 15 points, efficiency or targets a snap held; injury returns out | more | 10% | 3 / 2% |

**The reader caught, batch 1 (fixed before scoring):** t06 let injury returns through (injured reserve isn't on the injury report; rest days counted as injuries the other way) and let its "last 3 games" reach into last season (22% of flagged rows); t03 added week 18 targets, wild-card weekend before 2021, to a regular-season rate; t02's description didn't match its code; t04's league baseline was all history, so league drift leaked into the column (now the last 21 weeks). Noted, not bugs: t05's "expected yards" is mostly the targets in the fit (about 21 yards per SD of targets against 7 of separation); t01 could pass on accuracy alone, so the sack column's own push is read.

### Batch 1 results (search stage)

| # | try | gain (90%) | copies beaten | push | pass |
|---|---|---|---|---|---|
| 1 | t01 H298 sacks + accuracy | -0.02% (-0.09 to +0.05) | 6/19 | sacks down -0.38 yds/SD, accuracy up +0.47: as declared | no |
| 2 | t02 H299 open beyond role | -0.01% (-0.02 to +0.00) | 8/19 | -0.01: wrong way | no |
| 3 | t03 H300 open, unused | +0.00% (-0.03 to +0.04) | 15/19 | -0.27: wrong way | no |
| 4 | t04 H301 opponent cushion | -0.02% (-0.05 to +0.01) | 3/19 | -0.04: as declared, tiny | no |
| 5 | t05 H302 expected and gap | -0.02% (-0.05 to +0.01) | 10/19 | expected +0.09, gap -0.03: tiny | no |
| 6 | t06 H303 snaps come back | -0.01% (-0.02 to -0.00) | 7/19 | -0.04: wrong way | no |

## Batch 2 (lines written before the reading and the scoring)

| # | try | claim | direction | odds | WR / TE coverage |
|---|---|---|---|---|---|
| 7 | t07_i1098_qb_lift | I1098: lift of this week's starter minus the lift of his usual QB | more | 20% | 29 / 31% |
| 8 | t08_h297_qb_coach_fit | H297: the starter's leftover under this coach, beyond QB and coach apart | more | 10% | 25 / 26% |
| 9 | t09_i1100_snaps_first | I1100: snaps up last game, targets not yet | more | 15% | 16 / 17% |
| 10 | t10_i1101_one_long_catch | I1101: recent yards mostly one long catch | fewer | 12% | 5 / 3% |
| 11 | t11_i1102_new_qb_role | I1102: new QB, snaps high for his target share | more | 10% | 21 / 22% |

## Batch 3

| # | try | claim | direction | odds | WR / TE coverage |
|---|---|---|---|---|---|
| 12 | t12_i1103_last_year_open_early | I1103: last season's separation, weeks 1-6 (backs 0) | more | 12% | 15 / 8% |
| 13 | t13_i1104_own_cushion | I1104: his own usual cushion (backs 0) | fewer | 12% | 76 / 54% |
| 14 | t14_i1105_pressure_short | I1105: expected pressure times how short his targets are | more | 8% | 68 / 68% |
| 15 | t15_i1106_lost_snaps | I1106: lost snaps, whatever he did with them | more | 15% | 21 / 21% |
| 16 | t16_i1107_zone_spot | I1107: zone yards a dropback beyond man, last season (backs 0) | more | 10% | 21 / 12% |

**The reader caught, batch 2 (fixed before scoring):** t08 did not measure fit at all: for a QB with one coach, "the pair's leftover" was his own lift times 200/(n+200) (correlation 1.000 on about half the rows). It is now a pair effect in the ridge, filled only where the QB has thrown under another coach and the coach with another QB, so Purdy and Shanahan cannot be tested. t07 counted a starter with no earlier throws as average (28% of changed rows in 2019) and was in yards a target against a target in yards; it is now 0 there and times his recent targets. t11 carried a position offset (at a QB change it partly said "is a tight end or back").

**The reader caught, batch 3 (fixed before scoring):** t14 compared backs with backs, so "backs are the quick men" was not measured; t16's zone-to-man ratio pooled WR and TE, so the column partly flagged tight ends; t15's windows reached into last season; t13's position average carried league drift. **Flagged, not fixed:** I1104 says "receptions over, yards flat". This scorer forecasts yards only, so t13 tests the narrower "a far cushion means fewer yards"; a null on it does not speak to the receptions half.

**The reader caught, untouched tables (fixed before scoring):** u04's draft number flickers in the 2016 roster, so half the young drafted men were silently 0; u09 included throwaways; u10's all-time baseline made the column partly a season label (aggressiveness fell from 19 to 15).

**The reader caught, own ideas (fixed before scoring):** v05 dropped 5 to 7% of the yards allowed and thinned early 2016; v08 stayed on every week he sat out, so it could have paid for "he sits again" (now only when he is not listed Out or Doubtful). **Left as written:** v04's flagged team-mates played only 43% of the time.

## Batch 4: one plain try for each untouched table or column group (lines written before scoring)

| # | try | claim | direction | odds |
|---|---|---|---|---|
| 17 | u01_rest_edge | schedule: more rest than the opponent | more | 8% |
| 18 | u02_div_game | schedule: division game | fewer | 8% |
| 19 | u03_age | roster: older than his position's average | fewer | 25% |
| 20 | u04_young_pedigree | roster: early-drafted 1st and 2nd year men | more | 25% |
| 21 | u05_depth_first | depth chart: higher on it | more | 20% |
| 22 | u06_total_and_spread | pregame market: team's implied points | more | 45% |
| 23 | u07_limited_practice | injuries: limited or missed practice | fewer | 40% |
| 24 | u08_qb_talent | qb_talent: better-rated starter | more | 25% |
| 25 | u09_defense_over_expected_depth | pressure: defense lets throws go deeper than expected | more | 8% |
| 26 | u10_qb_aggressive | Next Gen passing: aggressive starter | more | 7% |
| 27 | u11_yac_over_expected | Next Gen receiving: yards after catch over expected | more | 10% |
| 28 | u12_special_teams | snaps: plays special teams | fewer | 15% |

## Batch 5: my own ideas (lines written before scoring)

| # | try | claim | direction | odds |
|---|---|---|---|---|
| 29 | v01_expected_on_targets | targets were worth more yards than he got | more | 20% |
| 30 | v02_air_yards | air yards a game lately | more | 25% |
| 31 | v03_vacated_share | team-mates ruled out leave targets | more | 35% |
| 32 | v04_returning_share | a team-mate coming back | fewer | 20% |
| 33 | v05_defense_to_position | yards the defense gives his position | more | 20% |
| 34 | v06_target_rate_jump | targets a snap up in last 2 games | more | 20% |
| 35 | v07_new_team | new to the team | fewer | 12% |
| 36 | v08_first_back | expected back after missing time | fewer | 20% |

## Every scored search try

Gain is in the range score over the opponent, 2019-2022, 90% interval. Pass = gain above 0, at least 16 of 19 copies beaten, declared direction.

| # | try | claim | declared | odds | gain (90%) | copies beaten | direction held | pass |
|---|---|---|---|---|---|---|---|---|
| 1 | t01_h298_sacks | H298: the starter's sack rate (last 16 games), his accuracy (CPOE) beside | sacks fewer; CPOE more | 15% | -0.02% (-0.09 to +0.05) | 6/19 | yes | no |
| 2 | t02_h299_open_beyond_role | H299: separation beyond depth role and team-mates (backs left at 0) | more | 14% | -0.01% (-0.02 to +0.00) | 8/19 | no | no |
| 3 | t03_h300_open_unused | H300: last season's separation beyond last season's targets per dropback on field (backs left at 0) | more | 12% | +0.00% (-0.03 to +0.04) | 15/19 | no | no |
| 4 | t04_h301_opp_cushion | H301: next opponent's usual cushion (defense's number, backs get it too) | fewer | 12% | -0.02% (-0.05 to +0.01) | 3/19 | yes | no |
| 5 | t05_h302_expected_and_gap | H302: expected yards from separation, and real minus expected (backs left at 0) | expected more; gap fewer | 30% | -0.02% (-0.05 to +0.01) | 10/19 | yes | no |
| 6 | t06_h303_snaps_back | H303: snaps down 15 points, efficiency or targets a snap held; injury returns out | more | 10% | -0.01% (-0.02 to -0.00) | 7/19 | no | no |
| 7 | t07_i1098_qb_lift | I1098: lift of this week's starter minus the lift of his usual QB | more | 20% | -0.01% (-0.03 to +0.01) | 10/19 | yes | no |
| 8 | t08_h297_qb_coach_fit | H297: the starter's leftover under this coach, beyond QB and coach apart | more | 10% | -0.01% (-0.04 to +0.01) | 5/19 | yes | no |
| 9 | t09_i1100_snaps_first | I1100: snaps up last game, targets not yet | more | 15% | +0.02% (-0.01 to +0.04) | 19/19 | no | no |
| 10 | t10_i1101_one_long_catch | I1101: recent yards mostly one long catch | fewer | 12% | -0.01% (-0.05 to +0.03) | 15/19 | yes | no |
| 11 | t11_i1102_new_qb_role | I1102: new QB, snaps high for his target share | more | 10% | -0.01% (-0.04 to +0.03) | 10/19 | yes | no |
| 12 | t12_i1103_last_year_open_early | I1103: last season's separation, weeks 1-6 (backs 0) | more | 12% | -0.02% (-0.04 to -0.00) | 4/19 | no | no |
| 13 | t13_i1104_own_cushion | I1104: his own usual cushion (backs 0) | fewer | 12% | -0.02% (-0.05 to +0.02) | 6/19 | no | no |
| 14 | t14_i1105_pressure_short | I1105: expected pressure times how short his targets are | more | 8% | +0.01% (-0.02 to +0.03) | 15/19 | no | no |
| 15 | t15_i1106_lost_snaps | I1106: lost snaps, whatever he did with them | more | 15% | -0.09% (-0.15 to -0.03) | 0/19 | no | no |
| 16 | t16_i1107_zone_spot | I1107: zone yards a dropback beyond man, last season (backs 0) | more | 10% | -0.05% (-0.09 to -0.02) | 8/19 | no | no |
| 17 | u01_rest_edge | schedule: more rest than the opponent | more | 8% | +0.00% (-0.03 to +0.04) | 17/19 | no | no |
| 18 | u02_div_game | schedule: division game | fewer | 8% | -0.01% (-0.03 to +0.01) | 5/19 | yes | no |
| 19 | u03_age | roster: older than his position's average | fewer | 25% | -0.06% (-0.14 to +0.01) | 0/19 | yes | no |
| 20 | u04_young_pedigree | roster: early-drafted 1st and 2nd year men | more | 25% | +0.18% (+0.09 to +0.26) | 19/19 | yes | **PASS** |
| 21 | u05_depth_first | depth chart: higher on it | more | 20% | -0.03% (-0.06 to +0.01) | 1/19 | yes | no |
| 22 | u06_total_and_spread | pregame market: team's implied points | more | 45% | -0.05% (-0.16 to +0.06) | 0/19 | yes | no |
| 23 | u07_limited_practice | injuries: limited or missed practice | fewer | 40% | +0.01% (-0.04 to +0.07) | 18/19 | yes | **PASS** |
| 24 | u08_qb_talent | qb_talent: better-rated starter | more | 25% | +0.00% (-0.07 to +0.07) | 15/19 | yes | no |
| 25 | u09_defense_over_expected_depth | pressure: defense lets throws go deeper than expected | more | 8% | +0.01% (-0.03 to +0.05) | 17/19 | yes | **PASS** |
| 26 | u10_qb_aggressive | Next Gen passing: aggressive starter | more | 7% | +0.04% (-0.01 to +0.09) | 18/19 | no | no |
| 27 | u11_yac_over_expected | Next Gen receiving: yards after catch over expected | more | 10% | -0.02% (-0.07 to +0.02) | 7/19 | yes | no |
| 28 | u12_special_teams | snaps: plays special teams | fewer | 15% | +0.05% (+0.03 to +0.08) | 19/19 | no | no |
| 29 | v01_expected_on_targets | targets were worth more yards than he got | more | 20% | -0.02% (-0.08 to +0.05) | 6/19 | no | no |
| 30 | v02_air_yards | air yards a game lately | more | 25% | +0.01% (-0.02 to +0.06) | 18/19 | yes | **PASS** |
| 31 | v03_vacated_share | team-mates ruled out leave targets | more | 35% | -0.02% (-0.08 to +0.04) | 3/19 | yes | no |
| 32 | v04_returning_share | a team-mate coming back | fewer | 20% | -0.01% (-0.07 to +0.05) | 12/19 | yes | no |
| 33 | v05_defense_to_position | yards the defense gives his position | more | 20% | +0.04% (-0.01 to +0.09) | 19/19 | yes | **PASS** |
| 34 | v06_target_rate_jump | targets a snap up in last 2 games | more | 20% | -0.00% (-0.02 to +0.02) | 15/19 | yes | no |
| 35 | v07_new_team | new to the team | fewer | 12% | +0.01% (-0.02 to +0.04) | 15/19 | yes | no |
| 36 | v08_first_back | expected back after missing time | fewer | 20% | -0.03% (-0.06 to +0.01) | 1/19 | yes | no |

## The gate

All five search passes, run once each, at the same time. Gate = 2023-2024. Pass needs all 19 copies.

| try | search gain | gate gain (90%) | by season | by position | copies beaten | gate |
|---|---|---|---|---|---|---|
| u04_young_pedigree | +0.18% | +0.27% (+0.14 to +0.41) | 2023 +0.28%, 2024 +0.26% | WR +0.15%, TE +0.29%, RB +0.66% | 19/19 | **PASS** |
| u07_limited_practice | +0.01% | +0.04% (-0.02 to +0.11) | 2023 +0.02%, 2024 +0.07% | WR +0.11%, TE -0.17%, RB +0.10% | 19/19 | **PASS** |
| u09_defense_over_expected_depth | +0.01% | -0.00% (-0.07 to +0.07) | 2023 +0.06%, 2024 -0.07% | WR +0.02%, TE +0.04%, RB -0.12% | 6/19 | no |
| v02_air_yards | +0.01% | +0.04% (-0.02 to +0.10) | 2023 +0.03%, 2024 +0.05% | WR +0.00%, TE -0.04%, RB +0.29% | 18/19 | no |
| v05_defense_to_position | +0.04% | -0.05% (-0.14 to +0.03) | 2023 +0.00%, 2024 -0.11% | WR -0.11%, TE -0.10%, RB +0.23% | 0/19 | no |

## The line check (gate passes only)

4,051 closing receiving-yards lines, 2024 and 2025 weeks 1-13. Neither adds anything a bettor could use.

| try | log-loss gain over the running over rate (90%) | copies beaten | yards over the line per yard of shift (1 = line ignores it, 0 = line has it) | betting the lean (break-even 52.4%) |
|---|---|---|---|---|
| u04_young_pedigree | -0.007% (-0.090 to +0.073) | 14/19 | -0.08 (-0.52 to +0.39): the line has it | 49.9% |
| u07_limited_practice | -0.046% (-0.133 to +0.042) | 5/19 | +0.54 (-0.85 to +1.92): can't tell | 48.4% |

## What luck would give, and the finalists

- **Search:** about 9% of random columns pass, so about 3 lucky passes in 36 tries. We got 5.
- **Gate:** about 4% of those lucky passes would get through, so about 0.1 lucky gate passes. We got 2.
- **u04** (first and second year men by how early they were drafted) is the real one: +0.27% at the gate, both seasons,
  all 19 copies, about +1.3 yards per 1 SD. Strongest in backs (+0.66%), then tight ends; receivers' interval reaches below 0.
  Age alone (u03) gave nothing, so it is not just youth.
- **u07** (limited or missed practice) is marginal: +0.04% at the gate (-0.02 to +0.11, includes zero), all 19 copies,
  tight ends the wrong way (-0.17%). About -0.6 yards per 1 SD, as declared.
- **Against them:** both are Claude's plain ideas, not the CEO's claims; the opponent model has no column for experience,
  draft place or practice, so these fill holes in our forecast rather than find something the market lacks.
- **For the exam:** u04, and u07 only if a second finalist is wanted.

Against the card: at least one gate pass (60%) happened; best gate gain +0.27% (middle +0.12%, 80% range +0.02 to +0.4%);
none of the CEO's six passed (20% on at least one); nothing added to the line (7%).

## Does it help, and is it real?

The football checks are apart from the forecast, 2016-2022 only (`real/real_checks.py`, `real/real_results.json`).
Intervals are 90%. The planted effect is added straight to the outcome, so it shows only whether an effect that size
stands clear of the shuffled copies; it does not test the shuffle itself.

| hunch | helps the forecast? | is the football claim real? |
|---|---|---|
| H298 (Brady avoids sacks, more chances) | no (-0.02%) | **Yes.** Each point of sack rate avoided last season goes with +0.7 points of completions a dropback (+0.3 to +1.1) and +0.07 targets a drive (+0.04 to +0.10), accuracy held, 159 QB seasons. Brady was among the fewest sacked in 6 of 7 seasons (not 2017). Targets a drive rise partly by arithmetic, since sacks stall drives. |
| H299 (open without doing much: role and QB) | no (-0.01%) | **Unclear.** For 65 movers, openness is largely the man's own (+0.43, 0.27 to 0.59). The team's share is +0.29 (-0.05 to +0.58) and the test was too blunt to see 0.3. Kelce's depth-adjusted separation among TEs ran from the 14th to the 83rd percentile. |
| H300 (beats defenders, QB doesn't look) | no (+0.00%, wrong way) | **Such men exist; it did not turn into chances later.** The gap between separation and targets repeats season to season (+0.62, 0.54 to 0.70), but openness did not lead to more targets next season (+0.01, -0.06 to +0.08; a 0.15 effect would have shown). Of the five named, only Waddle ranked high on the gap (67th percentile, 2021); McLaurin, Jeudy and Smith were low. Garrett Wilson can't be measured yet. |
| H301 (short defenders, deep throws, big gains) | no (-0.02%) | **Half.** A yard closer than his usual cushion goes with +0.28 air yards of target depth (0.23 to 0.33). The 40+ yard catch is +0.4 points of chance (-0.0 to +0.9): not clear. Same-game, games with 5+ targets only. |
| H302 (yards expected from separation, and the gap) | no (-0.02%) | **The split matters.** With real yards over the last 8 games held, each expected yard adds +0.28 next game (0.16 to 0.41). The expected figure is mostly target count, so this says more about volume than separation. |
| H303 (lost snaps but kept efficiency, wins them back) | no (-0.01%, wrong way) | **No sign, and the test was weak.** Kept minus didn't, share of the lost snaps won back over 3 games: -0.01 (-0.12 to +0.11), 506 cases, injury returns left out; it could not have seen +0.10. Injury returns, apart, win back far more (37-49% against 25-27%). |
| I1107 (a soft spot against zone) | no (-0.05%) | **It repeats** (+0.42, 0.30 to 0.53, 174 pairs). For 31 movers +0.27 (-0.23 to +0.63): unclear whether it is his. Kelce: 87th to 100th percentile among TEs against both zone and man, so no zone-only soft spot. |

H297 and I1098 keep lap 1's football checks; here they were only tried against the forecast (both no).

## Looked good and died

- **v05** (yards the defense gives his position): 19/19 at the search, -0.05% and 0/19 at the gate.
- **v02** (air yards lately) and **u09** (defense allows deeper throws than expected): passed the search, not the gate.
- **u12** (special teams) and **u10** (aggressive QB) beat 18 or 19 copies in the direction opposite to the one declared.
  Both could be tried again the other way round only as new claims on new data.
- **u06** (the market's implied points) and **v03** (team-mates' vacated targets) pushed the right way by 0.5 to 1.2
  yards per 1 SD and still gave no gain over our forecast.
- **u03** (age) pushed the right way (-0.9 yards per 1 SD) with a negative gain.

## What couldn't be seen or tested

- **I1104's receptions half:** the scorer forecasts yards only.
- **Purdy under Shanahan:** fit needs the QB under a second coach and the coach with a second QB.
- **Separation on routes not thrown to** (H299, H300): Next Gen measures targeted throws only, in games with 5+ targets.
  Backs have almost none and are left at 0.
- **Who covered whom** (H301): cushion is the receiver's average for the game, not one defender on one play.
- **Small effects:** the scorer sees about 0.5 yards per 1 SD at the gate; several tries pushed less than that.
- **No separation try passed**, so the extra "has a Next Gen row" run was not needed.

## Counts

36 of 40 search tries and 5 of 5 gate tries. The last 4 search tries were not used: second forms are only for passes,
and no gate slot was left for them. No refusals, errors or look-ahead failures. Nothing from 2026. The scorer was not edited.
