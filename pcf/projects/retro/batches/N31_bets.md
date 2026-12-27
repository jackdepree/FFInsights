# N31 bets: written before any check-era value was read (2026-12-27)

**I1221** (Claude, 2026-12-25): the link grid's biggest misses by the simple rule repeat. **45%**; middle +15 points over random links (80% -10 to +40). Odds unchanged.

## What picked and what is unseen
- **Picked on:** link values from seasons 2016-2024 (season pairs 2016→17 to 2023→24). A miss is `(measured link - the rule's frozen forecast) / standard error`. The forecasts are the ones frozen at `e19bed35`.
- **Unseen:** the check era, season pairs 2006→07 to 2014→15, sealed since the grid was measured and never read. Snap-count stats start later, so their links cover only 2013-2015. The 2015→16 pair is in neither.
- **Did the fitting use them?** No. `link_inputs.py` reads the main era only (repeats, same-season correlation), `link_models.load` reads `inputs.csv`, `stats.csv` and `links_open.csv` (main era). `Position` rescales each stat over all seasons, which changes no correlation. The only reader of `check_values.parquet` in the repo was the program that wrote it.
- **Unseen seasons, not unseen players:** a veteran of 2015 can also be in 2016.
- **Pool:** sealed links (final and half-new: the rule never trained on them), counted as the grid counts them (no same-family, overlap or near-copy), with a check-era value. 2,879 links.

## Pass rule
A miss **repeats** if, in the check era, the link is off the same frozen forecast on the same side and its 90% interval excludes the forecast.

**Passes** if the share of the 20 that repeat is above the share of random links, with the 90% interval above zero, **both** against links matched on sample size (the 50 nearest in check-era and main-era pairs) and against plain random links. Intervals resample the stat families at both ends of the 20.

Readings, not the rule: 95% intervals, direction only, the link itself (same sign, clear of zero), matching on position too, and how much of each miss is left.

## Power check (made-up check-era values; `n31_i1221_pick.txt`)
| World | Excess over matched random | Passes |
|---|---|---|
| Nothing planted | +2 points | 1% |
| Misses keep 35% of their size | +12 | 19% |
| Misses keep 40% | +20 | 41% |
| Misses keep 50% | +35 | 84% |
| Every miss real as far as main-era noise allows | +63 | 100% |

**What this can't see:** an excess of +15 points, the row's middle, passes only about 1 time in 4. Twenty links are too few for that. A "no" says the misses aren't mostly real, not that none is.

## Seen before the run
The 20 picked links (main-era values) are printed in `n31_i1221_pick.txt`. Many are one story told several ways (snap share or snaps a game → next season's volume, for WR and RB).
