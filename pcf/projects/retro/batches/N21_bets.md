# Night batch N21 (changes: a new QB or a new coach): design calls, odds and pass rules (2026-12-17)

Written and committed **before any run of a test**. Ideas: I380, I381, I382, I384, I411, I419, I420, I848. The odds and sizes are the ones in `IDEAS.md` and are **not changed**. Looked at before writing (no result read): the idea rows, N4's report and scripts, D9/D10's matched-absence scripts, the known-truths I839 script, `elo`/`team-efficiency`/`pace` code, the column names and season ranges of saved histories (aging's snap shares run 2016-2024), and that the `elo`, `team-efficiency` and `pace` walks rebuild from 2009 (row counts only). Known before this night, so not new evidence: N4's first look at I381 (the scheme does shift), I54's and I41's gains on 2017-2024, I247's bins, known-truths' market move of -1.18 and F633's -3.1.

## Common to every idea

- Every script starts with `seal()`; 2024 and earlier only (decision 0079). The vault stays closed.
- Every fitted shift or weight uses earlier seasons only (W27). Intervals are 90%, resampling weeks (team-week rows) or teams or QBs as named; 1,000 draws, fixed seeds. A **tie** is an interval that includes zero; a tie goes to the side named simpler.
- **Walks:** `elo/margin`, `team-efficiency` `off_next3_ridge` and `def_next3_ridge`, and `pace` are rebuilt by `pcf.validation.backtest.run` from 2009 (no saved history reaches before 2016). So shifts fit from 2009, the test window is **2016-2024**, and the **earlier-seasons check (W14) is 2011-2015**. Same models as the saved runs, so not new models.
- **Change flags** use what N4 used (`n4_common.events`): the schedule's starting QB and coach (the QB is the actual starter, known at kickoff: a disclosed limit, as in N4), the coordinator table (opening coordinator against last season's final one, 2007 on), and roster status plus the injury report (Out or Doubtful, or not on the game's roster) for missing starters.
- **Signal-free copies:** 19, the flags or inputs moved together to other rows of the same season. The idea must beat all 19 where a gain is the pass rule.
- **A planted-effect check (W37)** runs for every new null: a known effect is added to the outcome, the same code must find about its size, and nothing when none is planted.
- Gains per test season are saved (W13): `n21_<idea>_seasons.csv`. A gain carried by one or two seasons graduates flagged small.

## I411: one shift table for every change (the batch's main idea)

**Odds (row):** 40% the pooled table ties or beats the separate shifts on their own rows while covering more kinds; on every row +0.3% (80% -0.2% to +0.8%).

**Targets (three, each its own table):** team-efficiency's offense (EPA a play, next 3), its defense (EPA a play allowed, next 3), and Elo's home margin (each team's shift in its own points, applied home minus away).

**Kinds of change** (a team-game is flagged while the change is at most 8 games old; stages are games 1-2, 3-4, 5-8):

| Kind | Flag | Targets |
|---|---|---|
| qb | an in-season change of starting QB (N4's `since_qb`) | offense, margin |
| hc | a new head coach this season, or a mid-season change | offense, defense, margin |
| oc / dc | an opening coordinator who isn't last season's final one (2007 on; blank when the role changed mid-season) | offense / defense; margin both |
| ol | an offensive lineman who played 50%+ of snaps over the last 4 games is Out, Doubtful or off the roster; games since = consecutive games with one missing (2013 on, snaps) | offense, margin |
| wr | the WR or TE with the most targets over the last 4 games is Out, Doubtful or off the roster; games since as for ol | offense, margin |

**Three forms**, all walk-forward:
- **C2, today's (simplest):** only the graduated shifts, each alone: I54 (offense, qb, games 1-4) and I41 (defense, new coach, games 1-4). Elo gets none.
- **C1, a shift per kind:** every kind's own flat mean miss on its flagged rows (games 1-8), each fit alone, added up where a team-game has several.
- **P, the pooled table:** one ridge on the miss, with an unpenalized "any change" column, a penalized column per kind and a penalized column per kind and stage. The two penalties are picked by leaving one earlier season out, inside the training seasons only (grid 3, 10, 30, 100, 300, 1000, 3000 rows).

**Pass rules (two lines, reported apart):**
- **The claim (the odds):** P is not clearly worse than C1 on any kind's own rows (no interval entirely below 0), on any target.
- **Ships:** the ladder C2 → C1 → P, the simpler kept on a tie. P replaces C1 and C2 on a target only if its gain over **C1 and C2** on every row has an interval above 0; C1 replaces C2 only the same way. Every step also has to beat all 19 copies and not reverse on 2011-2015 (an interval below 0 there blocks it, W14).
- **Second outcome (W32):** the margin table is the second-level check below team EPA; both are reported.
- **Causal reading:** quarterback changes split into forced (the old starter Out, Doubtful or off the roster) and not (benched or other), and the injury-list kinds (ol, wr) are close to chance by construction. Coach and coordinator changes follow bad seasons, so their shift is read as "what the forecast misses", not "what the change does".
- **Planted check:** +0.03 EPA a play (or +2 points) added to one kind's flagged rows (wr): the pooled table's shift on that kind must move by at least half of it, and by under 10% of it with nothing added.

## I380: a smooth prior by dropbacks seen

**Odds (row):** 45% clear over v2 on both windows; +2% of backup starts' squared error (80% -1% to +4%); 50% it ties or beats the bins on 2016-2024.
- **Rows:** qb-talent v2's next-game forecast (`S.rows`), backup starts. **Curve:** miss = a + b x log(1 + dropbacks seen before the game) + c x rookie, least squares on earlier seasons' backup starts from 2007. **Against:** v2 as it is, and I247's two bins (under 100, 100+).
- **Windows:** 2016-2024 and 2010-2015. Gain dropback-weighted, QBs resampled.
- **Pass (the idea):** interval above 0 over v2 on **both** windows, every QB game not worse, beats 19 copies (dropbacks seen shuffled among backup starts within season).
- **Ships:** replaces I247's two bins only if it clearly beats them (the bins are simpler). If it only reverses nothing and clears on 2016-2024, the bins stay.

## I381: the scheme after a QB change (the CEO's)

**Odds (row, Claude's):** 30% it clears beside I54's shift; +0.5% of those rows' squared error (80% -1% to +2%). The CEO's words are in `IDEAS.md`; this tests them as the row's pay test states.
- **Rows:** offense, games 1-4 after an in-season change. **Base:** I54's flat shift. **New:** plus the team's own scheme shift **so far**: pass rate over expected and air yards a pass in the games already played since the change, less the games before it that season (zero in the change game, which has none yet), each with a slope fit on earlier seasons' flagged rows.
- **Secondary reading (the CEO's "heavy passing scheme"):** the slope on the team's pre-change pass rate and air yards instead.
- **Pass:** the new form beats the flat shift on the flagged rows (interval above 0), all rows not worse, beats 19 copies.
- **Causal reading:** forced against other changes.

## I382: the new starter's time with the team and coach (the CEO's read)

**Odds (row, Claude's):** 30% a tenure slope clears beside I54's shift; +0.5% of those rows' squared error (80% -1% to +2%); 60% the sign is right (longer tenure, smaller over-forecast).
- **Tenure:** the new starter's seasons on this team's roster before this one, and his seasons on any roster under this head coach before this one, each capped at 5. **Form:** flat shift plus both slopes, fit on earlier seasons' flagged rows.
- **Pass:** beats the flat shift on flagged rows (interval above 0), all rows not worse, beats 19 copies (tenures shuffled among flagged rows within season). Each slope alone is reported.

## I384: a backup start lowers the pass rate

**Odds (row):** 45% clears on backup-start rows; +2% of those rows' squared error in dropbacks (80% -1% to +5%); 70% every row not worse.
- **Probable starter:** I51's chance rebuilt as N1 did (walk-forward logistic); the last starter if the chance is 0.5 or more, else unknown. **Backup:** the probable starter isn't the team's most-started QB of the season so far (unknown counts as a backup not seen before). **Dropbacks seen:** his career dropbacks before the game, under 100 or 100+.
- **Shift:** walk-forward mean miss on backup-start rows by bin, on pace's `proe_shrunk`, `dropbacks_full` and `runs_full` (next game).
- **Pass:** dropbacks on backup-start rows (interval above 0), all rows not worse, beats 19 copies. **Second outcome:** runs, pass rate; then the passing and rushing boards (next game, 2019-2024) with the shift as an added column, by the yardstick's rule (interval above 0 and beats 19 copies).

## I419: a head coach's efficiency arrives in his second season

**Odds (row):** 20% the second-season carry is clearly above stayers'; if so a second-season weight pays about +0.1% (80% -0.2% to +0.5%).
- **Rows:** head coaches new in 2002-2023 who also coach the team in week 1 of year 2. Stayers: team-seasons where the same coach was already there the season before year 1 and stays for year 2. **Carry:** the slope of year 2's EPA a play on year 1's, season means removed; primary = net (offense less defense), offense and defense reported.
- **Pass:** new minus stayer carry above 0, interval above 0 (teams resampled), and above the best of 19 copies (the "new" label shuffled within season). **Movers:** coaches with an earlier head-coach job elsewhere: the new team's year-2 EPA beside their old team's final level (a correlation; small n, a reading only). The pay test runs only if the carry passes.
- **Planted:** +0.3 x year-1 added to year 2 on the new rows must be found.

## I420: a roster's aging as a team shift

**Odds (row):** 35% clear beside Elo's preseason; about +0.3% of the early weeks' margin squared error (80% -0.1% to +1.0%).
- **Shift:** over the players on the team's week-1 roster who played 50%+ of last season's snaps, the sum of (aging's expected snap share if he plays, less last season's share) times last season's share. Aging's snap forecasts cover 2016-2024 only, so team-seasons are 2016-2024, not 2007-2024, and there is no earlier window (a disclosed change of the row's rule).
- **Targets:** margin in weeks 1-4 (Elo's forecast plus a walk-forward slope on home shift less away shift) and season wins (least squares on Elo's week-1 rating, plus the shift), fit on earlier seasons, tested 2018-2024, seasons resampled.
- **Pass:** margin weeks 1-4 clears (interval above 0, beats 19 copies). Season wins and weeks 1-4 team EPA (offense and defense) are the second outcomes (W32). **Obvious input:** the snap-weighted mean age of the same players, beside Elo, is reported.

## I848: why the market and our matched absence disagree on a backup QB

**Odds (row):** 30% the market's move is within 1 point of the margin's matched cost on the same games; size: market -1.8 (-2.5 to -1.2), margin -3 (-4.5 to -1.5).
- **Games:** 2009-2024, regular season, where the team's main QB (most dropbacks over the previous 3 games, D9's rule) is listed **Out** on the injury report and takes no snap. Both instruments read the same games.
- **Market's move:** known-truths' ratings method (the season's spreads fit on games where both teams start their most-started QB; the move is spread less the fitted spread).
- **Margin's matched cost:** D9's match (same team, form within 0.04 EPA a play, seasons within 1, up to 8 games).
- **Pass:** the two are within 1 point of each other. **Which one the results side with** (my reading of "the next season's results"): margin less the closing spread on these games; near 0 sides with the market, near (market - matched) sides with the matched cost. **Decomposition (causal):** the match is also applied to the spread, so matched cost = matched spread move + matched miss against the spread. No ratings are compared across different game sets.
- **Planted:** none needed for a pass rule that isn't a null test; the decomposition's identity is checked.

## What we expect (W16)

About 2 of 7 pay (the night's expectation). The analogy: a doctor's chart of side effects. Each new drug (change) is logged alone today; one chart pools them, so a rare one borrows from the common ones.
