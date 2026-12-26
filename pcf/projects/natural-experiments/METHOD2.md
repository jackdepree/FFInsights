# Natural experiments, the second look: the method

Written and committed on 2026-12-24, **before any grade of this method was computed**. The brief is `SECOND_LOOK.md` (commit 9c4bd954); where it left something open, it is settled here. **Stage 1's no-go stands** and is reported beside whatever this finds. This is the third method on the same changes; there is no fourth.

**What had been read by then:** stage 1's pre-window outcomes, its fake-date effects, the real effects for the three known answers, and the review's noise table. No forecast below had been fit.

## 1. What stays
The changes, windows (`pre_k`, `post_len`), reasons, kinds, outcomes, sizes worth seeing and **version 2's clean flag** of `METHOD.md`. **Version 2 clean decides**; all changes are reported beside and do not count. The one change to the table: QB rows that were benchings (§6).

## 2. The forecast
For one team-game `j` in a window that starts at game `g`:

`y_j - L_j = b0 + b1 recent + b2 older + b3 opponent + b4 home + error`

- `L_j`: the mean of the outcome over all teams in that week. Every value below is a game less its own week's mean.
- `recent`: mean over the pre window (up to 4 games before `g` without the change, at least 3).
- `older`: mean over the 16 games before the pre window, across seasons, at least 8.
- `opponent`: the opponent in game `j`, its mean over its last 16 games **before week `g`** (at least 8) of the same stat **from its side**: what it allowed, for an offense stat; what offenses did against it. For `def_epa`, what its offense did.
- `home`: +1 home, -1 away, 0 neutral site.
- **One linear fit (least squares)**, post games 1 to 4 pooled, per outcome, per kind of change and side.
- **Fit on** every team-window of 2006-2024 (2016-2024 for time to throw) that has no change of that kind from its first pre game to its last post game and no major change (version 2's rule, at game `g`), **leaving out the season being scored**.

**Note against the charter.** `pcf/CLAUDE.md` asks fitted transforms to use earlier seasons only. The brief says to leave out the season scored, so later seasons are used too. The brief is followed. An earlier-seasons-only fit is reported beside the grades; it decides nothing.

## 3. The effect
For one change: the mean over its post games of (what happened less the forecast), less **the mean of the same number over every unchanged team** in the same season and the same weeks (same eligibility rule as the fit; the team itself excluded). All unchanged teams, not the 5 nearest: the forecast now carries form. The answer is the mean over changes, signed so that "better for the team" is positive where offense and defense are pooled. 90% interval from 2,000 resamples of the changed **team-seasons**, seed 20261224. Counts of changes and team-seasons are reported beside.

## 4. The three checks (version 2 clean)
1. **Fair for slumping teams.** For each change, its **look-alikes** are unchanged team-windows (any season, same eligibility) whose `recent` is within 0.25 SD of the changed team's `recent` (SD over all unchanged windows). Each look-alike's miss is §3's number computed for it, over the same number of post games. A change needs **20 look-alikes**. **Pass:** at least 90% of the row's changes have them, and the mean over changes of the look-alikes' mean miss is under **a quarter** of the size worth seeing, in size. Its interval (by look-alike team-season) is reported but does not decide.
2. **Fake dates**, stage 1's limits, both must pass.
   - **Random team:** 500 draws, each replacing every change with a random team of the same season and week, same post length, eligible. **Pass:** at most 15% of draws have a 90% interval excluding zero, and the mean fake effect is under a quarter of the size worth seeing.
   - **Same team, 4 games earlier:** the fake post window wholly before the real change. **Pass:** the interval includes zero. Under 20 cases is "not run" and does not count against the row.
3. **It can see the size worth seeing.** Stage 1's rule on the random-team draws: the effect found (interval excluding zero, right sign) in 80% of draws with it planted must be **no bigger than the size worth seeing**. The end-to-end plant is run as a wiring check and enters no rule (the forecast and league means are not refit, so it should return the planted size exactly).

A **row passes** if all three pass. A **kind passes** if any of its primary rows passes, and the number of rows passing is reported. Primary rows and kinds are `METHOD.md` §4's A to F. H, I and the two second outcomes are graded and reported, and do not count.

Sizes worth seeing: QB rows 0.04; other A rows 0.02; B 0.03; C 0.03; D 0.02; F 0.02; H 0.04; I 0.02; lineman `ttt` 0.02 s; QB `pass_oe` 1.5 points.

## 5. Go or no-go
- **Go:** at least **3 kinds of A to F** pass, **and** at least **2 of 3 known answers** come back (version 2 clean; right sign and the interval reaching our size, as `METHOD.md` §7).
- **Smaller go:** fewer than 3 kinds pass but A does: the A rows that passed may be used for injury questions only. Everything else stays a lookup.
- **I1195** ("at least three kinds can see an effect we'd care about") is scored **held** if 3 or more kinds of A to F pass all three checks, else failed. The number of kinds that pass check 3 alone is reported beside it.

## 6. QB benchings listed as injuries
Stage 1 calls a QB absence "health" if he was listed Out, Doubtful, inactive, on a reserve list, or named hurt the week before. A benched QB who becomes the third passer is "inactive". So every QB row with reason "health" is checked with data on disk: injury report, roster status, game status, play-by-play injury mentions, and the passer's play before. A row becomes "benched" (kind H) only where the data support it: no injury report entry naming him, no reserve list, and not named hurt in the previous game. Fixes are written to `explore/qb_fixes.csv` with the evidence and applied to a copy of the table; stage 1's table and results are not touched.

## 7. Season-level kind F
The brief's forecast is per game. For F (seasons): `recent` = mean of seasons `s-2` and `s-1`, `older` = season `s-3`, no opponent or home term, each less the season's league mean. Comparison teams and look-alikes: team-seasons with neither change (and, for fake picks and the fit, the same coach and QB).

## 8. Graded for noise only
Linemen out and top receivers out, checks 1 to 3 on:
- **pass rate over expected** (size worth seeing 1.0 point);
- **average depth of target**: mean air yards over pass attempts with a recorded depth, 2006-2024 (0.4 yards).

**No real effect is computed for these rows, and no split by kind of star** (H334, later). They do not count toward the go.

## 9. Real effects
Read for the three known answers only, after the grades: starting QB out or benched on `off_epa` (-0.056, range -0.059 to -0.056); lineman out on `ttt` (-0.024 s); QB out or benched on `pass_oe` (-1.73). Version 2 clean decides, all changes beside.

## Limits known in advance
- **Check 1 is a mild test.** Look-alikes come from the same kind of windows the forecast is fit on, so it mostly catches a forecast that bends the wrong way at low form. Fake dates on the same team are the harder test of a slump.
- Unchanged teams are reused across changes; the interval by team-season does not count that.
- With this many rows, some will pass or fail by chance.

## Changes after a result was seen
1. **A stricter power number, reported beside; it decides nothing.** Seen on the first grading run (no real effect had been read): large rows had almost no fake draws excluding zero (0.4% for linemen, where 10% is chance). The unchanged teams are now both the comparison and the fake pool, so the draws' means barely move, and check 3's rule (stage 1's) reads close to the interval's half-width, not the size found 80% of the time. `mde_strict` = the median half-width of the fake draws x (1.645 + 0.842)/1.645. It can only make a row look weaker. Check 3 stays as written. **It turned out to differ little** (the concern was mostly unfounded for check 3; it still applies to how easy check 2 is for large rows) and it changes no deciding row.
