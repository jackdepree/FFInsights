# Experiment C (I1880): does VOE's method find the worth we know is true? (2026-12-30)

## The answer

**Not answered. Both checks failed, so the main leagues were never scored.** The 35% bet (VOE orders linemen by true
worth at 0.5 or better) is **neither won nor lost**.

1. **In this lab a lineman is worth too little to find, and more strength isn't always better.** A center 5 sds above
   average is worth **-0.24 yd a play** (± 0.05): the team runs *worse* with him. The planted man was meant to be the
   easy case, and no method could find him, because he isn't there to find. **This is a fault in the lab.** It wasn't
   traced, and the lab wasn't changed.
2. **The ridge itself works.** Yards added to the planted man's plays by hand, four seasons, 412 linemen:

   | Added per play he is on | 0 | 0.25 | 0.50 | 1.00 | 2.00 |
   |---|---|---|---|---|---|
   | The ridge ranks him | 303rd | 169th | 56th | 3rd | 1st |

   So it takes about **1 yd a play** to pick one lineman out. The lab's linemen differ by about 0.1.
3. **VOE's run defense credit gives equal men different values that repeat.** With every man equal, odd games agree with
   even games at **0.68** across front defenders, and **0.20 within one position**. It takes tackles for loss against
   the rate of the whole position group, times snaps: an end has more chances to make one than a tackle, and a starter
   has more snaps than his backup. Shipped VOE uses the same formula with one DL group for ends and tackles
   (`values.py` `rate_xn`, `by_group`). **Whether real values are bent the same way was not tested.**

**Rough ceiling, a back-of-envelope figure and not a result:** a run's yards spread 6.0; a lineman sees about 340 runs a
season, so his mean is uncertain by ±0.33 yd, against a spread in true worth of about 0.13. Even a perfect method that
knew his team mates exactly would order linemen at only about **0.4** in one season (**0.6** in four). If that holds, 0.5
in one season was out of reach in this lab before any method was tried.

## The checks, against the rules committed before them

| Check | Rule | Got | Verdict |
|---|---|---|---|
| Everyone equal | odd-to-even correlation within 0.10 of 0, every method and group | linemen and backs: all within 0.02. Front: VOE +0.20 within position (0.68 pooled); team average -0.12 (too few leagues to judge) | **Failed** (VOE, front) |
| Planted lineman | the ridge, four seasons, puts him first in 4 of 5 leagues | ranked 303, 233, 197, 105, 348 of about 400 | **Failed** |

The second failure is my design's fault as much as the lab's: I set the planted size in **strength** and never checked
what it was worth in yards. A planted check should be sized in the unit being scored.

## True worth, lab as it is (yards a play on the field; defenders: yards prevented)

One batch of 10,000 plays per point; the noise on a point is about ±0.05 (measured on one point, the center at +5).

| Strength (sd) | -2.5 | -1.25 | 0 | +1.25 | +2.5 |
|---|---|---|---|---|---|
| LT | -0.03 | -0.04 | +0.00 | +0.04 | +0.06 |
| LG | -0.43 | -0.21 | +0.00 | +0.15 | +0.27 |
| C | -0.74 | -0.35 | +0.00 | +0.09 | +0.09 |
| RG | -0.41 | -0.15 | +0.00 | +0.02 | +0.05 |
| RT | -0.26 | -0.14 | +0.00 | +0.14 | +0.23 |
| LE | -0.11 | -0.03 | -0.00 | -0.00 | -0.05 |
| NT | -0.08 | -0.13 | -0.00 | +0.32 | +0.75 |
| DT | -0.01 | -0.07 | -0.00 | +0.21 | +0.46 |
| RE | -0.70 | -0.44 | -0.00 | +0.37 | +0.71 |
| back | -1.27 | -0.56 | +0.00 | +0.48 | +0.70 |

LT and LE are worth about nothing at any strength. Only the back, who has no strength in the lab itself (I gave him
speed and lane judgement, a judgment), is worth much.

## What was and wasn't run
- **Run:** the real league numbers, one batch of true worth, both checks with 5 leagues each, one diagnostic
  (`diag_c.py`, after the failures).
- **Not run:** the 20 scored leagues, the order of the four methods, pairs of linemen on one team, the extra batches of
  true worth, and both kept search settings (stage 2).
- **Simplified against real VOE:** see [`RULES_C.md`](RULES_C.md) (yards in place of EPA; no down or distance).

## I1880
**Closed here as not answerable in this lab as built.** A fair second try needs a lab where a lineman's strength moves
yards in the right direction and by a knowable amount, a planted man sized in yards, and many more seasons than real
data has, or the answer "one season can't" is already given by the ceiling above. The front-defender finding (3) is
worth one check on real data, and doesn't need the lab.

## Files
[`RULES_C.md`](RULES_C.md) · `experiment_c.py` · `league_numbers.py` / `.json` · `c_truth_now_0.json` · `c_equal.json` ·
`c_planted.json` · `diag_c.py` / `.txt`
