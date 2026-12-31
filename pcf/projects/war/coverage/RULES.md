# Coverage and sacks: rules before any answer (I1599, I1621, H400-H404, I1620, H399, I1597, H394)

2026-12-28. Committed before any outcome is opened. Confidences and sizes are the rows' own ([`../../HUNCHES.md`](../../HUNCHES.md), [`../../IDEAS.md`](../../IDEAS.md)). One try each. No change to `src/`. Free cached data only. Explore on 2016-2024; 2025 is closed and 2026 is not read by any test.

**Seen before writing:** column names; how often the on-field list, coverage call and time to throw are filled (all targeted throws have them); every Pro Football Reference (PFR) defender id maps to a roster id; position labels on the field; depth charts rarely say left or right corner in recent years. No rate, correlation or result.

## Shared rules
- **Plays:** regular season, dropbacks (sacks and scrambles included), no two-point tries, no nullified plays. A **throw** has a targeted receiver and is not a sack.
- **Coverage snap:** a dropback with the man on the field. **Corner / safety / rusher:** his most common on-field position that season (CB; FS or SS; DE, DT, NT or OLB).
- **Defender totals:** PFR's game line (`pfr_week_def`): targets, completions, yards, touchdowns.
- **Samples:** season pairs s to s+1. Corners and defensive backs: 200+ coverage snaps in both, 2018-2024. Rushers: 200+ pass snaps in both. **Mover:** main team differs. Values are taken from their season-and-position mean.
- **Forecast tests:** least squares on earlier pairs only (test s = 2020-2023). Gain = share of squared error removed against the named baseline. 95% range by resampling players; the 80% range is shown beside it.
- **Verdicts:** **held** = 95% range wholly above zero. **Failed** = the 80% range's top is below half the planted size. **Unclear** = anything else.
- **Can we see it (W74):** plant the expected size in the real data, 200+ times. Under 60% found under the "held" rule: "can't see it", and the real answer is **not** opened. A plant of nothing should pass at most about 5%.
- **Gain plants:** the made-up truth sits on the line between the baseline forecast and the new forecast, so the new one removes exactly the planted share; the baseline's real misses are kept with random signs by player.
- Every deciding number is rebuilt by separate code.

## I1599: the throw table (2018-2024)
- **Each throw** gets a chance for each of the 11 defenders on the field.
- **First guess:** a weighted choice (conditional logit) from position by depth, side and receiver position; the defender's side and throw rate **from other games**; and the names in the play-by-play. Weights are learned on throws with a pass defended or interception, never from the game being guessed (games cut into 10 folds).
- **Tackler:** not proof. His weight on a completion is chosen by how well the guess predicts defender-game completion totals before those totals are used.
- **Totals:** within each game the chances are adjusted until each defender's targets, completions, yards and touchdowns match PFR as nearly as the play-by-play allows.
- **How often tackler and charged man differ:** a hard lower bound from the totals (catches a man tackled beyond those charged to him), and the table's own estimate.
- **Grade:** hide every pass-defended or interception name in a game, guess each from the rest, one fold of games at a time. **Right** = the top guess. **Plain guess:** a throw to a back or short middle goes to the busiest linebacker; deeper middle to the busiest safety; left or right to the corner whose side (other games) fits best.
- **The deciding number:** top-guess accuracy. The bet holds at **70%+** and above the plain guess (95% range by game). Planted: Claude's middle, 66%, against the plain guess.
- **Said with the number:** these throws are incompletions where a man reached the ball. They are not a fair sample of the others.

## I1621: what is a right answer worth?
- **Named throws** 2018-2024: the pass-defended or intercepting man on incompletions, the solo tackler on completions, treated as true for this exercise.
- Make a share right (60, 70, 80, 90%); move the rest to another man on the field, drawn from the table's own chances. 200 scrambles.
- Season-to-season repeat of corners' named target rate and yards per coverage snap at each level.
- **Deciding:** the lift in repeat from 70% to 90% right. **Hand charting is worth starting** only if the lift is **0.05 or more** (the row's bet) for target rate or yards per snap, with its 95% range above zero. Planted: +0.04.
- Said beside it: PFR's totals already give each corner's season target rate and yards per snap, so better per-play guesses can only change **splits** of them.

## H400: rarely thrown at means covering well
- **Avoidance** = targets per coverage snap minus expected. Expected = the league's corner throw rate for each snap's coverage call, times the habit of that quarterback and offense (their rate at corners in other games, pulled toward the league). Signed so that higher = thrown at less.
- **Deciding:** next season's PFR **yards per target** (targets taken out), baseline = this season's yards per target; does adding avoidance help? Planted **+1%** gain.
- Beside: pass defense next season with him on (dropback EPA); movers apart; the version with the team's other corners' avoidance taken off; the same-season link.

## H401: man avoidance is the corner's, two-high zone the scheme's
- Man: cover 0 and 1. Two-high zone: cover 2, 4, 6 with a zone call. Targets by call come from the table. Equal snaps per corner-season (the larger cut at random); 60+ snaps of each in both seasons.
- **Deciding:** repeat (s to s+1) of target rate in man minus in two-high zone. Planted **+0.05**, in the real data with each corner's call labels shuffled first. Movers apart.

## H402: a checkdown is a mark for the corners and safeties
- Checkdown: a throw to a back 0-5 yards past the line, not a flagged screen ([`../checkdowns/RULES.md`](../checkdowns/RULES.md)).
- Rating: minus PFR yards per coverage snap. Credit: each checkdown split equally over defensive backs on the field, minus the quarterback-and-offense habit (other games), less under pressure at 2.5 seconds or quicker. Size and discount chosen on earlier pairs only.
- **Deciding:** change in next-season correlation, rating with credit against without, all defensive backs; movers apart. Planted **+0.01**.

## H403: a throw after a long hold follows the corner less
- Targets per coverage snap, from the table, split at 3.0 seconds to throw. Quick targets are thinned at random so both sides have the same league count.
- **Deciding:** repeat of the quick rate minus repeat of the long rate. Planted **+0.05**, label-shuffled first. Movers apart. Whether leaving long ones out helps a forecast is read only if the gap can be seen.

## H404: top corners show in yards per snap and completion over expected
- Completion over expected = PFR completion share minus the mean completion chance of the throws the table charges him.
- **Deciding:** next season's pass defense with him on. Forecast A: VOE's cover value and WAR's defense value of season s. Forecast B: yards per coverage snap and completion over expected. Gain of B over A. Planted **+0.7%**.
- Beside: A plus B over A; movers; how each of the four numbers repeats.

## I1620: the plain twin
- Expected target rate = the league's rate for each snap's coverage call and time-to-throw band. **Deciding:** next season's plain target rate, forecast from this season's (rate minus expected) against from the plain rate. Planted **+0.5%**. Movers apart.

## The team apart from the man (H400, H404)
- **Movers**, as above.
- **Games he missed:** for a corner with last season's number, the team's dropback EPA allowed in games without him minus with him (3+ and 6+ games), against that number. It is a second look, not a verdict. Planted: a correlation of 0.10.

## Sacks (2016-2024)
- **H394:** sack on "pass nearly certain" (nflverse pass chance 0.8+; 0.86 beside), holding quarterback-season and defense-season fixed. **Deciding:** extra sacks per 100 dropbacks. Planted **+1.0**. Range by game.
- **I1597:** each rusher's sacks minus what the situation gives (down, distance, pass chance, blitz; league rate per rusher on the field). **Deciding:** next season's sacks a pass snap, baseline = sacks, hits and PFR pressures; new = the adjusted sacks in place of plain sacks. Test s = 2020-2023. Planted **+0.4%**.
- **H399:** two splits: blitz (5+ rushers) against not; pass 0.8+ against not. Equal snaps per rusher-season; 60+ of each. **Deciding:** gap in season-to-season repeat of adjusted sacks between the two kinds, either direction. Two splits, so each needs a 97.5% range clear of zero. Planted **0.05**, label-shuffled first. The forecast by kind is read only for a split that shows a gap.
- **Not visible:** time on a sack (missing on 97%+), who rushed (the on-field front is the stand-in).

## Pilot sheet
40 throws, 2024 regular season (2026 has no cached on-field list, so the table can't guess it): the 32 where the table's chances are most spread (at most 2 a game) and 8 at random, shuffled. The table's guess goes in a separate key file.

## What this can't show
No player positions or routes, so nothing says who was near the receiver. PFR's charging is itself a charter's judgment. A throw's split (call, time) is only as good as the table's guess, and H401 and H403 lean on it most.
