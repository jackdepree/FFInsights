# Results: the older seasons, part two

**Date:** 2026-12-24 · **Plan:** [PLAN2.md](PLAN2.md) · **Method, committed before any repeat:** [METHOD2.md](METHOD2.md) · Tests **H341** (the CEO), **I1202** and **I1201** (Claude). An exploration: every verdict here is a proposal.

## In short

**The question:** can the older seasons (2006-2015) tell us as much about a player as the newer ones (2016-2024)? The yardstick is how often a stat follows a player when he changes teams.

**The answer: probably close, but the test can't prove it, so the proposed verdict is unclear.**

- **The stats line up in the same order.** Among 19 stats that need no lineup, the ones that travel with a player after 2016 are mostly the ones that travelled before. Quarterback scrambling, pass rushers' hits and sacks, and receivers' targets and depth travel. Catch rate over expected, yards over expected for backs and touchdown rate don't, in either era.
- **Stat by stat, mostly "can't tell".** Only 1 of 19 is clearly different (how often a QB gets hit: it didn't travel before 2016 and does since), 4 clearly match (all defense), and 14 could go either way. Too few players change teams, especially quarterbacks (24 movers in the old era).
- **The older era leans a little lower.** 13 of 19 stats travel somewhat less before 2016, on average by 0.08 on a 0-to-1 scale. No single one of those, bar QB hits, is clear.
- **Guessed lineups value players much like true ones** where we can check (2016-2018): 0.88 agreement. But counting each player's snaps alone gets 0.87, so the guessing adds very little.
- **But lineup-based value barely travels in any era,** true lineups included (about 0.1), and one of my own safety checks failed: with about 120 movers, three seasons can't show a real effect even when we plant one.

## Part A: stats that need no lineup (I1202)

Movers' r is how closely a mover's number one season matches his number the next, after he changes teams (0 none, 1 perfect). "Kept" is movers' r over stayers' r. Full output with stayers and intervals: [explore2/part_a.txt](explore2/part_a.txt).

| Stat | From | Movers' r, old | Movers' r, new | Old − new (90%) | Label | Movers, old / new | Kept, old / new |
|---|---|---|---|---|---|---|---|
| Scramble rate (QB) | 2006 | +0.84 | +0.81 | +0.03 (−0.10 to +0.21) | can't tell | 24 / 33 | 0.97 / 1.04 |
| QB hits made (pass rusher) | 2006 | +0.62 | +0.66 | −0.05 (−0.14 to +0.04) | **match** | 367 / 489 | 0.86 / 0.89 |
| Target share | 2009 | +0.48 | +0.60 | −0.12 (−0.31 to +0.05) | can't tell | 120 / 184 | 0.75 / 0.83 |
| Depth of target, receiver | 2009 | +0.42 | +0.57 | −0.15 (−0.31 to +0.02) | can't tell | 120 / 184 | 0.66 / 0.83 |
| Sacks a game | 2006 | +0.53 | +0.55 | −0.02 (−0.13 to +0.07) | **match** | 367 / 489 | 0.84 / 0.88 |
| Targets a game, back | 2009 | +0.43 | +0.52 | −0.09 (−0.35 to +0.14) | can't tell | 48 / 85 | 0.67 / 0.72 |
| QB hits taken | 2006 | −0.01 | +0.51 | −0.52 (−0.93 to −0.19) | **clear difference** | 24 / 33 | −0.02 / 0.77 |
| Yards-after-catch share | 2009 | +0.32 | +0.45 | −0.14 (−0.33 to +0.04) | can't tell | 120 / 184 | 0.58 / 0.77 |
| Passes defended a game | 2006 | +0.44 | +0.40 | +0.04 (−0.06 to +0.14) | **match** | 412 / 472 | 0.95 / 0.86 |
| Tackles for loss a game | 2008 | +0.36 | +0.39 | −0.03 (−0.13 to +0.07) | **match** | 520 / 779 | 0.74 / 0.81 |
| Depth of target, QB | 2006 | +0.16 | +0.38 | −0.23 (−0.64 to +0.26) | can't tell | 24 / 33 | 0.42 / 0.88 |
| Sack rate (QB) | 2006 | +0.25 | +0.30 | −0.05 (−0.41 to +0.34) | can't tell | 24 / 33 | 0.48 / 0.63 |
| Carries stuffed | 2006 | +0.19 | +0.11 | +0.08 (−0.20 to +0.34) | can't tell | 72 / 85 | 0.85 / 0.62 |
| Completion over expected | 2006 | −0.15 | +0.11 | −0.26 (−0.70 to +0.21) | can't tell | 24 / 33 | (stayers too low to mean much) |
| Catch rate over expected | 2009 | +0.10 | +0.09 | +0.00 (−0.19 to +0.20) | can't tell | 120 / 184 | 0.33 / 0.36 |
| Yards over expected a carry | 2006 | −0.05 | +0.06 | −0.11 (−0.35 to +0.14) | can't tell | 72 / 85 | (stayers near 0) |
| Interception rate (luck) | 2006 | −0.14 | −0.02 | −0.12 (−0.64 to +0.48) | can't tell | 24 / 33 | (stayers near 0) |
| TD rate a target (luck) | 2009 | +0.06 | −0.05 | +0.11 (−0.07 to +0.31) | can't tell | 120 / 184 | 0.28 / −0.25 |
| YAC over expected, QB | 2006 | −0.09 | −0.12 | +0.03 (−0.48 to +0.53) | can't tell | 24 / 33 | (negative) |

### Against the rules

| Read | Rule | Result |
|---|---|---|
| (a) stat by stat | no more than 4 of 19 clearly different | 1 of 19. But **14 of 19 are can't tell** (more than half), so **unclear** |
| (b) same ranking | rank r 0.7 or better | **Pass:** 0.86 (0.53 to 0.88); 0.87 without the two luck stats |
| **Part A** | both | **Unclear** |

**Planted checks.** With nothing planted, a stat is called clearly different 10% of the time, as it should be. A planted gap of 0.30 is found 68% of the time on average, but only about 30% for the QB stats other than scrambling (72%). With nothing planted, a stat is called a match 21% of the time: 69% to 96% for the four defender stats, and 0% to 14% for the QB stats. **So for most stats "match" was out of reach from the start** with a ±0.15 band.

**QB hits taken, the one clear difference.** By window, movers' r runs −0.13, −0.07, +0.39, +0.59 (2006-10, 2011-15, 2016-20, 2021-24; 10 to 14 movers each), while stayers' r is similar (0.58 old, 0.66 new). About two false alarms are expected among 19 stats, and hits are charted on 11% of dropbacks before 2013 against 14% from 2015. I don't name a cause.

**Extra looks (not part of the verdict).**
- **QB hits, whose are they?** Since 2016 both sides carry: the QB's hits taken (+0.51) and the rusher's hits made (+0.66). Before 2016 only the rusher's does (+0.62 against −0.01).
- **Depth of target follows the receiver.** Among moved receivers, next season's depth goes with his own last depth (+0.48 old, +0.63 new) and not with the new team's QB's (+0.02 old; −0.17 new, −0.32 to −0.01).

## Part B: value from who was on the field (I1201)

**F747 reproduced exactly** (the original script's output is identical): stayers 0.290, movers 0.101, 586 movers. Everything below fixes the ridge penalty at 3000 for every lineup source; on true lineups that gives stayers 0.310, movers 0.135. Full output: [explore2/part_b.txt](explore2/part_b.txt).

### Step 2, the deciding one: 2016-2018, guessed lineups against true ones

| Lineup used | Agreement with true credit, all | Offense | Defense | Movers' carry (122 movers) | Stayers' carry |
|---|---|---|---|---|---|
| True | 1 | 1 | 1 | +0.089 | +0.322 |
| **Chance of being on** | **+0.883** (0.871 to 0.894) | 0.93 | 0.81 | **+0.090** | +0.370 |
| Likeliest 11 | +0.835 | 0.90 | 0.75 | −0.056 | +0.355 |
| Snap-matched 11 | +0.796 | 0.88 | 0.69 | +0.130 | +0.329 |
| Snap share alone | +0.871 | 0.92 | 0.80 | +0.075 | +0.373 |

By position, chance of being on: QB 0.99, OL 0.97, WR 0.89, DB 0.89, RB 0.88, TE 0.80, LB 0.77, DL 0.69.

**Pass:** 0.883 against 0.80 needed, and movers' carry 0.000 below the truth (difference's 90% interval −0.10 to +0.11, so "no more than 0.05 lower" holds on the point only).

### Steps 3 and 4: description

| | Movers' carry | 90% interval | Movers |
|---|---|---|---|
| 2013-2015, guessed | +0.011 | −0.140 to +0.160 | 138 |
| 2016-2018, guessed | +0.080 | −0.106 to +0.254 | 121 |
| 2016-2018, true | +0.089 | −0.093 to +0.276 | 122 |
| 2016-2024, true | +0.139 | +0.073 to +0.206 | 586 |
| 2013-2015 guessed + 2016-2024 true | +0.120 | +0.057 to +0.177 | 724 |

Stayers: 0.34 (2013-2015 guessed) and 0.38 (2016-2018 guessed). Old minus new movers −0.07 (−0.31 to +0.19): can't tell. Pooling the old seasons narrows the interval a little (width 0.133 to 0.120) and leaves the middle about the same (−0.02). The likeliest 11 and snap share give the same picture.

### Planted checks (40 fake leagues each, true lineups generating)

| League | Fitted with | Movers' carry, mean | 95th percentile |
|---|---|---|---|
| No player skill | true / guessed | +0.022 / +0.014 | +0.137 / +0.175 |
| Skill planted | true / guessed | +0.167 / +0.115 | +0.277 / +0.252 |

- **No skill: pass** (within ±0.03 of zero). The filler's fixed habits don't fake a carry.
- **Planted skill: fail.** The guessed lineups keep 0.115 of the true 0.167 (over half, as required), but that is not above the 95th percentile of the no-skill leagues (0.175). One three-season league can't show it.
- **Part B: unclear**, by the rule in METHOD2 (a failed planted check).

Seen after the rule was set, and not changing it: averaged over 40 leagues the planted carry is clearly above the no-skill one (0.115 against 0.014). The signal is there on average; our one real sample is too small to see it.

## Proposed verdicts (only the CEO closes H341)

**H341 (the CEO, 45%): "the older data values players just as well." Proposed: unclear.** Part A unclear (the ranking passes, the stat-by-stat read can't tell), Part B unclear (passes step 2, fails a planted check). Nothing here shows the old data is clearly worse; 13 of 19 stats lean lower.
- **real?** Unclear. **pays?** Not tested: no forecast was run.
- Claude's side odds: 70% that stats without lineups pass (they didn't pass: unclear), 15% that lineup credit passes (unclear), 12% both (no).

**I1202: proposed unclear.** Claude's 70% that no more than a quarter differ clearly: the count held (1 of 19), but with 14 can't-tells that says little. Claude's 75% that the eras rank the stats alike: **held**, 0.86 (middle 0.8).

**I1201: proposed unclear.** It met both of its own bars: r 0.88 (Claude gave 15%, middle 0.60, 80% 0.45 to 0.80: outside, above) and movers' carry within 0.05 (65%: held). The planted-skill check failed, and snap share alone does nearly as well.

## The case against

1. **The old era may be truly a bit worse.** 13 of 19 gaps are negative (mean −0.08, median −0.05). No pooled test was set beforehand, so this is an observation, not a result.
2. **The rank agreement is the easy read.** Volume and role stats travel and efficiency doesn't in almost any sample of football. It would pass even if every old number were uniformly noisier, which is what point 1 hints at.
3. **Step 2's pass is mostly snap counts** (0.871 alone against 0.883). Calling it "guessed lineups work" oversells the guessing.
4. **The planted checks in Part B skip one route.** The filler knows who was named on each play (the tackler, the target), which is tied to how the play went. The fake leagues break that tie, so they can't show whether it fakes value in 2013-2015. Step 2 includes it, on 2016-2018 only.
5. **Lineup credit is a weak measure of a player to start with:** even with true lineups a mover keeps about 0.1. "Just as good" here means "about as weak".
6. **Games played means games where the play-by-play names him.** A quiet game drops out, which raises per-game rates for bit players, in both eras.

## Unverified

- Nothing about 2013-2015 is checked against a true lineup: none exists.
- The games-played rule wasn't compared with snap counts (2012 on).
- No planted check was run on the rank r.
- Part B's filled lineups are part one's files, not rebuilt here (part one reproduced them itself).
- The guessed lineups use habits learned from 2019-2024: a description only, never a forecast's training data.
- QB stats use nflverse's expected yards after catch, not PCF's own (F650's table), and rest on 24 to 33 movers.

## What went wrong on the way

The first Part A run was wrong: weekly rosters before 2016 spell five teams differently, which emptied team totals for the old era. It was found from a pair count that didn't add up, fixed and rerun (dated note in METHOD2). No rule changed; read (a) was unclear both times.

## Proposed rows (not written to the shared files)

**HUNCHES.md, H341 status:** "Proposed unclear (real?); pays? not tested. No-lineup stats rank alike (rank r 0.86) but 14 of 19 can't be told apart; guessed lineups match true credit r 0.88 (snap share alone 0.87); planted-skill check failed."

**IDEAS.md:** I1201 and I1202: unclear (older-seasons RESULTS2.md). No new ideas from I1203-I1209.

**FINDINGS.md:**

| # | Finding | Level | Size | Where it holds / not | Status |
|---|---|---|---|---|---|
| F1105 | The stats that need no lineup rank the same by how they travel before 2016 as after | player | rank r 0.86 (0.53 to 0.88), 19 stats | 2006-2015 against 2016-2024; single-stat levels mostly can't be told | held |
| F1106 | A defender's sacks, QB hits made, passes defended and tackles for loss travel about equally in both eras | player | movers' r 0.53 / 0.55, 0.62 / 0.66, 0.44 / 0.40, 0.36 / 0.39 (old / new) | 2006-2024 (tackles for loss 2008) | held |
| F1107 | A moved receiver's depth of target is his own, not his new QB's, before 2016 too | player (WR, TE) | own +0.48 / +0.63; new QB +0.02 / −0.17 | 2009-2024; extends F651 backwards | held |
| F1108 | Snap counts alone reproduce most of what lineup credit says about a player | player-season | r 0.87 with true-lineup credit, against 0.88 for guessed lineups | 2016-2018, 1,775 player-seasons; weakest DL (0.70) | held |

**CONSISTENCY.md** (season to season; stayers / movers, 2016-2024; per-stat old-era values in part_a.txt):

| Measure | Level | Stayers | Movers | Verdict | Finding |
|---|---|---|---|---|---|
| QB hits taken a dropback | QB | +0.66 | +0.51 (old era −0.01) | travels since 2016 only | part_a |
| QB hits made a dropback faced | DL, LB | +0.75 | +0.66 | travels, both eras | F1106 |
| Sacks a game | DL, LB | +0.63 | +0.55 | travels, both eras | F1106 |
| Passes defended a game | DB, LB | +0.47 | +0.40 | travels, both eras | F1106 |
| Tackles for loss a game | DL, LB, DB | +0.49 | +0.39 | travels, both eras | F1106 |
| Target share | WR, TE | +0.72 | +0.60 | travels | part_a |
| Targets a game | RB | +0.72 | +0.52 | travels | part_a |
| Yards-after-catch share | WR, TE | +0.59 | +0.45 | travels | part_a |
| Carries stuffed | RB | +0.19 | +0.11 | weak | part_a |
| Yards over expected a carry | RB | +0.10 | +0.06 | noise | part_a |

## Running it again

From `pcf/` with `PYTHONPATH=src`, in [explore2/](explore2/): `coverage.py`, `part_a.py <cache>`, `part_b.py <cache>`, and `known-truths/explore/realplays.py`. Large files stay in the gitignored `pcf/data/older-seasons-2/`.

**Second run: done 2026-12-24**, into a second folder (`pcf/data/older-seasons-2/run2/`). The four text outputs (coverage, Part A, Part B, the F747 reproduction) match line for line, and the three saved tables (player games, season pairs, lineup credit) are equal. No difference to report. The filled lineups were read, not rebuilt.
