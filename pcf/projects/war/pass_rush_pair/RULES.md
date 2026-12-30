# I1674: one pass-rush rating from VOE's and WAR's. Rules, written before any result

2026-12-29. Committed before any outcome is joined to any rating. Seen before this file: column
names, position labels, the on/off results (F1710, F1711, gaps correlating 0.90), F1122, F1128.

## Men
- **Edge:** DE under 280 lb, and OLB of 240 lb or more. **Interior:** DT, NT, and DE of 280 lb or
  more. Position = his most common on-field position that season; weight from nflverse's players file.
  Lighter OLBs are off-ball and out. Off-ball linebackers who blitz are out.
- **Rated in season S:** 150+ pass snaps (dropbacks he was on the field for), a VOE `rush` row and a
  WAR defense row. **Scored:** also 150+ pass snaps in S+1.
- **Team:** where he played the most pass snaps that season. **Mover:** S+1 team differs from S.

## Ratings, saved versions only
- **VOE:** version 3, run `dbad2fdd4a5d4363808b90ba7ce8955f`, job `rush`, `value` (per chance).
- **WAR:** version 7, run `2793e2786d7645f1a76142f18ca3629c`, `forward_points / plays` (side d).
  It is his whole defense, runs included, as saved.
- All ratings are z-scored within season and group (edge, interior) over the rated men.
- **Half pair:** (zVOE + zWAR) / 2. **Weighted pair:** least squares of the next season's outcome on
  both, fitted on season pairs that ended before the scored outcome (first pair: 2017 to 2018), both
  groups pooled. Outcome used for fitting: the mean of the two outcome z's.
- **The bar (plain stats):** his season-S PFR pressures a pass snap and hit-or-sack plays a pass snap,
  each pulled toward his group's average (strength from odd against even weeks, seasons up to S),
  z-scored, averaged. No fitted weights. 2017 has no PFR, so it uses hits alone (2017 only trains).
- **Pair on the bar:** least squares on past pairs of bar + zVOE + zWAR, against the bar alone.

## Outcomes, season S+1
1. **Hit-or-sack plays a pass snap:** plays on which he is credited a sack, half sack or QB hit,
   counted once a play (F1603: the sacker usually gets a hit on his own sack).
2. **PFR pressures a pass snap** (weekly file, regular season).
Each z-scored within season and group over the scored men. **The deciding number is the mean of the
two correlations**, both groups pooled. Each outcome and each group is also reported.

## Folds
S = 2018 to 2023 (outcomes 2019 to 2024) for development. **Held out:** S = 2024, outcome 2025
Weeks 1-16, read once after the recipe is committed, through `reader.py` only, reported apart.
2025 Week 17 on and all of 2026 are sealed.

## Tests, in order of weight
1. **Movers.** Correlation of each rating with S+1.
2. **Game to game.** The same ratings against each S+1 game's two rates (games with 10+ pass snaps,
   weighted by snaps). Ratings exist only by season, so this is "does it show up game by game".
3. **All men.**
Intervals are 90%, resampling players. **A claim holds if its interval is above zero**; an interval
with zero is a tie, and the tie goes to the simplest (bar, then one rating, then half, then weighted).
"Better single" = the larger of VOE and WAR inside each resample.

**Can it see it?** Before results: outcomes planted on the real men and ratings (r = 0.35 with VOE,
plus a part only WAR adds) with a true pair advantage of 0, 0.01, 0.02, 0.04, 200 runs each, the
weighted pair refitted on the planted past. Report how often each is found. A test that finds +0.01
under 60% of the time is **blind at that size**, and a tie from it is "couldn't see", not "no".

**How I1674 closes** (it leaves Open either way): weighted pair minus better single, movers. Interval
above zero: **held**. Below: **reversed**. Otherwise: **not shown**, with the size the test could see.

## Causal part
- **Cause or goes together.** Movers are the nearest to an experiment: the man changes, the team
  around him is not the one that made his rating. Teams choose whom they sign, so it is still
  "goes together", with the team's own effect removed from the rating.
- **New team's rush:** team-season change in pressure rate (participation) on the rating-promised
  change from newcomers (share of S+1 pass snaps x pair z, turned into pressure points by past men),
  holding returners' ratings, leavers' ratings and the team's rate in S. 1 = delivered. Unrated men
  count zero. Planted first (slope 1). Shares in S+1 are coaches' choices.
- **F1711 again,** split: odd test seasons (2019, 2021, 2023) and even (2018, 2020, 2022, 2024),
  each alone, with the on/off judge's own code. Repeats if both ratings' parts clear zero in both
  halves. The 2025 read also runs it once on 2025, a season that test never saw.

## Where they disagree
Largest |zVOE - zWAR| among scored men: who was nearer the S+1 outcome, by sack share of his credits,
hurry share of his pressures, snap share, and his team's secondary (its DBs' saved WAR). Descriptive,
picked after the fact, and named so.

## Odds (Claude, before any result)
| Claim | Chance | Middle (80% range) |
|---|---|---|
| I1674: weighted pair beats the better single for movers (as written in IDEAS) | 30% | +0.01 (-0.01 to +0.04) |
| Half pair beats the better single for movers | 30% | +0.005 (-0.01 to +0.02) |
| Weighted pair alone beats the bar for movers | 15% | -0.05 (-0.12 to +0.03) |
| I1800: the pair on the bar beats the bar alone for movers | 35% | +0.015 (-0.01 to +0.05) |
| Game to game, weighted pair over better single | 45% | +0.005 (-0.003 to +0.015) |
| All men, weighted pair over better single | 50% | +0.007 (-0.002 to +0.02) |
| I1801: the new team's rush follows the newcomers' pair rating (slope above 0) | 20% | 0.5 (-0.3 to 1.3) |
| I1802: F1711 repeats in both halves | 35% | each part 0.9 points a spread (0.3 to 1.5) |
| 2025: weighted pair's movers number is above the better single's (point) | 55% | +0.005 (-0.03 to +0.04) |
| 2025: both parts clear zero on the on/off test | 30% | 0.8 points a spread each |
