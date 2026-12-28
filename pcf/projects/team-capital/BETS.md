# team-capital v1: bets, pass rules and power checks

Committed before any scored run. Odds and ranges are [`BRIEF.md`](BRIEF.md)'s (Claude, 2026-12-23;
ranges are 80%). Code: [`score.py`](score.py) (the tests), [`checks.py`](checks.py) (these checks),
[`h327.py`](h327.py), [`i1390.py`](i1390.py), `src/pcf/experts/team_capital/`.

## Terms used here

- **Veteran (A):** in March of season Y he has finished four seasons (aging's years ≥ 3 at Y-1) or
  signed a veteran deal before Y. Same players in March and on the eve.
- **Pay (A):** whether a veteran deal covers Y, the log of its cap share, its rank among the
  position group's deals in force, and its age in seasons.
- **Dated:** the ESPN wire has a sentence that year, for that team, saying he signed (or was
  tagged). 53% of veteran deals are dated (59% of those at 5% of the cap or more, 2016-2024),
  against the brief's first-match 69%: the wire has no sentence at all for many, some of them large
  (Russell Wilson 2022, Dak Prescott 2024).
- **Snap share:** aging's (his snaps over his team's in games he was on the roster), 0 if he is out
  of the league.

## Bets and pass rules

| Test | Claude's odds | Expected | Passes if |
|---|---|---|---|
| **I1143** gate | 45% | -4 points of snap share (-10 to +2) | The change in snap share from t-1 to t, treated less matched controls, has a 90% interval below zero, **and** matched players' change from t-2 to t-1 differs by an interval that includes zero |
| **I882** A in March | 55% | +0.8% of squared error (0 to +2.5) | Beats aging **and** beats aging's forecast refit by the same straight line without pay; each: 90% interval above zero, above all 19 shuffled copies, at least 5 of 7 seasons (2018-2024) |
| **I1146** A on the eve | 65% | +2.5% (0 to +6) | The same test against A in March |
| **B** | (the brief's simple go) | | Beats the five closest players' deals **and** the plain line (last deal, age, position, snaps): 90% interval above zero, 2020-2024 |
| **B's range** | | | The 80% range holds 75-85% of deals, under 5% of the cap and 5% or more apart |
| **I1145** star part | 45% | 2.2 cap points low becomes 1.5 (0.9 to 2.2) | On deals of 5%+, the miss shrinks by an interval above zero, **and** the squared error over all deals is no worse |
| **I1140** career and recent snaps | 40% | +1.5% (-0.5 to +3.5) | B with them beats B without (years in the league in both): interval above zero and above 19 copies |
| **I1390** mover's new pay | 40% | +2% of movers' share squared error (-1 to +8) | Beside each shipped projection: 90% interval above zero and above 19 copies. Without rankings: player-opportunity's Week 1 targets. With: fantasy-projections' first projection (Weeks 1-2) |
| **H327** (CEO 40%, Claude 35% both parts) | | | Part 1: a team's best-paid veteran at a position, pay against what is invested in the others, slope below zero (interval and all 19 copies). Part 2: among veterans whose share fell, more invested behind him goes with a lower share next season, pay, age and share held (the same two conditions). Both needed. It changes neither the gate nor what ships |

**Rule added before any score, not loosened:** A must also beat the refit line. The power check
showed why: aging's forecast is about 3 points of snap share too high for veterans, so refitting it
with no pay at all already "beats aging" by about 2%.

## Choices fixed now

- **The gate.** A row is a season t under a veteran deal of two or more years signed before t, the
  player on the deal's team in t-1. Treated: the first season after cash paid reached what was
  guaranteed at signing. Control: cash paid through t-1 still short of it. Three nearest controls of
  the same season and position group on age, log cap share, snap share t-1 and t-2, WAR value t-1
  and t-2 (z, within 2 standard deviations). Pre-trend: matched again on snap share t-3 and t-2.
  Outcome: his share for that team in t, 0 if he isn't on it (the brief's "cut counts as zero");
  share with any team reported beside it.
- **B** is fit and scored on deals the wire dates before the season's first game. Mid-season deals
  are scored apart. All deals not dated mid-season are a second reading, not the rule.
  Target: the deal's average per year as a share of the cap at signing. Ten tree fits averaged.
- **Range:** 10% and 90% quantile trees, widened by what they missed in earlier seasons.
- **Star part:** for players B first prices at 4% of the cap or more, a straight-line correction fit
  on such players' earlier deals: B's price, the position's three biggest deals of the two years
  before, the player's WAR rank at his position, age.
- **WAR:** version 7's saved history (run 2793e2786d7645f1a76142f18ca3629c), seasons before the
  deal only. **Aging:** `aging/next_share` v1 (run 4118d457ae7a4811a0d69eac186c0782).
- Ties go to the simpler side: no pay in A, no star part, no wear in B.

## Power checks (synthetic outcomes; run before any score)

| Test | Nothing planted | Planted effect |
|---|---|---|
| A March (40 reps) | ships 0 of 40 | +0.8%: ships 37 of 40 |
| A eve (40 reps) | ships 0 of 40 | +2.5%: ships 40 of 40 |
| Gate (200 reps, control rows only, fake treatment) | holds 8 of 200 (4%) | -4 points: holds 75 of 200; -10 points: 142 of 200. The real panel has about twice the matched rows, so its power is higher |
| H327 part 1 (40) | holds 2 of 40 | others -0.15 sd a sd of pay: 38 of 40 |
| H327 part 2 (40) | holds 5 of 40 | -2 points of share a sd behind him: 25 of 40 |
| I1390 without rankings (40; 197 movers, 2019-2024) | 0 of 40 | +2%: 5 of 40; +6%: 9 of 40. **Can barely see it** |
| I1390 with rankings (40; 101 movers, 2021-2023) | 0 of 40 | +2% and +6%: 0 of 40. **Can't see it** |
| B against comps and line (3 reps each) | beats both in 0 of 3 (loses to the line by 2-4%, as it should on straight-line outcomes) | an interaction: beats both in 3 of 3 (+24% and +38%) |
| I1145 (3 reps each) | ships 0 of 3 | a 2.2-point premium for top-WAR stars: ships 2 of 3 (misses on the third because all-deals error rose) |
| I1140 (3 reps each, 4 copies) | holds 0 of 3 | wear worth 1.5% of the error: holds 0 of 3. **Can't see it:** a fail will read as "too small to see here", not "no wear" |

The A, gate and H327 checks use real inputs and real residuals shuffled, never a real effect. The
B checks build their outcome from a straight line on the inputs plus shuffled misses, then plant an
interaction, a wear effect and a star premium.
