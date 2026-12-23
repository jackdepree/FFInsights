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
| 6 | t06_h303_snaps_back | H303: snaps down 15 points, efficiency or targets a snap held; injury returns out | more | 10% | 6 / 5% |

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
| 7 | t07_i1098_qb_lift | I1098: lift of this week's starter minus the lift of his usual QB | more | 20% | 38 / 39% |
| 8 | t08_h297_qb_coach_fit | H297: the starter's leftover under this coach, beyond QB and coach apart | more | 10% | 57 / 55% |
| 9 | t09_i1100_snaps_first | I1100: snaps up last game, targets not yet | more | 15% | 16 / 17% |
| 10 | t10_i1101_one_long_catch | I1101: recent yards mostly one long catch | fewer | 12% | 5 / 3% |
| 11 | t11_i1102_new_qb_role | I1102: new QB, snaps high for his target share | more | 10% | 21 / 22% |

## Batch 3

| # | try | claim | direction | odds | WR / TE coverage |
|---|---|---|---|---|---|
| 12 | t12_i1103_last_year_open_early | I1103: last season's separation, weeks 1-6 (backs 0) | more | 12% | 15 / 8% |
| 13 | t13_i1104_own_cushion | I1104: his own usual cushion (backs 0) | fewer | 12% | 76 / 54% |
| 14 | t14_i1105_pressure_short | I1105: expected pressure times how short his targets are | more | 8% | 68 / 68% |
| 15 | t15_i1106_lost_snaps | I1106: lost snaps, whatever he did with them | more | 15% | 39 / 40% |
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
