# qb-talent's second build: bets written before any run

> Written 2026-12-10, before any script of this build ran. The odds and sizes of I650, I560, I571 and I565 are copied from `IDEAS.md` as written on 2026-12-07/08; this page adds each idea's pass rule. Ranges follow W19 (a method on the same data gets a low end below zero; a new column of information gets a high end at least twice its middle). The 2025 vault stays sealed (decision 0079). Ties go to the simpler side (rule k): no new input, no new range rule, no re-walk.

**Setting (all four):** fit from 2006; test seasons 2016-2024, each fit on earlier seasons only; earlier-seasons check 2010-2015 (W14). Intervals: 90%, QB-weeks/season-weeks resampled (2000 draws). Five-seed interval wherever a fit has a seed (decision 0083). Gains per season saved beside the pooled gain (W13). Obvious-input check run for each. Shuffled copies (19) for every new column.

## I650: QBR as an input to qb-talent's own next-game forecast

- **Target:** next game's EPA per dropback (qb-talent's in-season target, QB games with 15+ dropbacks, weighted by dropbacks); also the crude yardstick's passing board, next game.
- **Test:** qb-talent's shipped next-game forecast (rung 2 plus the backup-start offset) against the same regression with ESPN's QBR over his last 8 games (dropback-weighted, as D9) added as a second input, slope fit on earlier seasons only.
- **Pass rule (ships):** the gain on EPA per dropback has its 90% interval above 0 **and** beats all 19 shuffled copies **and** is positive in at least 6 of 9 test seasons **and** does not reverse on 2010-2015 **and** still counts beside the obvious input (his own pooled EPA rate; QBR is also tried as a replacement for it). Otherwise it ties and the simpler forecast (no QBR) stays.
- **Claude's odds (IDEAS.md, I650):** 30% it clearly adds. **Size:** +0.2% of squared error (80% range −0.3% to +0.8%) on EPA per dropback; passing board +0.26% (F637) stands as the prior.
- **Caveat to report whatever happens:** ESPN re-states QBR, so the history is today's values; the live ledger would read values as ESPN shows them before kickoff. If it passes, shipping also needs a live-time source of QBR, a new dependency on a file release (known-at is by week, `DATA_SOURCES.md`): reported, and shipped only if the live adapter can read it as of kickoff without a new source (the release is already a read source, D9).

## I560: QB carry share beside qb-talent's designed runs, QB rushing yards

- **Test:** crude yardstick rushing board, next game, base = the crude forecast + qb-talent's designed-run rate; add the QB's own carry share (as F561/F630, raw share).
- **Pass rule:** gain with 90% interval above 0, beats 19 copies, positive in 6 of 9 seasons.
- **Odds (IDEAS.md):** 45% it still counts; **+0.5%** (80% −0.3% to +1.5%). My read: F630 showed the share ties when set against the QBs' average; F561's +1.35% is vs the crude only, so the designed-run rate probably holds most of it.
- **Verdict if it fails:** "already held" (it ties beside designed runs); F561's gain moves into the designed-run rate.

## I571: rest-of-season drift sized by games left

- **Test:** the in-season rating's rest-of-season range (drift variance) rescaled by games left (a variance multiplier fit on earlier seasons per thirds of the season); coverage of the 80% range by thirds, and range score.
- **Pass rule:** every third's coverage in 78-82% **and** the range score improves with the 90% interval above 0. A range that improves coverage but not the range score ties (simpler = one multiplier).
- **Odds (IDEAS.md):** 45% every third lands in 78-82%; range score **+0.1%** (80% −0.1% to +0.4%).

## I565: backtest re-walked against the season so far

- **Test:** each play's situation cell mean (the EPA over expected baseline) is built from only plays played before that game (season so far, plus the earlier season as a prior for the first weeks), not the whole season's league means; re-walk next-game EPA per dropback and value; compare squared error and the per-game difference in the forecast.
- **Pass rule (ties):** the re-walked backtest ties the pinned one (interval of the difference includes 0). It changes anything only if the re-walked rung 2 reverses a pinned verdict (the shipped rung stops beating the next lower rung) or the gain moves by more than its interval.
- **Odds (IDEAS.md):** 70% ties; size **0.0%** (80% −0.3% to +0.2%) of squared error. Live forecasts differ from the backtest by a median 0.008 EPA per dropback (live-experts round 2).
- **What it can change:** only the saved history (what downstream experts train on), never the live forecast, which already reads only what was known.

## Shipping and live

Anything that passes goes in `src/pcf/experts/qb_talent/` with tests, a decision from 0094, and the registry entry; the live adapter (`pcf/validation/live.py`) must still produce forecasts for a replayed 2026 week with `send=False`. Anything that changes what the ledger records is flagged in RESULTS2.md.
