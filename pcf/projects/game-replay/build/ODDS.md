# game-replay's build: odds written before any result

> Written 2026-12-01 (overnight), after main's merge and before this build's code ran a single test. The CEO's go: "So I agreed to the build draft." The brief's odds B1-B10 (Claude, 2026-12-01) are copied here unchanged; B11-B17 are new, written now. The 2025 vault stays closed.
>
> Ranges follow W19: a method on the same data gets a low end below zero; a new column of information gets a high end at least twice its middle.

**The setting:**
- regular seasons; test seasons 2016-2024 (Elo's history); the earlier-seasons check on 2008-2015; the walk starts in 2008 (2006-2007 fill the first pools);
- targets: next game's home margin and total (points);
- the range score is the mean pinball loss over q10, q50 and q90, in points; gains are percent of the base's range score, with 90% intervals from resampled season-weeks.

## The brief's odds (unchanged)

| # | Bet | Odds | Size |
|---|---|---|---|
| B1 | The replay's scaled 80% band covers 75-85% of games on the margin | 55% | coverage about 79% (80% 74% to 84%) |
| B2 | The best replay rung (1 or 2) beats rung 0 on the margin's range score | 20% | −0.5% (80% −2.0% to +0.8%) |
| B3 | Rung 3 (the replay's shape on Elo's centre) beats rung 0 on the margin | 35% | +0.3% (80% −0.5% to +1.2%) |
| B4 | The best replay rung beats rung 0 on the total's range score | 40% | +0.5% (80% −1.0% to +2.0%) |
| B5 | The plain shuffle ties the situation replay (so it ships) | 55% | |
| B6 | Rung 4 (coaches' own fourth-down choices) clears rung 3 | 15% | +0.05% (80% −0.2% to +0.3%) |
| B7 | The chances margin beats the real margin on next game's margin (last 8) | 25% | −0.3% (80% −1.5% to +0.8%); beside Elo, it adds: 15% |
| B8 | The best rung beats its 19 shuffled copies | 75% | |
| B9 | The replay's cone beats the closing spread's own cone | 5% | |
| B10 | A rung reverses on 2008-2015 (W14's block) | 10% | |

## New bets (Claude, 2026-12-01, before any result)

| # | Bet | Odds | Size |
|---|---|---|---|
| B11 | The replay's raw centre (before the walk-forward shift) runs low on the total, because it leaves out return and defensive scores, safeties and missed kicks after touchdowns | 85% | about −3 points a game (80% −5 to −1) |
| B12 | The replay's raw cone (before the width scale) is too narrow on the margin: its scale factor comes out above 1 | 60% | factor about 1.1 (80% 0.85 to 1.4) |
| B13 | The replay's scaled 80% band covers 75-85% on the total | 55% | coverage about 79% (80% 74% to 84%) |
| B14 | The best replay rung (or rung 3) beats Elo's own quantiles on the margin's range score | 20% | −0.5% (80% −2.5% to +1.0%) |
| B15 | Rung 0's normal cone covers 75-85% on the margin (a fitted width should) | 85% | about 80% (80% 78% to 82%) |
| B16 | I400: on rung 4, the coach's fourth-down habit measured within distance bins first ties the pooled habit (no clear difference either way) | 75% | ±0.02% of the range score (80% −0.1% to +0.1%) |
| B17 | The shipped rung's PIT histogram (deciles) is flat within its noise (chi-square p above 0.01) on the margin | 45% | |

**I385** (a new defensive coordinator resets a defense's faced pass rate): its odds stand in `IDEAS.md`. It fits only if this build forecasts a team's pass rate; the build doesn't (its targets are the margin and the total), so it's expected to be listed unrun.

## Born in the build (Claude, 2026-12-02, before its test)

| # | Bet | Odds | Size |
|---|---|---|---|
| I430 | Rung 0's total misses low when the home side is a big favourite (+1.2 points, 90% +0.3 to +2.1, in `misses.txt`): adding the size of rung 0's expected margin (its absolute value) to the total's walk-forward line clears rung 0 on the total's range score, test seasons | 30% | +0.15% (80% −0.15% to +0.5%) |
| I431 | Rung 0's margin cone is too wide in the middle (PIT humped, chi-square 62.5; coverage 83%): its q10, q50 and q90 taken from earlier seasons' misses (empirical quantiles about the centre) beat the normal cone on the margin's range score, test seasons | 50% | +0.3% (80% −0.1% to +0.8%); on the total 30%, +0.1% (80% −0.2% to +0.4%) |
