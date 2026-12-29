# The on/off judge (I1547): rules, written before any result was opened

2026-12-28. Question: when a man leaves the field, does his job's result drop by as much as VOE and WAR say? Seen before this file was committed: column names, row counts and the unit conversions below. No outcome has been split by on and off. Code: [`build.py`](build.py) (tables), `judge.py` (tests). Claude's odds, written before (IDEAS row I1547): 35% that the value sizes the drop at 3 or more of 6 jobs; middle 2 of 6 (80% 1 to 4).

## Seasons and ratings
- **Test plays: 2018-2024,** regular season. WAR's saved history starts with 2017's values, so 2017 plays have no WAR rating from before; both models use the same plays. 2016-2017 serve ratings and conversions only.
- **Rating:** the season before only. **VOE:** version 3 (run `dbad2fdd4a5d4363808b90ba7ce8955f`), the job's shrunk value per chance. **WAR:** version 7 (run `2793e2786d7645f1a76142f18ca3629c`), `forward_points / plays`: its sized EPA over replacement per snap, its own claim of what the team loses. `season_points / plays` (not sized) is a labelled second reading.
- **The man who sits** needs both ratings: WAR 200+ snaps, VOE 50+ chances (receivers 30+ targets). Tackles: WAR only.
- **His replacement:** the pool men who play more on his off plays than on his on plays, weighted by that excess. Unrated: replacement level (WAR 0; VOE the 25th percentile of the season's rated men).
- **Gap** = his rating minus his replacement's.

## The six jobs
| Job | The man | Pool | His job's result (better for his team) | Plays | Unrelated group (must read zero) |
|---|---|---|---|---|---|
| Pass rusher | DE, DT, NT, OLB | front and off-ball LB | pressure (more) | dropbacks | yards on designed runs |
| Tackle (WAR only) | T, OT, LT, RT | all linemen | pressure allowed (less) | dropbacks | yards on runs to the other side of the line |
| Corner | CB with a known side | CB, safeties | share of throws to his side (fewer); second: their depth (shorter) | throws | depth of throws to the far side |
| Receiver, tight end | WR, TE | WR, TE | points (EPA) a throw (more) | pass attempts, no sacks | yards on designed runs |
| Back | RB | RB, FB | yards a carry (more) | designed runs, no QB scrambles | depth of throws |
| Run defender | DE, DT, NT, OLB, ILB, MLB, LB | the same | yards a run (fewer) | designed runs | depth of throws |

- Yards are clipped to -5 and 20. Pressure: every sack counts as a pressure in all years (F34 leaves the flag blank on sacks before 2023); other blank flags are dropped.
- **A corner's side** is not in the free data. It is taken from the season before: 8+ pass plays credited to him (broken up or tackled) with 65%+ from one side. Men without one are out. This is a weak stand-in.
- The rusher's and tackle's unrelated groups are not perfectly unrelated (a rusher plays the run too). A non-zero there is a flag, not a proof of error.

## Putting a rating in the result's units
Fit on the seasons before the test season only (2016 to s-1).

| Job | VOE gap becomes | WAR gap (EPA a snap) becomes |
|---|---|---|
| Rusher | x pressures per credited sack or hit (about 1.5) | / EPA lost a pressure (about 0.48) |
| Tackle | none | / EPA lost a pressure |
| Run defender | x yards a tackle for loss is worth against other runs (about -6.7) | / EPA a yard on runs (about 0.12) |
| Receiver | expected points a target, x his targets per pass attempt on field last season | x snaps per pass attempt (about 1.8) |
| Back | yards over expected a carry, x his carries per run on field last season | x snaps per run on field / EPA a yard |
| Corner | **no honest conversion: rank order** | the same |

**Assumptions, said plainly:** WAR's value is in points, so turning it into pressure or yards assumes all of it shows there. That is generous to a rusher or run defender and crude for a tackle. A slope far from 1 can be the conversion's fault; the rank-free comparison below doesn't depend on it.

Corners: the gap is turned into normal scores within a season, spread 1. The slope is then "result units per one spread of rating", with no meaning for 1.

## The test
- One row per play, for men who sat 2+ plays between their first and last snap and were on for half or more.
- **Held:** the man and the game (compared only with himself that day), down, distance, third and long, field position, score, clock, and the other side's package (RB, TE, WR for defense jobs; DL, LB, DB for offense jobs).
- result = man-game + b0 x off + **slope** x (off x predicted change) + the held things. The predicted change is the converted gap, signed. **1 = the rating sizes the drop; 0 = says nothing; under 1 = too big.** b0 (what sitting does whatever his rating) is reported.
- **Range, 90%:** estimate +/- 1.645 x the larger of (a) errors clustered by man and by team-game, two ways, and (b) the spread of 200 runs with ratings shuffled among men of that job and season.
- **VOE against WAR:** same men and plays. Slopes per one spread of each gap, and their difference with its range (paired errors). Also the plain difference of the converted slopes. A winner is named only if the per-spread difference's range clears zero.
- **Combine:** both in one model. It says more only if the second one's own range clears zero with the first in.

## Planted sizes and what opens a result
- **Planted:** ratings shuffled among men (no real link left), then an effect added. **Sized jobs: slope 1.** **Corners:** 1.0 point of throws to his side per spread of gap; depth 0.3 yards.
- 200 runs each. **Opens only if found (range above zero) in 60%+ and false alarms with nothing planted are 15% or under.** Otherwise "can't see it": no estimate is printed for that job and model.
- Unrelated groups are read after, per spread of gap.

## Verdicts (main design)
- **Sized:** range clears zero and holds 1. **Too big:** clears zero, all under 1. **Too small:** all over 1. **Nothing shown:** range holds zero (if it also leaves out 1, **say it's too big**). Corners: **right way** if the range is above zero.
- **The job counts for the odds** when either model is sized (corners: right way). Counted per model too.
- A non-zero unrelated group marks the job **flagged**.

## Second readings (labelled, own planted check; they don't change the main verdicts)
1. **Left hurt:** off = all plays after his last snap, 10+ left, and he misses the next game or is on its injury report. On = the plays he was on before. Same held things.
2. **Whole games missed** (F743): man-team-season held; off = a team game he didn't play, on = plays he was on in others. Plus the fake-date version: the game played just before each miss marked as missed (misses dropped).
3. WAR not sized (`season_points`).

## How independent the two are
VOE is an input to WAR's weekly forecast, **not** to the player values tested here: WAR's values come from EPA a touch and EPA plus-minus. Two ties remain: for DL and LB, WAR adds a hit-or-sack term made of the same events as VOE's rush value; and both read the same plays.

## Limits
Coaches choose when a man sits (the injury reading only helps). The replacement is picked by coaches too. Participation says who was on the field, not what he did.
