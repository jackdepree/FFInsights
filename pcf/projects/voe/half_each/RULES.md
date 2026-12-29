# VOE version 4, half each on a pass: the checks and their rules (2026-12-28)

Written and committed **before any version 4 value or check result was opened**. Seen beforehand: play counts (156,659 targeted passes; 4,950 passes with a passer and no named target; 11,271 sacks; no targeted pass lacks a passer), and `pass_share/RESULTS.md`.

The CEO, 2026-12-28: "use half each on passes, so a pass is no longer paid twice." Half each is the fallback of `pass_share`. **It was not shown to be better than any other share.**

## What changes
A **targeted pass** (a pass play, not a sack, with a passer and a named receiver) counts half for the passer and half for the receiver. Interceptions included. Everything else is version 3: the same outcome (`sresid`), the same shrink constants, the same pooling. No refit: the shrink constants are counted in chances, so they don't depend on the size of the credit.

## The baseline: half the play's value over the situation
- **Used:** each gets half of `sresid` (the play's smoothed EPA less what the situation expects). Zero means what it meant in version 3 and in every other VOE job: what the situation expects. The two halves add up to the play, with nothing left over. Every receiver's value is exactly half of version 3's.
- **The other reading** (`pass_share/RULES.md`: take off the season's average targeted pass, m, then share what is left): passer plus receiver would equal the play **less m**, and m would be a line nobody is paid. A receiver's zero would become "an average target", a shift that grows with his targets. It would also push the quarterback's average lower, not hold it. Printed beside in check 4 as a side line; it can't be chosen from the results.
- **Known cost of the reading used:** the quarterback keeps all of a sack and half of a completed throw, so the average quarterback's value falls below zero. That follows from sharing passes and not sacks. It is measured and reported, not adjusted.

## Checks
All on 2016-2024. 2025 and 2026 are not read.

**Check 1, the books.** On every targeted pass, passer's credit plus receiver's credit equals the play's `sresid` (largest gap under 1e-12). Season by season, the summed raw credit (before shrinking and pooling) of the two jobs is shown beside today's. **Passes if** the gap holds on all plays and no other play's credit moved.

**Check 2, carry (the CEO's priority).** A man's value here is his rate a chance in one season (credit / chances), floors as `values.FLOOR` (passer 200, receiver 50).
- *Team to team:* correlation of season s with season s+1, men whose main team changed.
- *Game to game:* correlation of his odd games with his even games of the same season (his games numbered in week order), at least half the floor in each.
- Passers and receivers apart; receivers also by position (WR, TE, RB). Version 4 less version 3 on the same men, 90% range from resampling players (2,000 draws).
- Halving alone can't change a correlation, so **only the passer's numbers can move** (his mixes halved throws with full sacks).
- **Passes if** no passer or receiver difference has its 90% range wholly below zero. A middle estimate below zero is stated in the short answer as "not at least as well", even if it passes.

**Check 3, the roster-change test** (`rct`, the shipped columns, walk-forward), version 4 less version 3, offense, defense and both sides, 2019-2024 and the earlier seasons 2017-2018. **Stop** (no registry entry) if any 90% range is wholly below zero. A tie passes: this is an accounting fix.

**Check 4, who moves (2024).** A man's total is the sum over his offense jobs (passer, back, receiver) of value x chances (pooled three seasons, as published), in expected points. Within each position (QB, RB, WR, TE): the 15 biggest rises and falls of that total, and the top 10 in both versions.

**Check 5, replacement level** for the pass jobs, `pass_share`'s definition (men under 200 passes as passers, under 50 targets as receivers, in the three seasons before; their summed credit a target), 2019-2024, on version 4's credit, and with the season's average taken off beside it.

**Also required:** version 3's history rebuilt from this branch equals the saved run `dbad2fdd`; version 4's rows other than passer and receiver equal version 3's; VOE's caches are byte-for-byte unchanged; no existing source file changes.

## What we expect (Claude, before any result)
Receivers' correlations identical. The quarterback's move by less than 0.05 either way. The roster-change test ties (only the quarterback column changes shape). The average quarterback goes from about zero to below it.

Version 4 enters the registry only if checks 1, 2, 3 and the "also required" list pass. Checks 4 and 5 report.
