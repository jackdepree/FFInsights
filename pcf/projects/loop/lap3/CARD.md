# Scrimmage 3: who deserves credit for a pass (VOE and WAR's design)

**Status: draft, 2026-12-23.** Waiting for the CEO's confidence in H304-H306 and their answers on what counts as success. Nothing here has been tested.

**The aim, in the CEO's words (2026-12-23):** "I think we should aim the next scrimmage at the architecture and transformations of voe and war. I still hold the belief that there is a path where we can truly discover differentiations between players and their responsibly to allocate credit."

## Why passes first (Claude's proposal)
- **It's where our credit is weakest.** WAR gives the quarterback and the receiver the whole play each. Receivers' forward value is close to nothing (Chase 0.11 wins), and VOE's receiver value keeps only about 22% when he changes teams (F626).
- **It's where the data can see the parts:** the throw, whether it was catchable, the catch, the yards after.
- **Linemen and coverage wait.** Free data can't say who blocked or covered whom (axiom 10), and every design tried hit that wall.
- **The CEO's rookie belief is the same split:** routes earn the throw, hands make the catch, balance makes the yards after.

## What the data has
| | Years | Limit |
|---|---|---|
| Man or zone on each throw | 2018-2024 | Labels shift between 2022 and 2023: compare within a season |
| Catchable, dropped, contested | 2022-2024 | About 18,000 throws a season; the 2022 start leaves two season pairs |
| Drops and broken tackles, weekly | 2018 on | No catchable flag |
| Separation | 2016 on | Only on throws he got, five or more a game |
| Height and weight; forty | all; about 90% of combine receivers | |

Known only after the season: coverage labels. A credit built on them is a prior for next season.

## Already closed, so not tried again
Two-way player and team models (F652, F752). The learned credit engine and the credit policy (I810, I814). The neural nets that split credit (I845, I849). Success instead of points added (F35). A play outcome rebuilt from parts for the roster test (I446). Leverage weights (F738). Boosted trees on VOE's sums (F447).

## The tries
1. **The CEO's beliefs:** H304 (skill, not body, in rookies), H305 (fast and slender beats zone), H306 (slender fails against man). Football checks first, then as inputs.
2. **Designs:** the catch chain (I1108); learned profiles (I1109, the exploratory one).
3. **Transformations:** which version of a play's result shows skill best (I1112).
4. **Plain twins:** I1110, I1111.

## Three judges, in order
1. **The fake league.** Known-truths and WAR left a made-up league where we know who is good. A design must find planted receiver and quarterback skill better than plain points a target does. It gets a second version with skill hidden in single stages, because the old one favors simple stats.
2. **Change.** Receivers whose team or quarterback changed: does last season's credit say how he does next? His old team's level is held out, since a learned credit once won only by reading that (I814).
3. **Does it pay?** Beside the shipped VOE and WAR numbers, in next season's player forecast and the weekly unit forecast.

Search 2019-2022, gate 2023-2024. The exam is 2026, once. Designs needing the catchable flag can't be searched before 2022, so they're judged apart and flagged as thin.

## Rules changed after scrimmage 2
- Rounds, not one wide list: four rounds of up to six tries, each written after reading the last one's misses.
- The gate needs its interval above zero, all 19 copies beaten and the same direction.
- Each try is also scored on the players it touches.
- A special skill is tested on the difference (zone minus man).
- The opponent includes N27's forecast changes, once merged.
- Every graduated idea on the target that hasn't shipped is listed here before the card locks.
- What the judges can see is measured before the odds are final.

## Odds (Claude, before any try)
- At least one design beats plain points a target in the fake league: 60%.
- At least one also beats VOE's receiver value on receivers who changed team or quarterback: 30%.
- Anything improves a shipped forecast: 12%.
