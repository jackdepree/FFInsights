# What not to do

What failed, and why. Read it before proposing or designing anything. The CEO asked for it on 2026-12-24: "This will help us remember what fails and why."

**A line here isn't a ban.** It means: say what's different this time, or don't start. Keep it to about one page. Each retro adds what failed and removes what a later result overturned.

## Football ideas that keep failing

| Don't expect | What happened | Why |
|---|---|---|
| "A matters only when B" to pay | 2 of 33 held from retro 6 to 8; 1 of 8 since retro 13 | Splitting the data leaves too little to see, and plain A already carries most of it |
| One more stat to improve a forecast | 4 of 41 held. Two dozen small inputs added nothing to receiving yards (F1002) | Playing time and volume already hold it |
| A new team stat to beat Elo or the closing line | None has paid at the margin since retro 7 | They already know it |
| One lineman's numbers to follow him | Movers keep -5% to 15% (F446) | The line works as a unit, and free data names no blocker (F507) |
| Past efficiency to forecast next week | A single game is mostly noise (F414) | Role repeats; results per touch barely do |
| Clutch play, or touchdowns above expected, to repeat | Clutch doesn't (F3); players keep about a tenth of the touchdowns (F64) | Mostly luck |
| A bad month to have a football reason | Good offenses' worst months match random order (F1023) | We pick the month because it was bad |
| Trust or shared reps to raise efficiency | +0.007 points a target after 50 throws (F1024) | It changes who gets the ball, not how well it goes |
| A fill-in to inherit the star's level | He plays like himself (F1010) | The role passes on, the skill doesn't |
| A pass rusher's finishing (sacks per pressure) to repeat | 0.07 inside a season, 0.01 across an edge rusher's career (F1956, F1942) | A sack also needs the quarterback and the coverage |
| Single absences to size a player's worth | 16 of 23 cause ideas since retro 16 couldn't tell | Too few clean games. Swaps inside one game settle more |
| Simple angles to beat player prop lines | 35 tries, none held on the next season (F993) | The price has them |

## Modelling mistakes

- **Don't reach for a complex model first.** It usually ties the simple one (F46, F79).
- **Don't throw plays away.** Dropping garbage time forecast teams 4.6 to 7.1% worse than using every play.
- **Don't use raw rates.** Pulling them toward the position's average won for 14 of 15 traits (F110).
- **Don't trust a tiny gain from an exploration.** Gains under about 0.3% came back as ties or losses.
- **Don't trust the best of many tries.** The best of 22 designs gained 2.8% in the search and lost 0.6% on new seasons (F1013).

## Testing mistakes that fooled us

- **Filling missing values with zero.** It made a gate look passed in the search loop's first lap.
- **Holding still the thing you're testing.** A quarterback's lift read as zero because the test kept the quarterback the same.
- **Letting a league trend pose as a trait.** A coach trait looked 11% better; without the trend it was worth nothing (F728).
- **Shuffling in a way that keeps the signal,** or can never fail. This turned up in three retros. Plant a known effect and check that the test finds it.
- **Shuffling weeks across the event.** Weeks after an injury carry its damage, so the shuffled answer looks as big as the real one (H335). Shuffle only what came before.
- **Reading "we couldn't see it" as "it isn't there".** Say how small an effect the test could have found.
- **Calling "goes together" a cause.** Look for a time football changed one thing first (W72).
- **Judging one absence or firing by the team's points.** Clean cases are too few and too noisy (two methods, 0 kinds of change passed). Teams that fire a coach were already sliding. Measure something close to the player's job.
- **Leaving row order to chance.** The same code gave different answers on each run (F941).

## Ways of working that didn't pay

- **An open-ended search loop:** three laps, about $27 at list prices, no new gain that held. Parked.
- **A brain page without sizes:** its readers forecast no better than readers with nothing (retro 15). Put a number and the kind of evidence on every link (W71).
- **Follow-up ideas born inside a night batch:** 0 of 15 paid over four batches.
- **Finishing a gain and not connecting it:** the quarterback rushing gain sat unused (F974, now N28).

## When a dead idea deserves another try

**Making players add up to their team looked dead** (F483). The cause was a wrong definition, not the football (F498). Rebuilt, it became our largest shipped gain (F1050). Retry when:
1. the failure traces to a mistake in the test,
2. new data shows what was hidden before, or
3. the first test was too weak to see the effect.

A new name for the same idea isn't a reason.
