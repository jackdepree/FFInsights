# play-caller build: bets and rules, written before any scored run

**Date:** 2026-12-31. Nothing here was chosen after seeing a score on the real men. What had been seen when this was written: the scored plays (identical to the exploration's), the row counts below, and a 4-draw timing run of the gate **with fake men only**.

## Odds (the brief's, unchanged)

| Test | Claude's odds | Middle and 80% range |
|---|---|---|
| R1 beats R0, defense | 50% | +0.8% of squared error (-1% to +3%) |
| R1 beats R0, offense | 35% | +0.4% (-1.0% to +2%) |
| R2 beats R1 | 20% | +0.2% (-0.5% to +1%) |
| R3's forecast beats R2's | 15% | +0.1% (-0.5% to +0.6%) |
| I892, DC card against the team key | 55% | +1.6% after a DC change (-1% to +5%), +0.4% on all (-0.5% to +1.5%) |
| I893, share lower under offensive head coaches | 55% sign holds | 0.10 of share (-0.10 to +0.30) |
| I894, offense carries less through a new head coach than a new OC | 70% sign holds | gap in r +0.15 (0.00 to +0.30) |
| Yardstick read of the I892 forecast (report only) | 15% clears | +0.0% (-0.2% to +0.4%) |

## Pass rules, as the claims are worded

- **R1 (by side):** gain over R0 with a 90% interval above zero (teams resampled 1,000 times, test seasons 2019-2024), **and** above the best of 19 shuffled copies, **and** no reversal on the earlier seasons, **and** the planted gate passes. A side failing the first ships R0.
- **R2:** gain over R1 with the interval above zero, above the best of 19 shuffled modifiers, no reversal, and the planted per-unit difference recovered. A tie ships R1.
- **R3:** its forecast beats R2's with the interval above zero and no reversal. Otherwise it doesn't ship the habit share; it still runs for "who calls".
- **The ladder:** the highest passing rung ships, never above a rung that failed below it.
- **I892** (claim: the DC-keyed card beats keyed to the team **or** head coach): both gains on all unit-seasons with intervals above zero. The after-a-DC-change subset is reported beside it.
- **I893:** sign holds if R2's walk-forward share is lower under past-jobs offensive head coaches than defensive ones; the interval of the difference is reported.
- **I894:** r(new OC, same head coach) minus r(new head coach), averaged over pass rate over expected and readability, above zero; interval reported.
- **Labels:** the brief's label rules. **The brief contradicts itself on a side that only ties R0** (the R1 row says "no signal", the label section says "weak"); the build chat settled it on 2026-12-31, before any real score: **"weak"** if the gate passed and the share's 80% interval sits outside the fake-men band. A side whose R1 is worse than R0 (interval wholly below zero) isn't a tie: "no signal". Such a side still ships R0 as its forecast and its share is never a forecast input. "Weak" never counts as passing the primary, which needs a gain above zero. The stricter "no signal" reading is shown beside it wherever the two differ. (This file first said the stricter one applied.)

## How the loose words are made exact

- **Walk-forward rows:** both men's histories from earlier seasons only, weights and repeats from earlier seasons only, at least 10 earlier unit-seasons to fit. Testable walk rows on 2019-2024: **offense 31, defense 43** (2012-2018: 27 and 66). The brief's 204 and 221 are for histories from all seasons, which only the description uses.
- **The description (shares):** all seasons' histories and one fit over all testable unit-seasons (decision 0102 call 3): 214 offensive, 237 defensive. It attributes finished seasons; it is never a forecast input. The head coach's history also uses 1999-2005 (the brief: history start 1999).
- **R0** has one slope on the shrunk own last season; R1 adds the two histories, weights in [0, 2], pooled over a side's measures, a unit-season counting once.
- **R2's ridge penalty** is chosen on training seasons forecast from those before them, from {1, 3, 10, 30, 100, 1e6 (= R1)}.
- **R3's forecast** can't use the season's own calls: a pair's chance comes from its earlier seasons together at the team, else the side's share fit on earlier seasons.
- **The fake-men band:** the 10th to 90th percentile of the side share over 200 draws with fake men, draws with an undefined share left out. **The gate's recovered share** is the mean over 40 draws; R3's is its class share.
- **"About its size"** for the planted per-unit difference (0.8 against 0.3, so 0.5): the mean recovered difference within 0.20 (offense) or 0.30 (defense), with the right sign in at least 90% of 20 draws.
- **Intervals:** 90% for gains (docs/VALIDATION.md), 80% for shares (the brief).

## The power check

Run 2026-12-31 on fake men only, before any real man was scored (`gate.json`).

**The gate.** R1 passes on both sides. R2 and R3 fail on both sides, each on the planted per-unit difference (planted 0.50; R2 recovered 0.08 on offense and -0.01 on defense, R3 0.29 and 0.06). So R2 and R3 can't ship a share, and "who calls" (R3) is "no signal" on both sides whatever its number. The mid-season detector passes (28 cuts; a planted shift found in 100% of draws, nothing in 5%).

**The fake-men band** (10th to 90th percentile; draws with an undefined share, both weights under 0.05, are left out, as the brief's definition implies):

| Side, rung | Band | Draws undefined |
|---|---|---|
| Offense R1 | 0.00 to 1.00 | 62% |
| Offense R2 | 0.00 to 0.99 | 41% |
| Offense R3 | 0.52 to 0.63 | 0% |
| Defense R1 | 0.00 to 1.00 | 33% |
| Defense R2 | 0.03 to 1.00 | 23% |
| Defense R3 | 0.43 to 0.66 | 0% |

**What this does to the labels and the primary, said before scoring.** Fake men give weights near zero, and a ratio of two near-zero weights can be anything, so R1's band covers the whole scale. Every share's interval overlaps it. **R1 and R2 can't earn "strong" or "weak" whatever the data say**, so the label part of the primary can't be seen for them; a "no signal" there is not a failure of the football claim. The primary still doesn't pass. The forecast part is testable without the share: R1 against R0 on defense, the 19 shuffled copies and the earlier seasons. I892 stands by itself. The rule stays as written; the R3 band is shown beside it.

**Can the forecast test see the expected effect? No.** A habit of strength s adds s times a fake man's history to the real calls (40 draws each).

| Planted strength | Offense R1 gain | Offense found | Defense R1 gain | Defense found |
|---|---|---|---|---|
| 0 | -0.1% | 2% | -1.0% | 2% |
| 0.1 | +0.1% | 5% | -1.4% | 8% |
| 0.2 | +0.2% | 10% | +0.0% | 2% |
| 0.3 | +1.6% | 28% | +1.0% | 2% |
| 0.45 | +3.8% | 50% | +1.3% | 18% |
| 0.7 | +8.2% | 85% | +5.0% | 35% |
| 1.0 | +13.2% | 90% | +9.8% | 57% |

"Found" is the share of draws with the 90% interval above zero (beating the copies changes it by at most 2 points). At the brief's expected sizes (offense +0.4%, defense +0.8%) the test finds the effect about 1 time in 10 on offense and 1 in 40 on defense. **A tie here means "can't tell", not "no".** The I892 card against the team key: a planted 0.2 (gain +0.2%) is found in 8% of draws, 0.4 (gain +4.8%) in 30%; nothing planted, 0%. The cause is the sample: forecasts that use earlier seasons only leave 31 offensive and 43 defensive test unit-seasons.

## A change to the gate's fake men, made after its first run (no real man scored)

The first gate run (2026-12-31, stopped later by a code crash) failed "nothing planted" for every defensive rung: the slope on the fake coordinator's history was +0.11 against a limit of 0.10. The cause is how the fake man was built. His history was copied as it stood, so it could include seasons at the very team it was handed to, and a real man's history "elsewhere" never does. The fake man's history is now worked out for the receiving team, leaving that team's seasons out. On a fake-men diagnostic (200 draws, no real man) the defense's slope went from 0.103 to 0.052 (offense 0.006 to 0.002). The limits are unchanged. The 19 shuffled copies stay as the brief words them (a plain permutation), which can only make them harder to beat.
