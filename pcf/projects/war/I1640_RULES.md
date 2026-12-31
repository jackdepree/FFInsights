# I1640: hold the opponent step's weight back on few seasons. Rules, written before running

2026-12-28. One try. **2019 and 2021 suggested the fix** (F1635, F1636), so a pass that rests on them is weaker proof than usual.

## The formula
For a forecast season s, with S = s - 2018 earlier seasons of saved forecasts:

    forecast = w * (step with the opponent) + (1 - w) * (same fit without the opponent)
    w = S / (S + K)

- "With the opponent" is today's step (actual on the unit's own forecast, the opposing offense's and, from 2020, the opposing quarterback's value). "Without" is actual on the unit's own forecast alone, same training rows. Blending the two scales the opponent weights by w and keeps the level right.
- **K is chosen for each season on earlier seasons only:** the value among 0, 0.25, 0.5, 1, 2, 4, 8 with the least defense squared error over the step seasons before s, each forecast walked forward. A tie takes the smaller K.
- **2019 has no earlier step season:** K = 1, fixed here (half weight).
- Defenses only, as today. Offenses, 2018, player values and the board don't change.
- Nothing else is tried: no other formula, no other grid.

It is applied to the saved runs' `own` forecasts (version 8: `87e1a3b2d8f4459b8435c795aff3d400`; version 7: `2793e2786d7645f1a76142f18ca3629c`). Check first: today's step on those inputs gives back the saved forecast.

## Can we see it? (before any score)
The expected gain is +0.3% of defense squared error against version 8, 2019-2024. Plant it: keep the two forecasts' actual differences d; make worlds where actual = version 8 + a*d + noise, the noise being version 8's misses with signs flipped by team-season, and a set so that the expected gain is 0.3%. Found = the 90% interval (teams resampled) is above zero. 500 worlds. **Under 60% found: report the comparison with version 8 as "can't see it".**

## Compared
Squared error, teams resampled, 90%, by season, 2018-19 and 2020-24; defense and offense:
1. version 8 with the change against version 7 (**the decision**);
2. version 8 with the change against version 8;
3. version 7 with the change against version 7 (is the gain about VOE at all?).

## Pass
Version 8 with the change is not clearly worse than version 7 (interval not wholly below zero) on defense in 2018-19 and in 2020-24, and not clearly worse on offense in either. The offense is version 8's, unchanged by this, so its part is already known (it passes).

## Claude's odds
| Claim | Odds | Size |
|---|---|---|
| It passes | 15% | |
| It beats version 8 on defense 2019-2024 (interval above zero) | 35% | middle +0.3% (80%: -0.3 to +1.5) |
| Defense 2018-19 against version 7 is no longer clearly worse | 45% | |
| Defense 2020-24 against version 7 is no longer clearly worse | 20% | middle -0.4% (80%: -0.6 to -0.1) |
| The planted +0.3% is found at least 60% of the time | 35% | |
| The same change also gains on version 7 (at least as much in the middle) | 25% | |
