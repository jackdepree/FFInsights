# Search: rules for I1541, I1520 and I1526 (written 2026-12-26, before any answer)

The shared rules are [`../RULES.md`](../RULES.md). Regular season only, 2016-2024. Ranges are 95%, resampling whole teams or games. No `econml`, `grf` or LightGBM is installed, so the methods are written with scikit-learn: cross-fitted residuals, histogram boosting, and an R-learner forest with honest leaves. **A tie goes to the simple method.** Each position gets its own verdict.

**Planted check, all three.** The size we expect is planted in the real data's shape. Found under 60% of the time: "can't see it", and the answer isn't opened. Nothing planted: false alarms about 5% or less.

## I1541: double machine learning for one back's or receiver's credit
- **Claim:** who gets the ball changes what the play earns, compared with an average man at his position given the ball in the same situation. **What would fool us:** the coach's reasons for picking him that the data lacks (fatigue, matchup, the look he expects), his quarterback, his line.
- **Who:** backs (runs and targets) and wide receivers (targets), apart. Tight ends are shown beside, with no verdict.
- **Method:** points (EPA) of each touch predicted from the situation by boosted trees, 5 folds by game inside each season. Situation: down, distance, field position, score, clock, timeouts, shotgun, no-huddle, offense personnel, box count, run or target, the defense's points a play allowed in earlier games, the passer's points a dropback in earlier games. His rating is his mean of what is left, pulled toward 0 by his touches. Across the whole league one man's chance of getting the ball is near zero, so the second model drops out of this number; it enters the readings below.
- **Simple version:** his own points a touch, pulled toward his position's average. Between them: a linear adjustment for the same situation.
- **Forecast:** next season's points a touch, less that season's position average. Each predictor gets the same three numbers (how hard to pull, slope, level), fit on earlier season pairs only. Targets 2018-2024. At least 30 touches in both seasons; weighted by next season's touches.
- **Deciding number:** % less squared error than his own pulled rate, all players, range by resampling teams. **Held:** range above 0. **Failed:** anything else. Movers (another team next season) are shown apart.
- **Planted:** a world where DML's forecast is better by 0.2% (Claude's middle), built from the two real forecasts and noise, never the real next season.
- **Readings, not deciding:** (a) him against his own teammates: a second model of his chance of getting that team's ball in that situation, then his effect on what is left; (b) on the field or off: the team's points a play, with a model of his chance of being on the field. A man who never leaves can't be rated by (a) or (b).

## I1520: does a star's absence cost more in some situations?
- **Claim:** the gap between a star on and off the field differs by situation. Same man, same game. **Fooled by:** coaches resting him when it matters least, his replacement, the offense's own choices once he is off.
- **Who:** ends and tackles apart (stars: top 40 of each by the season before, as in [`../../../shifts/first_look.py`](../../../shifts/first_look.py)), on pressure per dropback. Wide receivers (top 40 by receiving yards the season before), on the offense's points per dropback. Man-games where he sits 10-60% of the snaps.
- **Method:** outcome and his absence each predicted from the situation (cross-fit by game), demeaned inside the man-game; a forest (honest leaves) finds where the gap is bigger, on 2016-2020 only. Situation: down, distance, field position, score, clock, expected pass rate, shotgun, no-huddle, offense personnel.
- **Simple version:** one flat gap. Also a straight-line version (the gap changing steadily with each situation number).
- **Deciding number:** on 2021-2024, his gap in the third of snaps the 2016-2020 forest ranks most costly, less his gap in the least costly third. **Held:** range on the costly side of 0. **Failed:** otherwise. Also shown: % less error than the flat gap, and ordinary men in the same groups.
- **Planted:** his absence moved around inside each game (so no real effect survives), then the flat gap plus the same again in one situation (third or fourth down): 1.3 points of pressure for linemen, 0.02 points a dropback for receivers.
- **Always reported:** the groups the forest finds, in football words, from 2016-2020, even if they fail.

## I1526: a wide search for conditions on a man's own stops, sacks and hits
- **Claim:** something known before the snap changes how often a man makes a stop, sack or hit, against himself the same season. **Fooled by:** replacements (a teammate off means another on), a coach using him differently.
- **Who:** ends, tackles and off-ball linebackers apart. 300+ snaps in the season.
- **Conditions:** down, distance, field, score, clock, offense personnel, shotgun, no-huddle, home, the offense's earlier strength, the team's best run tackle or best rusher on the field (by earlier seasons). Never the man's own alignment, and never the box count.
- **Method:** every condition and every pair of two, inside man-season and the same set of front teammates (conditions about teammates excepted). The best on 2016-2020 for each position is carried to 2021-2024. Depth-2 boosted trees can't find a pair this exhaustive list misses.
- **Added before I1526 was run (no result of it seen):** what the situation itself gives every man is taken out first (boosted trees on down, distance, field, score, clock, personnel and shotgun), or third-and-long would "change stops" for everyone. Teammate conditions compare the same man in the same game.
- **Deciding number:** the carried condition's score on 2021-2024, against the 95th percentile of the best score from the same search run on shuffled data (one bar for the whole list). **Held:** above it.
- **Planted:** a pair that lifts a man's plays 3.6% (H356's size) when both hold. Found means that pair, or one of its halves, clears the bar.
