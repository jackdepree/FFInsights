# Pocket 1.6 refit: rules and odds, before any code (2026-12-30)

**Why:** the strategy chat's brief says to refit only if the sack rate leaves its range. The picture gate has no sack line, so the range used is the fit's own: sack 6.1 to 8.9% on the fit's clock. 1.6's ten settings give 9.2% (5.1 to 13.6), none of ten inside ([`fitrange_1.6.txt`](fitrange_1.6.txt)).

**Settings:** only the 400 that the 1.2 search re-ran at full size (`keep3_sets.npy`, read only). No new settings, no narrowing or widening.

**Targets:** the fit's own seven four-man numbers and bars (`tune3.json`): pressure 29.0, sack 7.5, pressure by time to throw 5.6, 11.9, 19.3, 27.9, 62.1. No new target. The fit's three sack-time numbers mix four, five and six rushers, which these rules have not been checked on, so **they are left out of the pass rule**; four-man sack times are reported.

**Steps:** 1.6 rules, four rushers. Screen all 400 at 2,000 plays (dice seed 11): kept if each of the seven is within 2.6 bars and pressure under 2.0 s is above 2%. Re-run those at 10,000 plays (seed 12): **fits** if within 2.0 bars.

**If any fit:** take ten, evenly spaced, and run the gate once, the sacks, and a new page. **If none fit:** stop, keep the old settings, and report the nearest and which numbers it misses. Do not loosen a bar.

| | Bet | Odds | Middle | 80% |
|---|---|---|---|---|
| I1879 | At least one of the 400 settings fits all seven under 1.6 | 35% | 0 settings | 0 to 10 |
