# Spot-check: the wind bet (I194), environment's build

> The CEO's pick, 2026-11-28: "spot check ... wind bet for environment". The build's claim (RESULTS.md, F151): the under, where the linear tax's total sits 1.5+ points below the closing total, won 65 of 108 in 2016-2024 (60.2%; 90% 52.3% to 67.6%), against 52.4% at −110. The straight-line tax didn't ship for totals: the close ships, so the bet is read from an unshipped rung.

## Odds, written before the spot-check ran (Claude, 2026-11-28 11:00 local; the check ran at 11:01)

The questions, and what I expect:

| # | Question | Claude's odds | Size (middle, 80% range) |
|---|---|---|---|
| 1 | **The forecast seasons alone** (2022-2024, where the bet reads the archived forecast rather than the observed weather): the record is above 52.4% | 45% | about 53% of about 19 bets (35% to 70%) |
| 2 | **The forecast's miss added** to the 2016-2021 stand-in rows (5 draws): the record stays above 55% | 50% | about 56% (52% to 61%) |
| 3 | **The close alone** (no model: the under in every outdoor game with a 15+ mph forecast): above 52.4% | 65% | about 58% of about 110 (52% to 64%) |
| 4 | **The weather drives the bets:** at least 80% of the 108 have a lean whose weather part (wind, cold, rain) is at least half of it, rather than dome, rest or prime time | 70% | |
| 5 | **No bunching:** no single season holds more than 25% of the bets, and no single stadium more than 15% | 60% | |
| 6 | **Leave one out:** dropping any one season keeps the record above 55%; dropping the top stadium keeps it above 55% | 70% | |
| 7 | **The real price:** with nflverse's own under prices (not −110), the bets still return more than they cost | 55% | about +10% a bet (−5% to +20%) |
| 8 | **ESPN BET's close** on 2022-2024: the record against it is within 1 bet of the record against nflverse's close | 75% | |
| 9 | **Thresholds:** the record rises with the edge (1.0 → 1.5 → 2.0 → 2.5) without a reversal | 50% | |

**What would change what ships:** nothing here can make the tax ship for totals (that is the no-noise target's walk, which didn't clear). The spot-check decides whether the wind bet stays a discovery claim worth the 2026 paper test (I211), and whether the paper bet should read the model's lean or the simpler close-alone rule.

## What came out (2026-11-28 11:01; [`explore/spot_check_wind_bet.py`](explore/spot_check_wind_bet.py), [`.txt`](explore/spot_check_wind_bet.txt))

The build's record reproduces exactly: 65 of 108, 1 push.

| # | Question | Result | Odds scored |
|---|---|---|---|
| 1 | Forecast seasons alone | **2022-2024: 10 of 18 (55.6%; 90% 36.9% to 72.8%).** The stand-in seasons: 55 of 90 (61.1%) | held (45%); the size inside its range |
| 2 | The forecast's miss added | 5 draws: 55.0% to 63.2%, mean **59.8% of about 106 bets** | held (50%); the size inside its range (at its top) |
| 3 | The close alone, 15+ mph | **59 of 108 (54.6%; 46.7% to 62.3%).** It is weaker than the model's lean, and 7 of 15 in 2022-2024 | held (65%), barely; the size inside its range |
| 4 | The weather drives the bets | **All 109 bets'** leans come mostly from wind, cold and rain (median share of the lean 1.84: the other terms push the other way). 107 of 109 are outdoors at 10+ mph or in rain; none are in domes | held (70%) |
| 5 | No bunching | **Largest season 20%** (2020, 22 bets); **largest stadium 14%** (Cleveland, 15); 24 stadiums | held (60%), Cleveland close to the line |
| 6 | Leave one out | **Dropping any one season: 58.8% to 62.1%.** Dropping Cleveland: 59.6%. Dropping the top three (Cleveland, Jacksonville, Baltimore): 55.4% (41 of 74) | held (70%) |
| 7 | The real price | **+0.172 units a bet** at nflverse's own under prices (median −105 before 2023, −110 from 2023); +0.148 at a flat −110. 2022-2024: +0.066 | held (55%); the size above its range |
| 8 | ESPN BET's close | On the 13 bets that have one, graded against ESPN BET: 7 of 13, against nflverse's 7 of 12 and 1 push (the push became a loss). Chosen and graded on ESPN BET's close: 11 of 18 (61.1%) | held (75%) |
| 9 | Thresholds | 1.0+ 56.8%, 1.25+ 56.8%, 1.5+ 60.2%, 1.75+ 63.5%, 2.0+ 67.2%, **2.5+ 62.5%**, 3.0+ 66.7% | failed (50%): it rises, but not without a reversal |

**Score:** 8 of my 9 bets held at odds averaging 60%. I was under-confident about how well the record holds up.

**Found along the way: the rain rule is as strong as the wind rule, and holds in the forecast seasons.**
- The under in every outdoor game with 0.02+ inches an hour won 69 of 109 (63.3%; 55.5% to 70.5%), +0.237 units a bet at nflverse's prices.
- On the forecast seasons alone (2022-2024), with the forecast's own rain, it won 16 of 24 (66.7%).
- The model's straight-line rain term charges about 1.5 points beyond the close at 0.05 in/h. The rule suggests the miss is in *whether* it rains more than how much. That is I212's claim, now with an in-sample read.

## The verdict

**The wind bet holds up as a discovery claim, and nothing that ships changes.**
- **It isn't an artifact of the observed weather:**
  - the forecast's own miss leaves it at about 60%;
  - the forecast seasons alone are 10 of 18.
- **It isn't one season, one stadium or the −110 assumption:**
  - leaving any one season out keeps it at 58.8% or more;
  - leaving Cleveland out keeps it at 59.6%;
  - the real prices make it better, not worse.
- **It is the weather, not the schedule terms:** every bet leans on wind, cold or rain.
- **It is still small and in sample:**
  - 108 bets over nine seasons, an interval that only just clears 52.4%;
  - three thresholds were reported;
  - the 2022-2024 forecast seasons hold only 18 bets.

**What ships: unchanged.** Totals ship the close, because the straight-line tax didn't clear the no-noise target on squared error (+0.50%, −0.25% to +1.22%). Squared error over all 2,367 games and an under bet on 108 of them are different questions, and the brief's target is the first. The bet stays discovery until 2026 tests it out of sample.

**For the 2026 paper bet (I211):**
- **The rule:** the model's lean (the under at 1.5+ below the line) is the bet, as I211 names it.
- **Shadow records:** the simple close-alone rules (15+ mph; 0.02+ in/h of rain) are recorded beside each bet, unscored until the season ends, so the two can be compared without choosing after the fact.

**What would change the answer:** a 2026 record under 50% on 20+ bets, or the morning-of forecast keeping less than half the archived forecast's lean (I211's second bet).
