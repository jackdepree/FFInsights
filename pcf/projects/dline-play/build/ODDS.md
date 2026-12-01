# dline-play's build: odds written before any result

> Written 2026-11-30 (overnight, 1 December local), after line-play's build finished and before this build's code ran a single test. The CEO's go: "Please run both line-plays and the player opportunity builds." The brief's own odds B1-B11 (Claude, 2026-11-30) are copied here unchanged. This page adds the bets the brief didn't price, and the backlog's.
>
> Ranges follow W19: a method on the same data gets a low end below zero; a new column of information gets a high end at least twice its middle. The 2025 vault stays closed.

**The setting:**
- **Data:**
  - the live ratings read play-by-play from 2006;
  - participation's pressure flag (the pass target, and rung 2's prior) exists 2016-2024;
  - PFR's weekly stats 2018-2024.
- **Test seasons:**
  - pass rush, next game: 2018-2024;
  - stuffs (run defense): 2010-2024 on the walk, with 2018-2024 reported as the headline window, the same as pass.
- **The earlier-seasons check:** sacks and hits, and stuffs, on 2008-2015.
- **What line-play found tonight** (it shapes several bets below):
  - the offense's line forecasts its own pressure at +2.5% of a game's squared error;
  - PFR's pressures tie sacks and hits;
  - the pulls were larger than the exploration's guesses.

## The brief's bets (copied unchanged)

| # | Bet | Odds | Size |
|---|---|---|---|
| B1 | The defense's side beats 19 copies on next game's pressure rate, beside the offense's side | 70% | +0.8% of the offense-only forecast's squared error (80% +0.1% to +2.0%) |
| B2 | I260: the adjusted defense effect beats the raw last 8, beside the offense's | 65% | +0.4% (80% −0.2% to +1.2%) |
| B3 | The live stand-in (sacks and QB hits) agrees with participation's pressure at r 0.7+ per team-season | 55% | r about 0.72 (80% 0.50 to 0.88) |
| B4 | Rung 2 (last season's prior) clears rung 1 on weeks 1-4 | 55% | +1.5% of weeks 1-4's error (80% −1% to +5%) |
| B5 | Rung 3 (the rushers' average and the star out) clears rung 2 on next game's pressure rate | 45% | +0.3% (80% −0.2% to +0.9%) |
| B6 | The power mean (p fit) beats the plain average in rung 3 | 25% | +0.1% (80% −0.3% to +0.4%) |
| B7 | Rung 4 (line-play's and qb-talent's histories) clears rung 3's own offense effect | 40% | +0.3% (80% −0.3% to +1.0%) |
| B8 | The run rating beats its copies on next game's stuff rate | 80% | +3% of the league average's squared error (80% +1% to +6%) |
| B9 | The front's ratings count on the passing-yards board (next game) | 30% | +0.2% (80% −0.3% to +0.8%) |
| B10 | The same on the rushing-yards board | 35% | +0.2% (80% −0.3% to +0.8%) |
| B11 | A rung reverses on 2006-2015 (W14's block) | 10% | |

## The build's added bets

| # | Bet | Odds | Size (middle, 80% range) |
|---|---|---|---|
| B12 | The matchup (the offense's and the defense's effects, rung 1) beats the league's rate in the situation (rung 0) on next game's pressure rate, test seasons | 90% | +6% of rung 0's squared error (+3% to +10%) |
| B13 | PFR's pressures clear sacks and QB hits for the defense's side (the CEO's "A, both" applied to the front) | 25% | +0.1% of the sacks-and-hits rung's error (−0.3% to +0.6%) |
| B14 | The front's pass rating beats its copies on rest of season's pressure rate, beside the offense's side | 65% | +3% (+0.5% to +8%) |
| B15 | The front's pass rating beats its copies on next season's pressure rate (between seasons) | 55% | +5% of the league average's error (−1% to +12%) |
| B16 | The defense's side adds to next game's sack rate beside the offense's side (the front's part of the sack) | 30% | +0.1% (−0.3% to +0.5%) |
| B17 | The fitted pull for the defense's pass effect is larger than line-play's for the offense's (about 250 dropbacks) | 70% | about 450 dropbacks (250 to 900) |
| B18 | I32 in part: the pass and run pulls differ by a factor of 1.5 or more, per play (pass per dropback against run per designed run) | 60% | |
| B19 | The shipped pass rating's 80% ranges cover 75-85% of next games | 75% | coverage 80% (76% to 84%) |
| B20 | Yards before contact allowed: the defense's side beats its copies next game, beside the offense's side | 25% | +0.2% (−0.3% to +0.8%) |
| B21 | Rung 2's time-binned prior (H156's variant) beats the plain prior | 20% | +0.0% (−0.5% to +0.5%) |
| B22 | Trees are run (rung 3 or rung 4 clears the rung below) | 25% | |
| B23 | The run rating (stuffs) beats its copies on rest of season, beside the offense's side | 75% | +6% (+1.5% to +14%) |

## The backlog (written before its tests; numbers from this build's range I300-I339)

| Idea | Bet | Odds | Size (middle, 80% range) |
|---|---|---|---|
| I260 | = B2 (rung 1): the offense-adjusted defense effect against the raw last 8 | 65% | +0.4% (−0.2% to +1.2%) |
| I261 | The star out (the expected front's top rusher missing) adds beside the rushers' average on next game's pressure rate | 30% | +0.1% (−0.2% to +0.5%) |
| I32 (in part) | = B18 | 60% | |
| I81 | Touched by I261's star out; stays in night batch N8 (no test of its own here) | | |
| I303 | Born from the misses (2026-12-01, before its test): a late-season term (weeks 13+) beside rung 4 cuts next game's pressure error, 2019-2024, and doesn't reverse on 2008-2015 (beside rung 1). Line-play's I302 tried a week-of-season term and tied | 25% | +0.1% (−0.2% to +0.4%) |
