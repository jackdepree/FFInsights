# Four tests on VOE and WAR: rules, written before any result (I1548, I1690, I1543, I1544)

2026-12-30. Approved to run by the CEO the same day. **Claims, tests and odds are the idea rows' in [`IDEAS.md`](../IDEAS.md) and are not changed here.** Seasons through 2024 only; 2025 and 2026 stay sealed. Code: [`four_tests/`](four_tests/).

**Seen before this file:** the rows, the on/off judge's results (F1712), the disagreement results (I1594, I1595), and the saved histories' column names. No result of these four tests.

## Shared

- **Saved ratings:** WAR version 7 (run `2793e2786d7645f1a76142f18ca3629c`), VOE job values version 3 (run `dbad2fdd4a5d4363808b90ba7ce8955f`). A season's rating uses that season and earlier only, and is used only to predict later plays.
- **Planted size first (W74):** each test plants its row's middle. Found in **under 60% of 200 draws** means "can't see it": the real estimate is not computed or printed. False alarms with nothing planted must be 15% or under.
- **Verdicts:** **held**, **failed**, **unclear** or **can't see it**, as written per test. A tie (90% range including zero) is never "held", and goes to the simpler side.
- **Intervals:** 90%, players resampled whole (2,000 draws) unless said.
- **Nothing is saved as a shipped version,** no saved run is written to, no `src/` change.

## 1. I1548: does agreement make a rating hold up?

- **Rows:** player-seasons rated `s` in 2018-2023 (judged on `s+1`), QB RB WR TE DL LB DB, **200+ plays on the field in both seasons**. No offensive linemen (VOE rates none). 2017 is left out as a rating season: the forecast below has no earlier pair to be fitted on.
- **WAR's rating:** the board's season value a play (`season_points / plays`; for QB, WR, TE the board's split, recomputed from that season's plays).
- **VOE's rating:** each job's saved points a chance times that season's chances of the job, summed, over plays on the field.
- **Same scale:** inside each position and season, rank among rows with 200+ plays, then turn the rank into a normal score (mean 0, spread 1): `z = Phi^-1((rank - 0.5) / n)`. So 1 means one spread above the position that season.
- **The forecast, per model:** `z(s+1) = a + b z(s) + c log plays(s)`, fitted per position on rating seasons before `s` only (this is the regression to the mean). **Miss** = `|z(s+1) - forecast|`, averaged over the two models.
- **Gap** = `|z_WAR(s) - z_VOE(s)|`, as its percentile within position and season.
- **Primary measure:** for each model, its own miss regressed on the gap percentile, holding position, **its own rating** (`z`, `|z|`, `z^2`: "an equally high rating") and log plays; the two slopes averaged. Reported as **"the closest third miss by x% less than the widest"** = slope x 2/3 / mean miss (2/3 is the distance between the thirds' middles). *Changed before any planted check or result: the first draft held the two ratings' mean absolute size, which for a split player is half the gap itself.*
- **Plain rule to beat:** no difference (0%): position, plays, rating level and regression to the mean already say how far off he will be.
- **Planted:** gap labels shuffled within position and season, then misses scaled so the closest third miss 4% less than the widest.
- *Added after the planted check failed at 200 plays (found 54%) and before any real number:* one retry with a 100-play floor in both seasons, for more rows. It found the planted 4% 58% of the time. **Still under 60%, so the test stops here** and nothing more was tried.
- **Must read zero:** each model's miss against its gap with a made-up partner that has the position's real correlation with it (200 draws). Reported beside; if the made-up ratings' average is not within 1 point of zero, the measure is biased and the answer is read against that average.
- **Held:** the 90% range above 0% **and** above the made-up ratings' 95th percentile. **Failed:** the estimate at or below 0%, or the range's top under 4%. **Unclear:** anything else.
- **Also reported (they don't decide):** each model's miss alone; no controls, then each control added; thirds in raw form; per rating season; players who changed teams; high-rated players only (either model's `z` above 0.5: does the agreed one fall less?).
- **The range:** opened only if the test can be seen. Coverage and width of WAR's saved q10-q90 by gap third, and the width that would hold 80% in each third. "Could narrow" needs held **and** the closest third's needed width 5%+ under the pooled one after a forecast that uses both ratings (so it isn't only VOE improving the guess).

## 2. I1690: WAR's receiver gap rebuilt from EPA a target times target share

**This is a second use of the on/off judge's plays.** It is labelled so everywhere, and no result of it counts as a first look.

- **Design:** the judge's receiver design, unchanged ([`onoff/RULES.md`](onoff/RULES.md)): 2018-2024, same man, same game, EPA a throw, ratings from the season before, the same replacement weights.
- **Rebuilt value** (season `s`, WR and TE): EPA a target, pulled toward the position's season average by `n / (n + 60)` (VOE's own receiver constant), less the 25th percentile of players with 30+ targets; unrated = 0. **Predicted change** = (his value - his replacements') x **his** targets per pass attempt on the field last season. That is VOE's form exactly; only the measure differs.
- **The row's criterion (decides the verdict):** rebuilt and VOE's in one model: does the rebuilt value's 90% range clear zero? **Planted:** +0.003 EPA a throw per spread on the rebuilt gap, VOE's kept real.
- **Held:** clears zero above. **Failed:** range holds zero and its top is under +0.008 (the row's 80% low-to-high top is +0.014; under +0.008 rules out a VOE-sized part, about 0.018). **Unclear:** otherwise. If the planted size can't be seen: **can't see it**, and the joint model is not fitted.
- **Beside it, each with its own planted check (slope 1), never changing the verdict:** rebuilt, WAR's and VOE's one at a time, per spread; rebuilt minus WAR's and minus VOE's (same men and plays); the whole-games and left-hurt designs.
- **Second readings (labelled):** unshrunk; three seasons weighted 1, 0.5, 0.25 as VOE's are.
- **Must read zero:** the judge's unrelated group (yards on designed runs) with the rebuilt value; and the fake-date whole-game version.
- **Carry:** men now on another team than the one their rating came from, and odd against even weeks. Described, not decided on.

## 3. I1543: cap any one play at 4 points

- **The change:** every play's EPA clipped to -4 and +4 before WAR's readers (touches, plus-minus, the split). Nothing else changes; VOE's values are untouched.
- **Rows:** pairs `s`, `s+1` with 200+ plays in both, all eight positions, rating seasons 2018-2023 (fits on earlier pairs, from 2017).
- **Target:** **today's, uncapped** season value a play in `s+1`, centred by position and season. Capping the target would hand the capped rate an easy win.
- **Measure:** `y = a + b x` per position, fitted on earlier pairs only, `x` today's rate or the capped one (centred). Share of squared error the capped one removes. Pooled: errors divided by the position's spread of `y` first, so quarterbacks don't decide it. Each position apart, and players who changed teams, beside.
- **Plain rule:** today's uncapped rate.
- **Planted:** the capped-minus-today change shuffled within position and season, then a signal in it sized to remove 0.4% of pooled error.
- **Held:** pooled 90% range above 0. **Failed:** estimate at or below 0, or range top under +0.4%. **Unclear:** otherwise.
- **Then the weekly forecast:** the shipped columns with `Pg` and `Pgu` rebuilt from capped plays (`Pv`, `P820`, `qb` and the unit's own past unchanged), same walk-forward fits and opponent step, unit-games 2020-2024, teams resampled. Planted 0.4% the same way; if not seen, said so. A range wholly below zero here blocks "held".
- **Carry:** team to team = movers. Game to game = does a rate from odd weeks sit closer to today's rate from even weeks (and the reverse)?

## 4. I1544: leave out decided plays

- **The change:** plays with the offense's win chance (`wp`) under 5% or over 95% removed from WAR's readers, hits and plays on the field. Blank `wp` stays.
- Everything else as I1543, **on the same player rows**. **It is the second try on these rows,** so "held" needs the **95%** range above 0; the 90% range is shown too. Its expected size is the row's -0.1%, so the planted check uses a **gain of 0.4%** (I1543's): the smallest gain worth taking. **Failed** and **unclear** as I1543.
