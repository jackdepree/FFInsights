# The link grid: method, written before any link is measured

2026-12-25, to [`../LINK_RULES.md`](../LINK_RULES.md). Changes after this commit are listed at the bottom with their date and reason.

## Files, in the order they run
| File | What it does | Writes |
|---|---|---|
| `link_spec.py` | stats, overlap marks, the CEO's links, the split. No football value | `stats.csv`, `families.csv`, `links_planned.csv` |
| `link_build.py` | per player-game counts, 2006-2024 (grid_model's `tables.py` plus four counts) | `_cache/` (git-ignored) |
| `link_core.py` | season rates and the link arithmetic | |
| `link_inputs.py` | what a model may know about a link | `inputs.csv` |
| `link_checks.py` | planted and shuffled checks | `checks_*.csv` |
| `link_measure.py` | **the only program that measures links** | `links_open.csv`, `sealed/` |
| `link_models.py`, `link_tune.py`, `link_freeze.py` | rivals, models, tuning, frozen forecasts | `tuning.csv`, `chosen.json`, `forecasts.parquet` |

Needs `PYTHONPATH=pcf/src` and `PCF_DATA_DIR`. 2025 is never read (`tables.py` reads seasons 2006-2024 and asserts it).

## Stats
The rules say "the 222" of `grid_model/stats.csv`; with teams, K and P left out, **152** have one of the eight positions (QB, RB, WR, TE, OL, DL, LB, DB). Definitions, floors and source gaps are grid_model's.

A player-season's rate is its sum of numerators over its sum of denominators, over the games he was rostered at that position, kept when the denominator reaches the floor.

## A link
- **Pairs of seasons:** the same player at the same position in s and s+1, both inside the era: s = 2016-2023 (main), 2006-2014 (check). The pair 2015-2016 belongs to neither. A player with several pairs counts once per pair.
- **In a link's sample:** A and B at their floors in s, B at its floor in s+1. **60+ pairs**, else not measured.
- **Centring:** A(s), B(s) and B(s+1) each lose the season's average **within that link's own sample**.
- **Value:** the partial correlation of A(s) with B(s+1), B(s) held: `(r_xy - r_xz r_zy) / sqrt((1 - r_xz^2)(1 - r_zy^2))`.
- **Not measured** when r_xz squared is above 0.98 (A is B's twin, the partial means nothing).
- **Noise:** 200 draws of whole players over the position, all of a player's pairs together; a link needs a number in 150 of them. Weight `1 / (se^2 + 0.05^2)`.
- **Check era:** every grid link whose two sources start by 2013 (pbp, ff_opportunity, snaps), 60+ pairs in 2006-2015. Sealed.

## Left out of every score
- **Same family** (grid_model's families).
- **Overlap**, marked in `links_planned.csv` by this rule (`link_spec.overlaps`): the two stats share a numerator column, or both are **tallies** (counts, or sums of yards, points, EPA or value over plays) and the plays one counts are part of the plays the other counts (a catch is a target; a sack is a tackle for loss, a tackle, a QB hit and a dropback; a completion is an attempt).
  - **Traits** describe how a play was run (depth, time, cushion, separation, distance, expected catch probability). They overlap only with a stat on the same numerator column.
  - Snaps and dropbacks-on-the-field are time on the field, not something done: they overlap only with each other.
- Both are also **left out of training and tuning**: they are a different mechanism from the one being learned. Their values are measured (open or sealed by their families) and shown apart.

## The CEO's three links
The grid has no "receptions per pass play" or "other tackles" stat, so each claim gets its own two stats (`link_spec.CEO_STATS`), defined as in [`player-or-team/RULES_H347_H350.md`](../../../player-or-team/RULES_H347_H350.md), and measured the grid's way (partial correlation, per position, this file's centring). They are not the other session's numbers and aren't a verdict on the hunches.

| Claim | A | B | Positions | Years | Who |
|---|---|---|---|---|---|
| H348 | other tackles per defensive snap (scrimmage tackles on plays with no sack or tackle-for-loss credit for him) | sacks (half = 0.5) plus other tackles for loss, per defensive snap | DL, LB | 2018-2024 | 150+ pass-play snaps each season; a linebacker must have mostly rushed in s (pressures / (pressures + targets in coverage) over 0.5) |
| H349 | target share | receptions per dropback he was on the field for | WR, TE | 2016-2024 | 200+ dropbacks on the field in each season, no target floor |
| H350 | QB hits (sacks included) per pass-play snap | sacks per pass-play snap | DL, LB | 2018-2024 | as H348 |

A player counts here on all his games at the position, not only his main team's. Six links in all.

**Near-copies** (marked `copy`, never trained or tuned on, sealed, in no score): `link_spec.COPIES`. In short, tackle volume to sacks or tackles for loss (DL, LB, DB); target volume to catch volume (WR, TE, RB); QB hits or pressures to sacks (DL, LB, DB), and the quarterback's QB-hit rate to sack rate.

## The split
The 30 families present at the eight positions, 15 train, 6 tune, 9 final by count, seed 2026: 20,000 random assignments, keeping the one whose **planned** scored links are closest to the expected shares within each position and overall (`families.csv`). No value was used.

- final: both ends final. half-new: one end final. train: both ends train. tune: the rest.

Planned scored links: train 3,108, tune 3,138, final 854, half-new 5,520. OL has 12, all half-new.

## What a model may know about a link (`inputs.csv`)
- Both spellings (count, event, per, source, choices, sign) and the position.
- How each stat repeats at that position, 2016-2024: **within** a season (odd against even weeks) and **next** season, 50+ player-seasons, season-centred. Blank if fewer.
- **r_ab:** how A and B go together this season, over the link's own sample.
- **n:** the link's pairs.

`link_inputs.py` uses next season's table only to see **who has a value**, never the value. B's own repeat necessarily uses B's next season; no quantity uses A with a later B.

## Rivals
1. **No link:** zero.
2. **Average:** the weighted mean of the training links at that position.
3. **Smart:** weighted least squares on the two repeats, r_ab and r_ab times each. Four versions are fit: next-season repeats only, or both kinds; one intercept, or one per position. **The one with the lowest tune error is the rival** (the strongest reading of the rule, chosen before the final part exists). The plainest version (next only, one intercept) is also frozen as `smart_literal`. A missing repeat takes the training mean.

## Models
All start from the rival smart rule's terms; the spellings come in as one-hot parts of A and of B.
1. **ridge:** the smart rule's terms (not penalised) plus both spellings, position and log n (penalised).
2. **lowrank:** ridge plus a rank-k product of A's parts and B's parts, fit in turns.
3. **trees:** boosted trees on the smart rule's errors (scikit-learn's histogram boosting).
4. **network:** two layers on the smart rule's errors, 5 seeds averaged.

**Choosing.** Fit on train links, each model's settings by weighted squared error on tune links. ridge is the start; a bigger model replaces the current choice only if its gain on tune is clear of zero (95%, 2,000 draws of families, a link's weight being the product of its two families' draws). Only the chosen one counts.

**Frozen** (refit on train + tune): for every sealed link, every rival and model; 19 copies of each model with whole spellings dealt to other stats (inputs kept); and the chosen model and smart rule refit on 10% and 30% of the links (five random draws each), for the computing question.

## The verdict (step 6, not run here)
On final links that are not excluded and not near-copies: the chosen model's weighted squared error less each rival's (zero, average, smart), families drawn at both ends, 2,000 times, 95% interval; all three clear in the model's favour, and none of the 19 copies gains as much over the smart rule. Half-new the same way, apart. Noise floor: `sum w se^2 / sum w`.

## Which links are real
Open links that are not excluded: two-sided p from r / se (normal), Benjamini-Hochberg at 10%.
