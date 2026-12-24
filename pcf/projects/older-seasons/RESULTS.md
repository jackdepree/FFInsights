# Results: the older seasons (2013-2015)

**Date:** 2026-12-24 · **Plan:** [PLAN.md](PLAN.md) · **Method (committed before any fill or score):** [METHOD.md](METHOD.md) · Tests **H325** (the CEO) and **I1133** (Claude). No forecast was tested.

## In short

**The on-field model can guess who was on the field in 2013-2015 about as well as it does for later seasons, but most of the patterns we'd want from those guesses don't survive the guessing.**

- **The fill is good.** Practising on 2016-2018 (trained only on 2019-2024), it names 87.8% of an offense's 11 and 81.1% of a defense's. The shipped forward map gets 87.4% and 80.9%, the snap share alone 85.1% and 77.3%.
- **It works about as well in 2013-2015.** A hidden named player is put back on 75.3% of the time in 2013-2015 against 74.8% in 2016-2018 (offense), and 74.1% against 74.0% (defense).
- **Two of six patterns survive filling:** rotation by drive, and snaps by score. Personnel by team, who plays together, who comes off after a big gain and on/off numbers don't.
- **Those two look the same in 2013-2015 as in 2016-2018. But that is weak evidence:** when we planted a real change, only 45% to 76% of it came through. None of them reaches the bar set beforehand (80%), so **no pattern is cleared for use in 2013-2015.**

| Step | Pass rule | Result |
|---|---|---|
| 1. Practice on 2016-2018 | within 2 points of the forward map and above snap share, each side | **Pass**, both sides |
| 2. Hidden player | 2013-15 within 2 points of 2016-18, each side | **Pass**, both sides |
| 3. Which patterns survive | r ≥ 0.80 and size within 10% | **2 of 6 kept** (both sides of each) |
| 4. 2013-15 beside 2016-18 | size within 10%, repeat within 0.10 | **All 4 kept pattern-sides look the same** |
| 4. Planted change (sets "usable") | recovery 0.8-1.2 | **None survives:** 3 partly, 1 lost |

## The field check ([explore/field_check.txt](explore/field_check.txt))

Every play-by-play field, named role, position, coach and snap count the model uses is there in 2013-2015 at the same rate as 2016-2018. Two things can't be had:
- **The answer key** (none before 2016).
- **Habits from the answer key.** Team habits can't run for a filled season, so they are zero everywhere. Player and pair habits can only come from 2019-2024, and reach 23%, 31% and 42% of part-time cells in 2013, 2014 and 2015 (55%, 70% and 87% in 2016-2018).

So the model did not run exactly as shipped. **H** (player and pair habits, no team habits) is the primary version; **N** (no habits at all) runs beside it. Both passed steps 1 and 2 and kept the same patterns.

## Step 1: practice on 2016-2018 ([explore/step1.txt](explore/step1.txt))

Share of each play's true 11 named, snap-matched lineup. 95% intervals resample games.

| | Offense | Defense |
|---|---|---|
| Backward fill H, 2016-18 | **87.80** | **81.08** |
| Backward fill N, 2016-18 | 87.20 | 80.06 |
| Forward map, 2019-24 | 87.37 | 80.89 |
| Snap share alone, 2016-18 | 85.05 | 77.34 |
| H minus forward | +0.43 (+0.21 to +0.66) | +0.19 (−0.04 to +0.43) |
| H minus snap share | +2.74 (+2.62 to +2.86) | +3.74 (+3.63 to +3.85) |

By season (H, offense / defense): 2016 87.8 / 80.7, 2017 87.5 / 80.8, 2018 88.1 / 81.7.

Open spots right (places not already fixed by a name or an every-snap player), backward H / forward:

| Offense | | Defense | |
|---|---|---|---|
| QB | 94.9 / 93.9 | DB | 81.4 / 80.9 |
| OL | 78.1 / 79.7 | LB | 71.4 / 71.9 |
| WR | 74.8 / 73.5 | DL | 63.6 / 62.3 |
| TE | 66.8 / 66.5 | | |
| RB | 60.1 / 64.3 | | |

Running backs are the one group clearly worse backward.

## Step 2: the hidden player ([explore/step2.txt](explore/step2.txt))

One named, part-time player hidden on 30% of eligible play-sides in each season; the share the lineup still puts on.

| | 2013-15 | 2016-18 | Gap |
|---|---|---|---|
| Offense, H | 75.27 | 74.83 | +0.44 (−0.44 to +1.36) |
| Defense, H | 74.05 | 74.01 | +0.04 (−0.95 to +0.99) |
| Offense, N | 74.92 | 73.99 | +0.94 (+0.04 to +1.91) |
| Defense, N | 73.42 | 72.38 | +1.05 (+0.08 to +1.97) |
| Offense, snap share | 62.07 | 62.04 | +0.03 |
| Defense, snap share | 68.98 | 67.94 | +1.04 |

By position, H, 2013-15 / 2016-18: QB 98.4 / 97.2, RB 69.9 / 69.5, WR 80.1 / 79.7, TE 71.8 / 69.9, OL 73.5 / 67.4 (only 170 and 141 cases), DB 82.0 / 81.4, DL 66.0 / 66.1, LB 72.8 / 73.4.

## Step 3: which patterns survive ([explore/step3.txt](explore/step3.txt))

2016-2018, filled (H) against true. "Size" is the filled spread across units over the true spread; for levels, the league mean ratio too.

| Pattern | Side | r | Spread | Mean | Verdict | Snap count alone |
|---|---|---|---|---|---|---|
| Personnel by team | Off | 0.80 | 1.17 | 0.92 | drop (size) | drop |
| | Def | 0.82 | 1.13 | 1.05 | drop (size) | drop |
| Who plays together | Off | 0.61 | 0.80 | | drop | drop |
| | Def | 0.37 | 0.69 | | drop | drop |
| Off after a big gain | Off | 0.22 | 0.40 | 0.25 | drop | drop |
| | Def | 0.33 | 0.57 | 0.80 | drop | drop |
| **Rotation by drive** | Off | 0.94 | 1.00 | 1.03 | **keep** | drop (mean 1.14) |
| | Def | 0.93 | 0.97 | 1.08 | **keep** | drop (mean 1.17) |
| **Snaps by score** | Off | 0.95 | 0.96 | | **keep** | **already gives it** |
| | Def | 0.93 | 0.96 | | **keep** | drop (spread 0.87) |
| On/off numbers | Off | 0.55 | 1.31 | | drop | drop |
| | Def | 0.53 | 1.20 | | drop | drop |

- Personnel by team is a near miss: it follows the right teams (r 0.80-0.82) but stretches the gaps between them by 13% to 17%. The rule stands as written.
- Who comes off after a big gain: the snap count alone does better than the model here (r 0.59 and 0.54), and still fails.

## Step 4: 2013-2015 ([explore/plant.txt](explore/plant.txt), [explore/step4.txt](explore/step4.txt))

**The planted change** (swap players in the true 2016-2018 lineups, move the snap counts, refill; the model never sees the change):

| Pattern-side | Share of the change that came through | Placebo | Reading |
|---|---|---|---|
| Rotation by drive, offense | 0.76 (0.66 to 0.86) | +0.03 | partly |
| Rotation by drive, defense | 0.62 (0.52 to 0.72) | 0.00 | partly |
| Snaps by score, defense | 0.60 (0.57 to 0.62) | 0.00 | partly |
| Snaps by score, offense | 0.45 (0.43 to 0.47) | 0.00 | lost |

**2013-2015 filled beside 2016-2018 filled** (both filled the same way; H, N agrees on every line):

| Pattern-side | Mean, 13-15 / 16-18 | Spread | Repeats season to season |
|---|---|---|---|
| Rotation by drive, offense | 0.629 / 0.634 | 0.272 / 0.268 | 0.70 / 0.66 |
| Rotation by drive, defense | 0.732 / 0.733 | 0.246 / 0.248 | 0.64 / 0.64 |
| Snaps by score, offense | −0.007 / −0.009 | 0.187 / 0.179 | 0.17 / 0.13 |
| Snaps by score, defense | −0.003 / −0.001 | 0.167 / 0.166 | 0.12 / 0.15 |

The true league barely moved between 2016-18 and 2019-21 on these four (rotation means within 0.004; spreads within 0.008), so there was little drift to find.

**Consistency of the two measures** (true lineups, 2016-18 / 2019-21): rotation by drive repeats season to season at 0.63-0.70, so it is a trait. Snaps by score repeats at 0.11-0.26, so it is mostly noise, filled or not.

## Proposed verdicts (only the CEO closes H325)

**H325, "the seasons before 2016 hold up like the ones after" (CEO 60%):**
- **Real? Unclear.** Where we can check, 2013-2015 hold up: the map is about as accurate (step 2), and rotation by drive and snaps by score look the same. But the patterns the CEO named (who plays together, who comes off after a big gain) don't survive filling even in seasons where we know the answer, so filled data can't say whether they held. And the two that do survive would hide a good part of a real change.
- **Pays? Not tested.** No forecast was run: filled seasons come from a model that saw later seasons.
- **Claude's side bets (2026-12-23):** accuracy within 2 points (65%): held, on the hidden-player stand-in. Team-level patterns come through (60%): failed; personnel and who subs together both drop. Player on/off numbers come through (15%): they didn't. Improves a forecast (12%): not tested.

**I1133, Claude's three-step test:**
| Bet | Odds | Outcome |
|---|---|---|
| (1) within 2 points of the forward map | 75% | **held** (above it on both sides) |
| (2) within 2 points on the hidden player | 65% | **held** |
| (3) 1 to 3 of about 6 patterns survive | 80% for 0 to 4 | **held** (2) |

## What the filled seasons may and may not be used for

**May:**
- As a description of who was likely on a given 2013-2015 play, labelled as a guess, with about the error above.
- Rotation by drive and snaps by score, to *describe* a 2013-2015 player, only if labelled "not cleared": they match the truth well in practice seasons, but a change from a player's usual habit is damped by a quarter to a half.

**May not:**
- **Never to train a forecast scored on 2016 or later.** The filler learned from 2019-2024, so this is look-ahead.
- Personnel by team, pairs, after-big-gain or on/off numbers from filled plays.
- As evidence that a habit was the same before 2016.
- Anything by rule of the plan's "usable": no pattern met all three conditions.
- Seasons before 2013: no snap counts.

## The case against

1. **"Looks the same" is partly built in.** The filler puts 2019-2024 habits into every season it fills. At 45% to 76% recovery, a real 15% difference in 2013-2015 would show up as roughly 7% to 11%, and could pass as "same".
2. **Step 1 is not a level contest.** The backward fill trains on six seasons, the shipped forward map on three. The 0.2 to 0.4 point edge should be read as "no worse", not as better. N, without habits, is 0.8 points behind on defense.
3. **The hidden player is the easy kind.** Only named players can be hidden, and they're near the ball. It says little about linemen or a corner who was never thrown at.
4. **The planted change is a hard one:** a habit the model has never seen, imposed by swaps. Real differences between eras might be gentler or easier to see.
5. **The size rule was Claude's reading** of "no more than 10% off" (spread for signed numbers; spread and mean for levels). Personnel by team fails by 3 to 7 points of spread and would pass a mean-only reading.

## Unverified
- Nothing about 2013-2015 is checked against a true lineup: none exists.
- The backward fill with three training seasons instead of six.
- Whether another design (team habits borrowed some other way) would save personnel by team or who plays together.
- Patterns by position in steps 3 and 4: they are reported by side only.
- The planted changes were run with H only.
- The practice seasons were picked knowing the model's earlier record on them (the seen-before notes in H325).

## Proposed rows (not written to the shared files)

**HUNCHES.md, H325 status:** "Proposed: real? unclear; pays? not tested. Fill as accurate in 2013-15 as in 2016-18 (hidden player 75.3/74.8 off, 74.1/74.0 def); 2 of 6 patterns survive filling; neither recovers a planted change in full (0.45-0.76)."

**IDEAS.md, I1133:** graduated: all three bets held (older-seasons RESULTS.md).

**FINDINGS.md:**

| # | Finding | Level | Size | Status |
|---|---|---|---|---|
| F1075 | The on-field model run backwards fills 2016-2018 about as well as it maps later seasons forward | play | of 11: 87.8 / 81.1 (off/def) against 87.4 / 80.9 | held |
| F1076 | It finds a hidden named player in 2013-2015 as often as in 2016-2018 | player-play | gaps +0.4 and 0.0 points | held, named players only |
| F1077 | From filled lineups, rotation by drive and snaps by score match the truth (r 0.93-0.95, size within 8%); personnel by team, pairs, after-big-gain and on/off numbers don't | player and team season | r 0.22-0.82 for the four that fail | held |
| F1078 | Filled lineups damp a new habit: 45% to 76% of a planted change comes through, so filled seasons can't show that nothing changed | player-season | recovery 0.45-0.76 | held |

**CONSISTENCY.md:** rotation by drive (share of a team's drives a part-timer appears on): season to season 0.63-0.70, trait. Snaps by score (share leading by 8+ minus trailing by 8+): 0.11-0.26, mostly noise.

## Running it again

Scripts are in [explore/](explore/); filled plays stay in the gitignored `pcf/data/older-seasons/`. `bash reproduce.sh <python>` rebuilds everything from the raw tables in a second folder and compares. Seed 2026.

**Second run:** done 2026-12-24, from the raw tables into a second folder: the outputs of steps 1 to 4 (step1.txt, step2.txt, step3.txt, plant.txt, step4.txt) match line for line, and the three result json files are unchanged.
