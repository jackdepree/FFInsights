# Close calls: the final list (written 2026-12-29, before any 2025 week was read)

[`RULES.md`](RULES.md) fixed the candidates. Here each row gets its number, design, the direction that
counts as keeping its lean, and a topic (the count resamples topics). A row is dropped only because it
doesn't lean held or can't be measured on 2025 Weeks 1-16. A third group is not a RULES.md drop: **not
measured here**, because the number needs a model build for 2025 that doesn't exist (saved histories end
in 2024, or another project's own one-time 2025 test would be spent). The count is reported over what was
measured, and the unmeasured rows are named beside it.

## Hunches tested one by one (and counted)

| Id | Number on 2025 Weeks 1-16 | Keeps its lean if | Design | Topic |
|---|---|---|---|---|
| H407 | first-read share of throws with the backup in, minus situation-expected | above 0 (the first result: first reads up 2.3 points) | `voe/pass_share/explore/h407.py` | absences |
| H336 | play action, screens and two more shares summed, lineman out | above 0 | `retro/batches/n30_h336.py` | absences |
| H357 | runs' share to the gap of a strong inside tackle, on minus off | below 0 | `player-or-team/h357_h358.py` | defense |
| H335 | injury risk per SD of slump | above 0 | `retro/batches/n30_h335.py` | injury |
| H299 | team share of a mover's openness | above 0 | `loop/lap2/recheck` | movers |
| H416 | second-half first downs a dropback per SD of first-half run game, team part | above 0 | `natural-experiments/chains/team_runs` | run-pass |
| H202 | margin beyond the spread per SD of the VOE value of players out | above 0 | `market/explore/first_look.py` | market |
| H306 | slender receivers' targets per passing snap against man | below 0 | `loop/lap3` | coverage |
| H309 | share of a passer's uncatchable rate that moves with him | above 0 | `loop/lap3` | movers |

**Can't be measured:** H321 (who calls the plays in 2025 isn't in the data: the staff table ends in 2024).

## Hunches in the count only

| Id | Number on 2025 Weeks 1-16 | Keeps its lean if | Design | Topic |
|---|---|---|---|---|
| H215 | jump in rookie snap share at the round 1/2 line (2025 class) | above 0 (a jump) | `draft-slot` exploration | draft |
| H112 | side's EPA per play change, brought a top player in minus left the spot empty (2024 to 2025) | above 0 | `vacated-opportunity/explore/h110_h112_intake.py` | rosters |
| H161 | second-half minus first-half EPA margin, correlation 2024 to 2025, same head coach | above 0 | `game-replay` exploration | coaches |
| H165 | score-state call tilt, correlation 2024 to 2025, same head coach | above 0 | `retro` N7b | coaches |
| H155 | season-to-season pressure-rate correlation, fast pressures removed minus kept | above 0 | `dline-play/explore` | defense |
| H296 | who takes over from a quiet top receiver follows the QB (r) | above 0 | `loop/lap1` | receivers |
| H184 | time to throw after a roughing call against before, less the same split in other games | below 0 | `referee-crews` exploration | officials |
| H382 | men in the box with last season's top deep receivers on the field, against an ordinary one sitting | below 0 | `war/causal/neighbors` | scheme |

**Drops.** H369: doesn't lean held (the claim puts coverage gravity first; the result put moving the chains
first). H246: not measured here (needs a 2025 WAR fit). H264: the staff table ends in 2024. H275: needs the
frozen fantasy build (both already in RULES.md).

## Ideas measured

| Id | Number | Keeps its lean if | Topic |
|---|---|---|---|
| I1077 | coaches' split-half r of the opening two drives' edge | above 0 | coaches |
| I1127 | 4th-quarter pressure per 10 more offense plays | above 0 | pass-rush |
| I432 | margin error with the EPA reading less without (2025 games, settings frozen on 2010-15) | error falls | team |
| I441 | log loss/error with the front's success to date added | error falls | defense |
| I30 | 2nd-half dropback EPA per +10 first-half snaps faced, matchup held | above 0 | fatigue |
| I1242 | QB's EPA with runs against without, forecasting 2025 | error falls | quarterbacks |
| I1247 | back's yards a carry change per extra designed QB run (2024 to 2025) | above 0 | run |
| I942 | EPA a dropback per absent starting defensive back | above 0 | absences |
| I87 | closing total miss in games 1-4 after an in-season QB change (points minus total) | below 0 | market |
| I681 | wins beyond the spread's chance per point of moneyline gap | above 0 | market |
| I686 | weeks 1-4 margin beyond the spread per SD of efficiency beyond record | above 0 | market |
| I193 | lead backs who moved and lead again: new split on old split | above 0 | rosters |
| I1720 | big-run part of the run game on second-half first downs | above 0 | run-pass |
| I1522 | next-season error for pass rushers with hurries counted, position held | error falls | pass-rush |
| I604 | margin against Elo per SD of depth, starter out | above 0 | absences |
| I745 | next season's EPA a snap per SD of this season's pass surprise | above 0 | coaches |
| I260 | next game's pressure error, adjusted front rating against raw last 8 | error falls | defense |

## Ideas dropped: don't lean held

| Id | First result |
|---|---|
| I1230 | +0.05, the wrong way |
| I1236 | +0.04, the wrong way |
| I419 | -0.13, the wrong way |
| I5 | the rookie miss after week 8 (+0.151) is no bigger than before it (+0.159): no in-season improvement |
| I200 | recalibration is clearly worse on snap share, a tie on touches |
| I433 | none of three interactions clear; line pass and line run lean negative |
| I163 | the claim (nests below 1 for WR and TE together) failed outright for TE and RB |
| I343 | its own design (a Saturday forecast for every rostered QB) never ran, so it has no result of its own (RULES.md: not counted) |

## Ideas that can't be measured on Weeks 1-16

| Id | Why |
|---|---|
| I1216 | a claim about hundreds of stat pairs, not one season's number |
| I581 | coordinator changes for 2025 aren't in the data (the staff table ends in 2024) |
| I905 | which coaches get fired after 2025 isn't known in Weeks 1-16 |

## Ideas not measured here (needs a 2025 build)

| Id | What's missing |
|---|---|
| I833, I881 | 2025 VOE/WAR season values for the new weeks (the value histories end at whole seasons) |
| I883 | the change table needs 2025 coordinator changes |
| I1257, I817, I832, I1116 | a WAR or VOE rebuild with 2025 plays inside |
| I1089 | team-capital's own one-time 2025 test is unspent |
| I997, I1024, I1031 | fantasy-projections' and outcome-distributions' own one-time 2025 tests are unspent |
| I751 | coach cards from the coaching-choices build, no 2025 history |
| I444, I980, I983 | the crude forecaster's saved forecasts end in 2024 |
| I15, I11, I128 | the participation and availability forecasts end in 2024 |
| I224 | its play-by-play rating history ends in 2024 |
| I382, I541 | their base forecasts (player-opportunity) end in 2024 |

## Counting

Measured: 9 tested hunches, 8 count-only hunches and 17 ideas (34 rows). The count is the share of
measured rows that keep their direction on 2025 Weeks 1-16 alone, against 50%, with rows resampled by
topic. A row whose number can't be computed (too few cases) is left out and named.

## Amendment, before the 2025 read (2026-12-29)

Written after the old numbers were reproduced ([`old.txt`](old.txt)) and the dry run on 2024
([`dry_2024.txt`](dry_2024.txt)), and before any 2025 week was read.

**Measured: 12 rows.** H407, H335, H336, H357, H416 (tested hunches), H161, H155, H184 (count only), I87,
I681, I193, I1077. Every other row on this list is **not measured**: each needs its own build or harness
rerun. That is a cut for the session's size, not a RULES.md drop. This replaces the "25" in ODDS.md.

**Two corrections to the designs above.**
- **H416** is the first-half against second-half test (`natural-experiments/chains/games.py`), which is
  where its close result (+0.0022) comes from. The table named `team_runs`, whose result isn't close.
- **I1247** is not measured: its first result is a play-level design with the line and caller held, not the
  between-season yards a carry the table describes.

**What "2025 alone" means where the table didn't say.**
- **H161, H155:** pairs of 2024 and 2025 team-seasons.
- **H357:** the best inside tackle is picked on his 2024 value.
- **H184:** the split times of the games without a roughing call are averaged over 200 random draws (one
  draw moves the number by about 0.02 seconds).
- **I193:** backs who moved between 2024 and 2025.
- **I1077:** the correlation between a coach's 2025 opening edge and the same coach's mean edge in earlier
  seasons (2 or more). The first result was an odd-against-even split, which one season can't give.

**Old numbers.** 11 of 12 match to the second figure or better. H184 gives -0.011 seconds against a first
-0.018; the first is inside the range its random split times give (-0.030 to +0.004).

## Second amendment, before these rows' 2025 read (2026-12-29)

The strategy chat asked for the whole list: 12 of 34, picked for being cheap, can't answer the question.
**The other 22 rows are now measured, and H321 with a stand-in: 23 rows, 35 in all.** The "not measured"
cut above is withdrawn. The 12 already read stay exactly as scored. No 2025 week has been read for any of
the 23. No row is dropped after its 2025 number is seen.

Code: [`rows_a.py`](rows_a.py), [`rows_b.py`](rows_b.py), [`rows_c.py`](rows_c.py). Old numbers:
[`old2a.txt`](old2a.txt), [`old2b.txt`](old2b.txt), [`old2c.txt`](old2c.txt). The 2024 dry run:
[`dry_2024_2a.txt`](dry_2024_2a.txt), [`dry_2024_2b.txt`](dry_2024_2b.txt),
[`dry_2024_2c.txt`](dry_2024_2c.txt). Directions and topics are the ones in the tables above.

**What differs from the first code on 2025** (the smallest honest version, fixed now):

| Id | On 2025 |
|---|---|
| H321 | the head coach stands in for the play caller (no 2025 staff table). Pairs 2024 to 2025; fewer than 5 on either side and it is left out. On old seasons the stand-in gives +0.72 against +0.37 with the staff table |
| I441 | the front's success is scored without the dline-play forecast (its history ends in 2024); weights from earlier seasons only |
| I604 | margin against a simple Elo rebuilt from earlier games (the saved Elo history ends in 2024) |
| I1247 | the head coach is the play caller |
| I260 | rebuilt from plays on the build's definitions, with fixed pulls |
| I1522 | pairs 2024 to 2025, fitted on earlier pairs |

**Old numbers that don't match to the second figure.** H299 +0.27 against +0.29. I942 +0.010 against
+0.008. I1522 +1.36% against +1.41% (the first code, run again, gives 1.41; mine counts a few snaps
differently). I260 +0.002% against +0.02% (both a tie). Each is the same direction and well inside the
first result's range.
