# The older seasons: method

Written 2026-12-24, after the field check and before any fill or score. The plan and its pass rules are in [PLAN.md](PLAN.md); this file only fixes what the plan leaves open.

## Step 0: the field check ([explore/field_check.txt](explore/field_check.txt))

| Input the shipped design uses | 2013-2015 beside 2016-2018 |
|---|---|
| Play-by-play situation (down, distance, field, clock, score, shotgun, no-huddle, pass, drive, order) | Present, 99.5-100% filled in every season |
| Named players (all 28 roles) | All present. Named per 100 plays match (tacklers 83-85 in all six seasons) |
| Snap counts | Every game. Each side's snaps add to 11.0 of its most-used player; 0.1% of named players lack a row |
| Positions, head coach | Complete |
| `xpass` (for the on/off pattern) | 99.6-99.8% |
| **The answer key** (who was on) | **None before 2016** |
| **Player and pair habits** (from the answer key of other seasons) | Partial. A backward fill can only take them from 2019-2024. Share of part-time cells whose player has any: **2013 23%, 2014 31%, 2015 42%, 2016 55%, 2017 70%, 2018 87%** |
| **Team habits** (last season's answer key, same coach) | **Can't run:** the season before a filled season has no key, or its key is the one being hidden |

Depth charts and the injury report are in the brief but not in the shipped model, so they aren't checked.

So the shipped design can't run exactly as shipped. Two versions are fitted and filled, the same way on both sets of seasons:
- **H (habits), the primary:** player, stay/return and pair habits from the 2019-2024 answer keys. Team habits are zero everywhere (they added 0.03%, participation-live#R9).
- **N (no habits):** every habit zero in training and filling. It doesn't depend on who survived to 2019.

## The fill
- **Code:** the shipped `grid`, `history`, `model`, `chain` and `score`, called unchanged. The wrapper only chooses which seasons' habits go in (by relabelling their season), and builds its own grids.
- **Training:** part-time cells of 2019-2024, all six seasons pooled (the plan's wording; the shipped walk uses three), seed 2026. A training season's habits come from the other five.
- **Rungs:** `sequence` (the shipped champion) and `share` (the snap share alone).
- **Lineup:** `best`, the snap-matched 11, is primary: it keeps snap counts and substitution (the interface card's advice for snaps by situation). `likeliest` and the chances are reported beside it and decide nothing.
- 2025 and 2026 are never read. Filled plays go to the gitignored `pcf/data/older-seasons/`.

## Step 1: practice on 2016-2018
- **Share of right players:** of each play's true 11, the share the lineup names (`of_11`), on play-sides whose true lineup has 11. Also reported: the open spots right (`open_right`) and the log loss.
- **The forward map:** the shipped walk-forward `sequence` lineup on 2019-2024, read from its cached scored cells, pooled. Also by season.
- **Pass (offense and defense apart):** H's `of_11` on 2016-2018 is at least the forward map's minus 2.0 points, and above the snap share's on 2016-2018. N is reported beside it.
- **Intervals:** 1,000 resamples of games, seed 2026.

## Step 2: the hidden player
- **Who can be hidden:** a named player who isn't an every-snap player.
- **How:** in each season, a random tenth of play-sides that have one, one player each, drawn with a fixed seed. His `named` mark is removed before the features are built, so the competition and pair inputs don't see it either. Three disjoint tenths are run per season, so 30% of eligible play-sides are tested.
- **Measure:** the share of hidden players the `best` lineup still puts on. Also reported: `likeliest`, the mean chance, and the snap share's lineup.
- **Pass (offense and defense apart):** H's share on 2013-2015 and on 2016-2018 differ by 2.0 points or less, either way. By position, and N, are reported.
- **Intervals:** resamples of games.

## Step 3: which patterns survive (2016-2018)
Filled and true are both read from the play-sides whose true lineup has 11. Six patterns, each on offense and defense, one deciding number each.

| # | Pattern | Unit | Number | Kind |
|---|---|---|---|---|
| P1 | Personnel by team | team-season | offense: share of plays with 1 back, 1 tight end, 3 receivers. Defense: share with 5 or more defensive backs | level |
| P2 | Who plays together | pair of part-time teammates in a season, 200+ plays with both in the game | correlation of their being on, within games (pooled covariance over pooled variance) | signed |
| P3 | Who comes off after a big gain | team-season | offense: of the runner or receiver on a 20+ yard play, the share off on the next snap of the drive. Defense: of the players on for a 20+ yard play allowed, the share off on the next snap of the drive | level |
| P4 | Rotation by drive | part-time player-season, 100+ plays | share of his team's drives (3+ snaps, in games he played) in which he's on at least once | level |
| P5 | Snaps by score | player-season, 50+ plays each way | his share of snaps when his team leads by 8+ minus when it trails by 8+ | signed |
| P6 | On/off numbers | player-season, 50+ plays on and 50+ off in both truth and fill | team pass rate over expected (`pass` - `xpass`) with him on minus off | signed |

- **Keep** (per pattern and side) needs both:
  - **correlation** of filled with true across units of 0.80 or better;
  - **size** within 10%: for a signed number, the spread (SD) across units, filled over true, in 0.90-1.10; for a level, the spread **and** the league mean both in 0.90-1.10. This reading is mine; both ratios are printed, so another can be applied.
- **Snap count only:** the same numbers from the `share` lineup. A pattern it also passes is marked "the snap count already gives it".
- A pattern counts as kept (for I1133's "1 to 3 of about 6") if either side passes.
- **Intervals:** resamples of team-seasons, carrying all their units.
- Judged on H. N is printed beside it.

## Step 4: 2013-2015 (only if steps 1 and 2 pass; only kept pattern-sides)
**The planted change first.** In 2016-2018's true lineups a habit is altered by swapping players who aren't named on the play, snap counts are moved to match, and the season is refilled with the same model (which never sees the change).

| # | The planted habit |
|---|---|
| P1 | In a random half of team-seasons, a quarter of the 1-back-1-TE-3-WR plays swap a receiver for a second tight end (defense: a quarter of 4-DB plays swap a linebacker for a defensive back) |
| P2 | The team-season's two most-used part-timers (offense: WR/TE/RB; defense: DL/LB/DB) are pushed together: half of the plays with one on and the other off are made both-on |
| P3 | On half of the snaps after a 20+ gain, the player in question goes off for a teammate in his position group |
| P4 | The two most-used part-time backs (defense: linemen) alternate drives |
| P5 | When leading by 8+, the most-used part-time back (lineman) is swapped for the second |
| P6 | The most-used part-time receiver (defensive back) comes on for 30% of the pass plays he missed and off for 30% of the runs he was on |

- **Recovery** = change in the filled number / change in the true number, on the units changed. 0.8-1.2 survives; 0.5-0.8 partly; below 0.5 lost.
- **Placebo:** the same count of swaps on random plays between random teammates of a group. It must move the number by less than a quarter of the planted change.
- **The comparison:** 2013-2015 filled against 2016-2018 filled, same model and same play-sides rule (all of them). Per kept pattern-side: size ratios as in step 3, and the season-to-season repeat of the same units within each block. **"Looks the same"** needs size within 10% and the repeat within 0.10, **under both H and N**; if only one, it's "unclear: it depends on the habits". A change also has to be read beside the league's own drift (printed: true 2016-2018 against true 2019-2021).
- A pattern is **usable in 2013-2015** only if it was kept, its planted change survives, and it looks the same.

## What would not count
No forecast is tested. No threshold, pattern or size reading is changed after a number is seen; anything added later is labelled as added.
