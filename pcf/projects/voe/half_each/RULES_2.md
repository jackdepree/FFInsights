# VOE version 4, second try: half each, the average quarterback at zero (2026-12-29)

Written and committed **before any value or check result of this version was opened**. The first try's [`RULES.md`](RULES.md), [`RESULTS.md`](RESULTS.md) and verdict stand as they are.

The CEO, 2026-12-29, as passed on by the strategy chat: "Yes retry half each with the average qb set back to zero."

## The version
- A targeted pass is split half and half, as in the first try. **Receivers' values are the first try's.** Only the passer job moves.
- For each season, m = the average raw passer credit a chance over **all passer chances by quarterbacks** of that season (weighted by chances). m is taken off **every** passer chance of that season, whoever threw, **before** shrinking and pooling. A man with no past value, or with few throws, then reads as average.
- A season's m uses that season only. Pooled values take each season less its own m. A forecast of season t uses values of t-1 and earlier, so it never sees t's average.
- **The books.** The two halves still add to the play. m x chances is a separate line: it is the same on every passer chance of a season and it is **paid to nobody**. (m is expected to be below zero, so taking it off adds to every passer chance.)

## What has already been seen
- All of the first try: its checks, its 2024 lists, and version 3's.
- An after-look there, with the passers' season average put back at version 3's (after shrinking, on every passer), gave **-1.05 points (90% -2.32 to +0.04)** on offense, 2019-2024.
- This version is close to that look. **So check 3 on 2019-2024 is not a fresh test.** A pass there cannot be called evidence that this version is better than version 3.

## Checks 1 to 5 and "also required"
As in `RULES.md`, with the same gates, this version against version 3 (the first try's version 4 printed beside). Differences only:
- **Check 1** also needs: on every passer chance the credit is version 4's first-try credit less that season's m, one number a season; receivers' credit is the first try's exactly. m, chances and m x chances are printed by season.
- **Also required** adds: receiver values equal the first try's; rows other than passer equal the first try's; and **no walk-forward step sees its own test season**: for each t from 2017 to 2024, passer values of seasons before t built only from plays before t equal the ones used.
- **Check 4** adds the football check: of each 2024 quarterback top 10, how many men had under 200 pass plays (passer chances) in 2024.

## The fresh check: quarterback changes inside a season
Not opened by anyone. It reports and does not gate.

**Readings, fixed now:**
- A game's **starter** is the first quarterback to have a pass play for his team.
- A **stint** is one starter's games for one team in one season. A team-season counts if it has two or more starters. Seasons 2017-2024.
- **Outcome:** the team's points a dropback (raw EPA on all its pass plays in the game, whoever threw), less what that opponent's defense allowed a dropback that season **in its other games** (opponent held). A stint's outcome is its games weighted by dropbacks.
- **Gap:** the starter's value from earlier seasons (season s-1's pooled value, as the roster test reads it). **No past value counts as 0**, as in every version.
- Outcome and value are both measured from their team-season's dropback-weighted mean, so only the change inside the season is read.
- **Question A, does the gap say anything?** The slope of outcome on value, weighted by dropbacks, 2017-2024, 90% range from resampling team-seasons. "Yes" means the range is above zero. The slope is shown: 1 would mean a gap of 0.10 points of value is 0.10 points of offense.
- **Question B, which version says it better?** Walk-forward: the slope is fit on earlier seasons and season t is forecast, t = 2019-2024. Gain = 1 - (squared error with the gap) / (squared error with no gap). Versions are compared on the same stints, 90% range of the difference from resampling team-seasons.
- **Groups:** all team-seasons; those where every starter has a past value; those with at least one starter who has none (the zero matters most there).
- Versions: 3, 4 first try, this one.

**Plant first** ([`qb_change.py`](qb_change.py) `--plant`, run and committed before the real thing). The outcomes are dealt at random among stints, which removes any real link, then the expected size is added back.
- A: true slope **0.8** on version 3's gap. Found = the slope's 90% range above zero.
- B: the world is this version's gap (slope 0.8), and again version 3's. Found = the true one's gain beats the other with a 90% range above zero. The two worlds' shares are averaged.
- 200 deals each, by group. **Under 60% found means "can't see it", and that answer stays closed** (not computed).

## Odds (Claude, before any result)
- Check 1 passes: 99%. Check 2 passes: 90%.
- Check 3 is not stopped (not the fresh test): 80%; middle -0.8 points (80% -2.0 to +0.3). Clearly better than version 3: 1%.
- 2024 quarterback top 10: two or fewer men under 200 pass plays: 80%.
- Planted A found (all team-seasons): 90%. Planted B found: 15%.
- The real gap says something (A), all team-seasons, this version: 85%.
- This version's gain above version 3's in the middle (if B opens): 45%.

## Verdict wording
Passing means "**no worse shown, and a pass is paid once**", never "better", unless a range clears zero. If check 3's middle is below zero, the short answer says so. Even if every gate passes, nothing is registered or saved as a run before the strategy chat and the CEO have seen it.

2016-2024 only. 2025 and 2026 are not read. Version 3, its caches, its saved run and WAR are not touched.
