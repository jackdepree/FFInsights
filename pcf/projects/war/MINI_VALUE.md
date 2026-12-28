# A mini value inside WAR, in place of VOE (I1598)

The CEO, 2026-12-28: "I would be interested if we could fill in that gap with something simple, like a mini VOE model. It's not exactly VOE, but it kind of serves the same purpose. And so we would keep the two experts separate."

## Rules, written before the test
- **What it is:** each passer's, receiver's and runner's points a play against the average for that job that season, from WAR's own plays. Seasons count 1, 0.5 and 0.25; the rate is pulled to average by 150 plays. No situation adjustment, nothing read from VOE, offense only. The 150 is a round number and is not tuned.
- **Where it goes:** the slot VOE's column holds in the weekly forecast (offense, and through it the opponent step).
- **Test:** version 7 against version 7 with the swap, 2020-2024, teams resampled.
- **It passes** if on both offense and defense the 90% range stays above -0.25% (the rule dropping VOE failed).
- **One try.** No second version is tuned on these seasons.
- **Already seen:** no VOE costs the defense 0.48% (0.17 to 0.80), mostly 2021, and a true 0.25% loss passes this rule 8% of the time.
- **Claude's odds:** 45% it passes. Middle for the defense -0.10% (80% -0.40 to +0.15).
