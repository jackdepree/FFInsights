# Night batch N16 (I561, I562, I564, I572): odds and pass rules, written before any run (2026-12-07)

The odds are the ones in `IDEAS.md`. Nothing below was run first. Looked at before writing: code, column names, role names, the saved k values, and which no-noise tests fit which kind of model.

The control, where one is used, is N10b's (`n10b_common.py`): copies relabel units within a season, their z are pooled by horizon and unit, Benjamini-Hochberg at 10%, and a discovery also needs a 90% interval above 0 and a gain above all its own copies. Test seasons 2019-2024. Gains are the share of squared error removed.

I562 is an ownership fit, not a forecast of a team's game, so it names no margin or total (W32).

## I561: yards after contact pulled with stabilization's k

**Odds:** 40% it gains over the plain form; +0.1% (80% −0.2% to +0.5%).

- **Plain form:** N10b's `pl_after_contact`: yards after contact a carry over the back's previous 16 games, at least 4.
- **Pulled form:** the same 16 games, `prior + n / (n + 149) × (his rate − prior)`, n his carries in them, prior the league's backs' yards after contact a carry in the seasons before. Any back with a past game has a value.
- **Boards:** rushing, next game and rest of season.
- **Pass:** on either board, the forecast with the pulled form beats the forecast with the plain form (90% week-resampled interval above 0), and the pulled form beats all 19 of its own copies against the crude forecast.
- **Reported beside it, not part of the rule:** both forms beside the experts and the opponent's yards a carry; the pulled form with a missing value wherever the plain form is missing (is any gain the pull, or the extra rows); k fit on earlier seasons only (stabilization's saved k), since 149 was fit on 2018-2024; per season.

## I562: the fourth-down go owner, head coach and coordinator crossed

**Odds:** 75% the defensive coordinator's term goes; the term +0.05 (80% −0.15 to +0.25).

- **Pairs:** team-seasons with the defensive coordinator named in both seasons (n7_coord's rule; N10b gave an unnamed one the head coach's flag).
- **Four groups:** head coach kept or changed × defensive coordinator kept or changed, in place of the two separate terms. N10b's other four owners stay in the fit.
- **The coordinator's term:** the carry-over added by a kept defensive coordinator, within head coach kept and within head coach changed, averaged by the pairs in each. Standard errors clustered by team.
- **The term goes:** its 90% interval includes 0. **It stays** if the interval is above 0.
- **Reported beside it:** the plain season-to-season r in each of the four groups; the same crossing with the offensive coordinator.

## I564: I141's within-role pass

**Odds:** 40% at least one new measure keeps a gain beside the experts; best +0.3% (80% 0 to +1%).

- **Measures:** N10b's 18 player measures. QB and team measures have no player role (roles-archetypes names none for QBs; QB carry share against a group is I600, in D9).
- **Role:** his fine role last season (roles-archetypes, retrospective, so completed seasons only); his position where he has none (rookies, and every season before 2017).
- **Within role:** his value minus the mean of that value, the same week, over players with his role (position mean where fewer than 5 share it).
- **Boards:** rushing and receiving, next game and rest of season, by the measure's positions.
- **Control:** N10b's, in a family of its own, with 99 copies a test, not 19: the family is about 60 tests, and 19 copies each would pool too few for Benjamini-Hochberg to ever pass (C2's fault).
- **Pass:** a discovery that keeps (interval above 0 and above all its copies) beside every expert group of the board, and on rushing beside the opponent's yards a carry too. **New** means a measure other than N10b's five (yards after contact is the one of them here).

## I572: the five-seed interval on shipped seed-dependent verdicts

**Odds:** 25% at least one verdict flips; 1 flip (80% 0 to 2).

- **In scope:** every shipped no-noise verdict (VALIDATION §5) whose downstream fit has a seed: trees with early stopping on a random split (sklearn's default above 10,000 rows), or row or column subsampling.
- **Flip:** the five-seed `compare_seeds` verdict (adds value, neutral, adds noise) differs from the shipped one.
- **Snap-leverage's two rungs don't count toward the bet:** N6 had already shown the leverage share flipping when it wrote this idea. They are re-run and reported.
- **If the other list is empty,** the bet reads "failed" (0 flips), and the report says the list was empty.
- **Beside the bet (not part of it):** shipped champion choices where one side is a seeded tree fit (a ladder step, not a no-noise test), re-run the same way where the cost is small.
