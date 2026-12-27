# Recheck of old VOE and WAR findings (2026-12-26)

29 numbers in 21 findings rerun from the saved code and inputs: **17 match, 12 don't** (in 10 findings). Flags only; no verdict or finding is changed.

A rerun reads today's saved inputs, so a flag can mean the input moved (a newer VOE version) as much as the number being wrong.

## Flagged

| Finding | Number | Ledger | Today's line | Script | Why, as far as known |
|---|---|---|---|---|---|
| F1174 | quarterback expert in the seat, offense, expected starter (interval moved) | +1.18 / +0.79 / +1.58 | `PART 1 offense, expected starter: +1.18% (90% +0.79 to +1.56)` | `war/qb_seat/check.py` | the ledger quotes the first run; this is a separate rebuild, and only the resampled interval or the second decimal differs |
| F1177 | qb-talent's next season against WAR's own (interval moved) | -2.0 / -6.5 / +2.2 / 213 | `PART 3 qb-talent against WAR's own: -2.0% (90% -6.6 to +2.2); 213 pairs` | `war/qb_seat/check.py` | the ledger quotes the first run; this is a separate rebuild, and only the resampled interval or the second decimal differs |
| F1135 | next season's points a target without interceptions (interval moved) | +0.70 / -0.33 / +1.79 | `DECIDES points a target +0.70% (-0.36 to +1.79) pairs 819` | `player-or-team/receivers.py` | the interval moves from run to run of the same code (its resampling isn't pinned). The offense test reads VOE's shipped sums, which likely moved with the run-defense fix |
| F1135 | VOE's offense test, new over shipped (DIFFERS) | -0.19 / -2.85 / +2.45 | `2019-2024 new +11.87 (+3.73 to +20.32) \| over shipped -0.06 (-2.75 to +2.65)` | `player-or-team/receivers.py` | the interval moves from run to run of the same code (its resampling isn't pinned). The offense test reads VOE's shipped sums, which likely moved with the run-defense fix |
| F1129 | VOE's defense test, runs only (DIFFERS) | +4.56 / +1.15 / +7.96 | `2019-2024 runs only +4.63 (+1.19 to +8.08)` | `player-or-team/ideas_rebuild.py` | VOE's code changed after the finding (66653948 and 5886c22e: run defense on run plays only, snaps counted by game and play), so this rerun can't rebuild the old arm |
| F1129 | VOE's defense test, as published (DIFFERS) | +6.14 | `2019-2024 published +4.63 (+1.19 to +8.08)` | `player-or-team/ideas_rebuild.py` | VOE's code changed after the finding (66653948 and 5886c22e: run defense on run plays only, snaps counted by game and play), so this rerun can't rebuild the old arm |
| F1134 | defense test, snaps counted right (DIFFERS) | +6.21 | `defense test, counted right, published         +4.63 (+1.43 to +8.08)` | `player-or-team/run_defense_rebuild.py` | VOE's code changed after the finding (66653948 and 5886c22e: run defense on run plays only, snaps counted by game and play), so this rerun can't rebuild the old arm |
| F1139 | next season's points a play with runs (separate rebuild) (DIFFERS) | +1.13 | `separate rebuild: +1.11%, 403 pairs` | `player-or-team/qb_runs_check.py` | the ledger quotes the first run; this is a separate rebuild, and only the resampled interval or the second decimal differs |
| F901 | lineman-absence column, fixed slope (DIFFERS) | +4.08 / +1.28 / +6.68 | `shipped offense sums +11.94% (+5.0 to +18.8); with the term +16.05% (+10.2 to +22.0); over shipped +4.11 (+1.29 to +6.73)` | `retro/batches/n25_i510a.py` | the same code change moved the shipped sums it is added to (offense +11.85% to +11.94%) |
| F906 | ranges from earlier misses, % held (DIFFERS) | 78.2 | `new, by job and tercile of chances (the verdict): pooled 78.9% (3,248 pairs); by job qb 75.5%, back 75.5%, receiver 78.7%, rush 79.5%, run_d 79.5%; by` | `retro/batches/n24_g4_i613.py` | VOE's code changed after the finding (likely cause, not isolated) |
| F591 | targets over expected repeat; movers keep (% kept) (interval moved) | 0.80 / 96 | `targets over expected: repeats 0.80 (0.77 to 0.82) over 1,855 pairs; movers keep 97% (440 movers)` | `retro/batches/n17_coverage.py` | movers kept 97% today against 96%; not traced |
| F592 | VOE's 80% ranges hold the player's next rate, % (DIFFERS) | 69 | `pooled over the five shipped jobs: 72.2%` | `retro/batches/n17_voe.py` | VOE's code changed after the finding (66653948 and 5886c22e: run defense on run plays only, snaps counted by game and play), so this rerun can't rebuild the old arm (likely cause, not isolated) |

## Matched

| Finding | Number | Ledger |
|---|---|---|
| F1174 | the same with the listed starter | +1.60 |
| F1175 | expected starter is the listed one, % of team-games | 93.2 / 4,222 |
| F1176 | WAR on the corrected VOE, both sides | -0.005 / -0.009 / -0.001 |
| F1171 | quarterback expert, offense (decides) | +1.56 / +1.08 / +2.03 |
| F1171 | backup starts | +4.20 |
| F1171 | usual starter | +0.91 |
| F1172 | two line experts, both sides | +0.16 / -0.15 / +0.46 |
| F1172 | two line experts, offense | +0.16 / +0.01 / +0.32 |
| F1170 | weights that bend with what we know of the lineup | +0.04 / -0.16 / +0.23 |
| F1135 | WAR's weekly error | +0.05 / -0.01 / +0.12 |
| F729 | gate WAR beyond VOE | +0.069 / +0.049 / +0.087 |
| F1134 | offense test, snaps counted right | +11.94 |
| F1133 | WAR's weekly error with the run-only plus-minus | -0.03 |
| F886 | job value beside shrunk pooled EPA, pooled | -0.00 / -0.85 / +0.91 |
| F631 | replacements' value beside Elo, the margin | -1.56 |
| F638 | VOE job sums beside crude, next game's yards | +0.534 |
| F441 | pass rush values repeat; movers keep % | 0.72 / 94 |

## Not rerun

| Findings | Why |
|---|---|
| F731, F738-F742, F744 | come out of a full WAR build; no script reruns one of them alone, and WAR's code is being changed in another session |
| F730, F740, F741 | the same: WAR's build report |
| F35, F46-F48 | VOE's exploration looks: they cache fitted models and fit nets, too slow for this pass |
| F440-F455 | VOE's build report: needs a full VOE build |
| F940 | n25_i613.py compares against a rebuilt history passed as an argument; that file wasn't kept |
| F942 | same column as F901, which is rerun |
| F1128 | ideas_rebuild.py links needs the first session's scratch folder |
| F1132, F1133 (player level) | need the run-credit session's intermediate files; only the weekly gate is rerun |
| F585-F588 | team-strength's exploration: not tried in this pass |
