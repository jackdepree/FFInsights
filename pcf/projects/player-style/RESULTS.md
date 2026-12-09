# Player style: results (build, 2026-12-09)

> Bets: [`BUILD_BETS.md`](BUILD_BETS.md), committed before any run (2d92c9b). Decision: [0093](../../docs/decisions/0093-player-style-build.md). Code: `src/pcf/experts/player_style/`. Run `a4b17b67` (MLflow, experiment `player-style`); full report [`build/report.txt`](build/report.txt), gains by season [`build/gains_by_season.csv`](build/gains_by_season.csv), the sort for every season [`build/sort_walk.csv`](build/sort_walk.csv). The 2025 vault stayed sealed. D10's results had not arrived when this was written (see "D10" below).

## In short

**The table is built and ships as a descriptive table, not as a forecast gain.** Beside the player's own last season and roles-archetypes, the table adds **+0.37 points** of squared error on held-out movers 2021-2024 as a ridge (rung 3; 90% −0.96 to +1.88) and **+1.27 points** as extra coordinates in a refit of roles-archetypes' space (rung 4; 90% −0.97 to +3.71). Neither interval clears zero and neither beats all 19 shuffled copies, so by the brief's own failure rule the table ships as a descriptive table for roles-archetypes. What is solid is the sort: **17 cells follow the player on the training seasons (20 by 2024), and 7 of those 17 still follow on the held-out seasons**, led by WR depth, screen and deep share, QB scramble rate, DB road assisted share and TE shotgun share.

Ship: `outputs/player-style/a4b17b67.../history.parquet` (26,022 rows, 4,080 players, 2010-2024) and `cells.parquet`.

## What we expected (W16), and what went against it

**Frame:** the grape and the vineyard: a few style measures travel, most context stays with the team, and the table feeds roles-archetypes as more coordinates. **Matched (one line):** the stable travellers are pass-catcher depth and routes, scrambling, and a DB's assisted share; on-field context stays with the team.

**Against the frame:**
1. **The exploration's +2.1 points did not reproduce on a proper walk.** The second look found talent cells added +2.1 (90% +0.2 to +4.4) on 147 movers. The build's walk, 171 movers, a table sorted by the walk (not by hand), shrunk values and refit expected values gives +0.37 (−0.96 to +1.88). The second look's cells were chosen with the whole 2016-2024 seasons' pairs in view and used nflverse's all-seasons expected values.
2. **The over-expected measures lose their portability once refit on earlier seasons** (W27, assumption 4). WR yards after the catch keeps 43% across a move on the held-out seasons, yards after the catch over expected 51% (interval touches zero), catch over expected −17%. The brief said these drop out if they don't hold; the shipped list keeps them in the table by the training-seasons sort, and the held-out re-check flags them.
3. **The shrunk intervals are too narrow for next season.** B15: 40% (bet 70-90%). They are intervals for the true rate this season, so next season's own noise isn't in them.

**Tests:** the full suite passes (1,071 passed, 192 deselected by the repo's default markers, 5 min), including the 8 new `tests/experts/test_player_style.py` tests.

## The bets against the results

| # | Bet | Odds | Result |
|---|---|---|---|
| B1 | The table beats its shuffled null on held-out movers | 70% | **Lost.** Rung 3 beats 18 of 19 copies but its interval spans zero; rung 4 beats 18 of 19, the best copy +1.41 against its +1.27 |
| B2 | Size: about +2 points (80% −0.5 to +5) | | **+0.37** (rung 3), inside the range, far under the middle |
| B3 | The structured rung beats the ridge rung | 40% | **A tie** (+0.90 points, 90% −0.85 to +2.57); the tie goes to the simpler ridge |
| B4 | Shrunk beats raw on each measure's own next season in more than half the cells | 85% | **Won**: 17 of 17 cells clearly; +30.9% of squared error over raw (bet +6%, 80% +1 to +15: far above) |
| B5 | Shrunk beats the position-and-role mean in at least half the cells | 75% | **Won**: 10 of 17 clearly (+33.7% pooled); it loses to the role mean for LB dime share and the WR and LB field-pressure cells |
| B6 | Shrunk beats raw as the ridge's input on the target | 55% | **A tie** (+0.12, −0.93 to +1.15) |
| B7 | At least 8 of the 10-11 starting cells stay portable | 65% | **Won**: 9 of 11 (lost: QB air yards, TE yards after the catch; both borderline) |
| B8 | A new cell outside the starting table is portable and survives the held-out re-check | 40% | **Won**: 8 new cells portable on the training seasons; 2 survive (TE shotgun share, LB man share on the field) |
| B9 | Every portable cell still follows on held-out seasons | 20% | **No**: 7 of 17 |
| B10 | At least three quarters still follow | 70% | **Lost**: 41% |
| B11 | Gain larger on movers than stayers | 55% | Weakly yes: +0.37 against +0.29 (a tie) |
| B12 | One position carries most of the gain | 60% | Yes, WR (+1.42, 70 movers); TE, RB and QB are ±0.8 or less |
| B13 | No reversal on the earlier seasons | 85% | **Won**: rung 3 −1.68 (−5.88 to +2.92), rung 4 +1.03 (−3.67 to +5.94); neither interval wholly below zero (see F665 for the first run's reversal) |
| B14 | The table adds to the crude receiving board | 30% | **Lost**: −0.20% of the squared error (90% −0.33 to −0.08); verdict neutral; copies' best +0.06% |
| B15 | The 80% intervals cover next season's measured rate 70-90% | 50% | **Lost**: 40% |
| B16 | No noise added | 80% | Absolute error improves +1.09% on movers; the range-score form wasn't computed (decision 0093 call 12) |
| B17 | A feature table for roles-archetypes and player-opportunity, no replacement | 90% | **Yes** |

## Findings (numbers from F660)

- **F660. 17 of 82 candidate cells follow the player on the training seasons (20 by 2024)** (movers design, pairs with next season through 2020, play-by-play from 2009). WR air yards (kept 75%), YAC (93%), YAC over expected (100%), catch over expected (76%), screen share (117%), deep share (68%); RB air yards (79%); TE deep share and shotgun share; QB scramble rate (98%); DL and DB road assisted share (75%, 85%), DL road outside-run tackles (86%); LB dime share, field man and field pressure; WR field pressure. Full table in the report.
- **F661. Only 7 of those 17 still follow on 2021-2024:** WR air yards (kept 94%), screen share (54%), deep share (97%); QB scramble rate (99%); DB road assisted share (95%); TE shotgun share (103%); LB man share on the field (62%). The rest (WR YAC 43%, YACOE 51%, catch over expected −17%, RB air yards on 18 movers, TE deep share, DL assisted share 40%, DL road outside-run tackles, LB dime, WR and LB field pressure) fail. Several of the 17 are the multiple-testing tail of 82 cells (about 4 false passes are expected at a one-sided 5% bar).
- **F662. Shrinking works on the measure's own next season:** +24.7% of weighted squared error over the raw rate with one season, **+30.9% with three seasons**, and three seasons beat one by +8.3% (4.9 to 11.1). It beats the role mean clearly in 10 of 17 cells; where a cell's repeat is low (field pressure, dime share) the role mean is better.
- **F663. The table adds almost nothing to movers' next-season yards beside their own last season and roles-archetypes:** rung 1 (raw) +0.26, rung 3 (shrunk) +0.37, rung 4 (coordinates) +1.27 points (all intervals span zero; 171 movers: WR 70, RB 52, TE 25, QB 24). The baseline removes 12.5% of the movers' squared error. Two seasons of four are above zero for rung 3 (2021 +0.18, 2024 +1.51); rung 4's gain is carried by 2024 (+4.54, the only season whose interval clears zero) and 2021.
- **F664. On the crude yardstick's receiving board the table is neutral to slightly harmful:** −0.20% (90% −0.33 to −0.08), range score −0.03%.
- **F665. A first run showed a reversal on the earlier seasons (rung 3, −24 points) that was a design fault, not a finding:** a cell whose data the training rows mostly lack (man or zone share before 2018) became a nearly constant column. A column now enters the ridge only if at least half the training rows have it (decision 0093 call 9). After it, the earlier seasons read −1.68 (−5.88 to +2.92), a tie.
- **F666. roles-archetypes has no quarterbacks,** so a QB's baseline is his own last season; rung 4 cannot move a QB.
- **F667. The shrunk table's 80% interval is for the true rate this season:** it holds next season's measured rate in 40% of held-out rows, so a user wanting a forecast interval should widen it by next season's own noise.

## The case against

1. **171 held-out movers over four groups** cannot separate gains under about 3 points; every headline interval spans zero. A small gain could be real and invisible.
2. **The cell list is a sort of 82 cells at a one-sided 5% bar**, so false passes are expected; the held-out re-check keeps 7 of 17. The ridge uses all 17 from the training sort (as the walk requires), which dilutes the 7 stable cells with 10 that don't hold.
3. **The baseline already holds the usage axes the stable cells describe** (depth of target is roles-archetypes' `t3_adot`; F77 said so), so the table is mostly the same information a second time. The honest reading of F661 is that the stable cells are the ones roles-archetypes already carries.
4. **Rung 4's +1.27 is a refit and a table at once:** its gain over the control refit is the same number (the control equals roles-archetypes), but 2024 carries most of it and its null's best copy reached +1.41.
5. **My expected-yards and completion models are simple** (six features, boosted trees); a better one might keep YAC and catch over expected portable. The over-expected cells fail partly because of this refit.
6. **The target is a ratio of season sums,** each row weighted equally, so a mover's noisy short season counts as much as a full one (as in the second look).

## A suggested spot-check

**F661's held-out re-check of the over-expected cells.** Walk through WR yards after the catch over expected: the rows, the refit expected values (a model on 2009 to S-1), its movers and stayers repeat on 2021-2024 (+0.19 against +0.37, kept 51%, interval touching zero), and what the answer is with nflverse's all-seasons expected values on the same pairs. This is where the build differs most from the exploration and the CEO's "talent" cells (the second look's +2.1) lived.

## D10 (results in; nothing re-run, the CEO decides whether D10 changes the table now or next round)

Source: `pcf/projects/retro/batches/D10.md` on branch `claude/night-batch-d10-c9a47a`. Odds below are mine and written after reading D10, before any re-run. "Moves rung 3" means: the held-out gain of +0.37 (90% -0.96 to +1.88) changes by 0.5 points or more.

| D10 result | Changes the cell list? | The rookie rows? | The ridge? | Odds folding it in moves rung 3 | The re-run |
|---|---|---|---|---|---|
| **I670 / F650, QBs:** depth keeps 79% (26 to 138; 51 pairs, 2009-2024), scramble 102%, sack rate 54%, time to throw 23% | **Yes for QB air yards.** My sort dropped it as borderline (movers' interval lower end -0.02, kept 57%, 43 movers on pairs through 2020). D10's 79% on all 2016-2024 pairs with a 200-dropback floor would put it back; with my 150 floor and the 2020 cut it sits on the bar. Sack rate (54%, 63% on 2016-2024) is a candidate I never listed (not in the brief's measure list). Time to throw stays out, as in my sort | No | One more QB column; 24 held-out QB movers | 10%: QB rung 3 was -0.76 (-2.21 to +2.59), the QB group is 24 rows | A line in the sort (the cell exists); the sack-rate cell needs a numerator and denominator in `measures.py` and one data rebuild: under an hour |
| **I676 / F655, rookie WRs:** combine height, weight and forty add +16.0% (+4.1 to +26.8) to draft round for first-season depth | No (a rookie has no previous season, so no cell is sorted) | **Yes.** A rookie WR has no row today (the table starts at his second season). A starting depth row from combine and round fills it | A rookie-row feature for rung 3 only if rookies enter the target's pairs (they don't: both seasons over the floor) | **0%** on rung 3's held-out movers (movers are not rookies). Real for rookies' own forecasts (player-opportunity, the offseason board) | New code: load the combine through the gateway (not served yet; **needs the CEO's sign-off as a data addition**) plus a walk-forward ridge by draft year: about a session |
| **I678 / F657, backs:** targets a pass snap keep 60% (37 to 83), depth 39%, yards-after-catch share 24% | **Mixed.** Targets a pass snap is not a candidate cell (usage; roles-archetypes `t1_tgt_per_pass` holds it). Depth 39% fails the half bar (my RB air yards passed on 33 movers, 79%, and failed held-out on 18) | No | No (RB rung 3 was -0.40) | 5% | Nothing to add; a note in the RB cells |
| **I671 / I672 / F651:** the new QB owns neither a mover's efficiency nor his depth (+0.51% and +0.23%, both ties) | No | No | No: confirms that no new-team column belongs in the table | 0% | none |
| **I673 / F652:** a two-way player effect keeps 36% (2 to 77) | No: under half, a tie goes to the raw value, which is what the table already carries | No | No | 0% | none |

**Read together:** D10 changes at most one cell (QB air yards back in) and adds a rookie row that the movers test cannot see. Folding it in now would move rung 3's held-out gain by about 0.1 points in my odds (**10% it moves it by 0.5 or more**), so my recommendation is **not to re-run the ladder for D10's sake**: add QB air yards in the next table revision with the held-out re-check, and take the rookie row there too.

**I690 (homed here by D10): a rookie's starting depth row built from his combine, pulled to his first four games.** Odds: **45%** it beats the league average of depth for rookie WRs with the interval above zero (I676 already shows +16% over draft round alone); about +10% (80% +2 to +20) on first-season depth, and 30% it still adds after four games of his own (the pull to his first four games will take most of the combine's weight). It would change a shipped output: the table's first row for rookies, which today is empty, and player-opportunity's rookie rows (decision 0081 uses draft capital only). **Which build:** the next revision, not this one. It needs the combine as a gateway part (a data addition that needs the CEO's sign-off), and it tests on rookies, which this build's target cannot score.

## Open ideas this build considered

None other than D10's is homed in `player-style`. Not run, with reasons: **I173** (movers' pull, skill-over-expected's idea on team-owned traits; the table holds only portable measures); **I591** (job values beside efficiency; homed in `player-opportunity`'s next round).

## New ideas (numbered from I700; W28's bar: 30%+ and would change a shipped output, else not planned)

| # | Idea | Odds | Home |
|---|---|---|---|
| I700 | NGS separation as a table cell (it follows, kept 111%, F-exploration) once the gateway serves `ngs_receiving` | 30% it adds beside depth; +0.3 points (80% −0.5 to +1.5) | `scorekeeper` or a data-layer task (a new gateway part needs the CEO's sign-off) |
| I701 | The seven stable cells only (WR depth, screen, deep; QB scramble; DB assisted road; TE shotgun; LB man) as the ridge's table, against the 17 | 35%; +0.5 points (80% −0.8 to +2) | **roles-archetypes v2's revision test** (the brief's option 1), where the coordinates are tested |
| I702 | A better expected-YAC and catch model (receiver and defender features, more seasons) so over-expected measures keep portability | 15% | **Not planned** (below W28's bar; a QB's and WR's YAC repeat is mostly the same) |
| I703 | Widen the shrunk interval with next season's noise so it covers 80% (B15) | 70% it reaches 75-85%; changes the shipped interval | **Done in the next table revision** (a cheap change with the CEO's go) |

## For the build chat to log at merge

- **FINDINGS:** F660-F667 above.
- **KNOWLEDGE:** the stable core (F661), the table's null gain (F663), the over-expected cells' loss of portability (F661/F666).
- **IDEAS:** I700-I703 (homes above).
- **CONSISTENCY:** every portable cell's stayers' repeat, movers' repeat and share kept are in `build/sort_walk.csv` (as of 2020 and 2024) for the new rows.
- **HUNCHES:** none opened or closed here.

## Questions for the CEO

1. **Ship the table as a descriptive feature table only** (the brief's failure rule), with the stable core flagged (F661)? Or hold it until D10's results are folded in?
2. **Is the roles-archetypes revision test worth running** with the seven stable cells (I701), or does F663 (+1.27 on 171 movers, one season carrying it) close that path?
3. **May the gateway take NGS receiving** (I700)? It needs your sign-off as a data-layer addition.
