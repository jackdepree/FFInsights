# The three complex causal tests (2026-12-26)

**In short:** none of the three answers was opened. Each test first had to find a fake effect of the size we expected, planted in the real data, and none could. So we don't know whether these methods are right about football. We do know how big something has to be before they can see it. Rules, committed first: [`TESTS_RULES.md`](TESTS_RULES.md).

| Test | Size we expected | Found | What it could see |
|---|---|---|---|
| **I1541**, double machine learning for a back or receiver | 0.2% less forecast error | backs 7%, receivers 6% of the time | Even if its forecast were exactly right: backs 38%, receivers 16% |
| **I1520**, a forest on a star's absences | his gap doubled on 3rd and 4th down | ends 6%, tackles 10%, receivers 3% | Three times that: ends 85%, tackles 92%, receivers 10% |
| **I1526**, the wide search | a pair that lifts a man's plays 3.6% (H356's size) | ends 14%, tackles 0%, linebackers 0% | A pair of 10.8%: 72% to 98% |

The bar to open was 60%.

## I1541: one back's or receiver's credit
The method predicts each carry or target from the situation (down, distance, field, score, clock, personnel, box, defense, passer), and credits the player with what is left. Tested against his own points a touch pulled toward average, on next season, 2018-2024: 473 pairs of back seasons (117 movers), 570 receiver pairs (118 movers). [`i1541.txt`](i1541.txt).

- **It mostly agrees with the plain number.** The two ratings correlate 0.95. So the most it could ever cut forecast error is small: backs 2.0%, receivers 0.7%, tight ends 3.2%.
- **Next season is too noisy to see a gain that small.** Nothing planted gave false alarms 2% to 5% of the time.
- **Not opened:** the gain itself, movers apart, the seasons, the fake change, and the two other readings (against teammates; on the field or off). `i1541.py --open` would print them. Running it now would break the rule, and a result either way couldn't be trusted.
- **A second build** ([`rebuild_i1541.txt`](rebuild_i1541.txt)) gets the same ratings (correlation 0.99) and much the same ceiling (1.8% on a rougher split). Its first try left out the passer and agreed less (ceiling 0.2%): the ceiling depends on what counts as "situation".

**What it does to the backs, 2021-2024** (a description, not a test; points a touch against the average back, rank of 53 backs with 400+ touches):

| Back | Plain | Situation held | Against teammates | Team with and without him |
|---|---|---|---|---|
| James Conner | 5 | **1** | 6 | 4 |
| Derrick Henry | 6 | 3 | 12 | 8 |
| Christian McCaffrey | 4 | 4 | 3 | 9 |
| Saquon Barkley | 29 | 25 | 7 | 14 |
| Austin Ekeler | 13 | 34 | 2 | 49 |
| Josh Jacobs | 34 | 43 | 25 | 34 |
| Alvin Kamara | 39 | 46 | 16 | 23 |

- **Holding the situation doesn't lower Conner,** whom the CEO thought too high. It raises him. These are points a touch, not WAR, and none of it is tested.
- **Who you compare him with moves a back more than how clever the method is.** Barkley goes from 29th to 7th against his own teammates.

**What it can't fix:** the coach's reasons we don't see (who is tired, the matchup, the look expected), and men who never leave the field. 62 receiver seasons had the man on for 90% or more of team plays, so there is nothing to compare him with.

## I1520: is a star missed more in some situations?
Same man, same game, with him on and off, stars set by the season before. The forest learned on 2016-2020; 2021-2024 was for checking. [`i1520.txt`](i1520.txt).

- **A star's flat gap is real and was already known** (F1190): in 2016-2020 about 1.7 points less pressure with an end off, 1.2 with a tackle off, and 0.023 points a dropback lost with a top receiver off.
- **Splitting it is too thin.** Comparing one third of dropbacks with another, 2021-2024 reads each difference only to about ±2 points of pressure, more than the whole gap. A second route with no forest agrees: a true difference of 1.3 points would be found 23% to 29% of the time ([`rebuild_i1520.txt`](rebuild_i1520.txt)).

**The groups the forest found, 2016-2020. None is confirmed, and each may be noise:**
- **Ends:** almost no difference. About the same 1.6 to 1.8 points in every down, distance and score.
- **Tackles:** missed more when the offense is behind or close (1.2 to 1.4 points) than well ahead (0.7), and more with the quarterback under center (1.6) than in shotgun (1.1).
- **Receivers:** missed more when the offense is ahead, likely to run, under center, short of distance or in the red zone (about 0.03 points a dropback); least in the last five minutes (0.006) and when far behind (0.015).

## I1526: the wide search
About 220 to 240 conditions and pairs known before the snap, for ends, tackles and linebackers, on 1.5 million player-snaps. The best on 2016-2020 had to beat one bar on 2021-2024. [`i1526.txt`](i1526.txt).

- **It can't find a pair the size of H356.** It finds pairs about three times that size.
- **Not opened:** no real search was run.
- **False alarms** read 9% in 100 runs, above the 5% aimed for. The bar was set at 5% in a separate 200.
- **A rough second route:** for one pair covering a tenth of an end's snaps in 2021-2024, the noise is about 2% of his rate, so 3.6% sits under two noise widths. This is arithmetic, not a second build.

## Changes made after the rules were written
Both before any real answer.
- **I1526:** what the situation itself gives every man is taken out first (added to the rules and committed before the first run).
- **I1526's shuffle** first moved outcomes around inside each game. That left real game-level things, such as home field, in the "nothing there" runs, and the bar came out at 5.76. It now flips the sign of each team-game's result, and the noise is counted by game. The bar is 2.04. The verdict is the same with either.

## The case against
- **"Can't see it" may be my design, not the data.** A test on single plays, or a model sharing strength across positions, could be sharper. The planted sizes are also my choice. For I1520 the rules planted a football size (a gap that doubles, already large), not Claude's 0.1% of forecast error as the shared rules ask; a smaller one would be seen even less.
- **I1541 was judged on next season only,** the charter's forecast target. A method can describe one season better and still not be seen to forecast.
- **No true causal forest or double-ML library was installed.** These are hand-built from scikit-learn: cross-fitted residuals and honest trees.
- **The coach still chooses.** Even a found effect would mix in why the man was on or off.

## The CEO's doubt: can't complex methods find complex interactions?
They can, when the thing is big enough: planted in our own data, the wide search found a two-condition effect of about 11% most of the time, and the forest found a star's gap that was four times as large on late downs. What they couldn't do is see effects of the size football has shown us so far. A pair worth 3.6% of a man's stops, a gap that doubles on late downs, or a 0.2% better forecast all drown in the noise of nine seasons. A plain method faces the same noise, and a complex one must also search many places, which raises the bar it has to clear. So the fair answer is neither "complex methods don't work" nor "they found nothing there": with free play-by-play from 2016 on, we can't yet tell, and only large, simple things stand out. More seasons would help slowly. A sharper measure of what each man did on a play, or changes that football makes by accident (injuries, as in F1190), would help more.
