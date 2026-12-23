# N27, forecast half (part A): bets and pass rules (committed before any run)

Night batch N27, 2026-12-22 (the CEO approved the start). Branch `claude/n27-forecasts-ff0153`, cut from `pcf/retro-14`. The other half (td-expert I1045, H260, the scorecard I631) is a sibling session's. Odds come from `IDEAS.md` where a row has them. Test seasons stop at 2024; the 2025 vault stays closed. Data is read from a copy in this worktree's `pcf/data`; the main checkout's data and the live ledger are not written. No MLflow runs, no publish, no registry pin changes. Code and saved outputs' columns were read before writing this; nothing was run.

Items 1-3 put recorded results into the package, so their bet is that the package reproduces them. **A recorded gain that doesn't reproduce stops that item.** Item 4's second half is a test.

## 1. opportunity-quality: the blend as `eff_rest` version 2 (I553, I965)

- **Form:** mean = half lasso, half trees (each held at 0), refit each season; offsets for season s from the blend's own walk-forward misses of seasons before s, by position and size of forecast (N25's pre-registered form; not the in-fold form).
- **Pass:** on 2016-2024 the package's history has the same player-games as version 1; coverage 81.5% (within 0.3 points); range score +1.13% (within 0.1) over version 1; a test shows a later season's outcomes don't move an earlier season's ranges; version 1 is untouched.
- **Odds:** 90%. **Size:** +1.13% (80% +1.08 to +1.18; a rerun, not new evidence).
- **Earlier season (a reading):** 2015 is the only one with offsets before 2016; coverage 75-85%, 70% sure.

## 2. player-opportunity, next season: shrunk three-season efficiency (I962; row odds 75%)

- **Form:** N26's two columns (EPA a target shrunk by 60; EPA a carry by 100; three seasons, weights 1, 0.5, 0.25) added to N1 for next season only. Rest of season unchanged.
- **Pass:** from package code, N1 + columns over N1 on opportunities: +2.68% (within 0.15) on 2019-2024, +1.81% (within 0.3) on 2016-2018 with its interval not wholly below zero; next season's 80% ranges cover 75-85% pooled; the rest-of-season history's inputs don't include the columns.
- **Odds:** 90%. **Size:** +2.68% (80% +2.6 to +2.75).

## 3. player-opportunity, next game: backs' ranges by usage tier (I340) and rookies' draft capital (I342)

- **Form:** (I340) for backs' carries and opportunities, a negative-binomial dispersion per third of his forecast, cut and fit on earlier seasons; every other position and targets as today. (I342) on rookies' rows, the shipped unconditional forecast plus a least-squares correction of its miss on draft capital and position, fit on earlier seasons' rookies; capital from the draft number the gateway carries. Ranges for a lifted rookie use the lifted mean over his chance of a snap. The `_if_plays` quantities are not lifted (not what was tested).
- **First check:** neither is in the code today.
- **Pass, I340:** backs' randomized coverage 79.8% (carries) and 80.4% (opportunities), within 1 point; range score -1.84% and -1.58% against by position, within 0.4.
- **Pass, I342:** +1.69% of rookies' squared error (within 0.25), interval above zero, above 19 copies.
- **Together:** backs' coverage stays 75-85% with the lifted means, and the pooled range score on every row is not worse than with I340 alone.
- **Earlier seasons (W14):** 2017-2018 for both (the walk allows it). A reversal (interval wholly on the wrong side of zero) blocks that change.
- **Odds:** I340 reproduces 85%; I342 reproduces 80% (the draft number may differ from the draft table the test read); together 85%; no reversal for either 80%.
- **Size:** I340 -1.8% and -1.6% (80% -2.0 to -1.4); I342 +1.7% (80% +1.5 to +1.9).

## 4. QB rushing: the row in the package (I961), then its carries in the QB rushing yards forecast (I1060)

- **Wiring part, pass:** the package's row equals N26's on every board row (difference under 1e-9), with +6.93% on carries over the obvious count, 2019-2024. **Odds:** 95%.
- **The test (I1060), set here before any run:** the crude forecaster's next-game `qb_rushing` board (today's published forecast), with and without the row's carries as one more input, both averaged over seeds 1-5. Gain = share of squared error on yards removed, 2019-2024; 90% interval from weeks resampled.
  **Passes** if the gain is +0.5% or more, the interval is above zero, it beats 19 copies (the carries moved among QBs of the same week, each averaged over the same seeds) and 4 of 6 seasons are positive.
- **W14:** 2017-2018 (fit from 2016). An interval wholly below zero **blocks shipping**. A tie is reported, not blocked.
- **Planted:** a shuffled twin of the carries planted into yards at 2% of the base's squared error must be found; with nothing planted it must add nothing.
- **Readings:** range score and 80% coverage for both; the carry share (I710) is not included (blocked by W14).
- **Odds:** 75% the interval is above zero (the row's); 65% the whole rule; 70% no reversal on 2017-2018. **Size:** +2% (80% -0.3% to +4%). The +2.83% was measured on these seasons already, so only 2017-2018 is new evidence.
