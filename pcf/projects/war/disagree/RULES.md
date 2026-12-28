# Separating VOE from WAR, and the players they disagree on: rules (I1593, I1594, I1595)

Written 2026-12-28, before any result of these three tests was opened. Odds are the idea rows' and are not changed. Seasons through 2024 only.

**Seen before the rules:** F1170 (dropping VOE costs WAR -0.03%), the two rank matches (`war/TWO_ANGLES.md`), and the points check on the unmerged branch (`BOOKS.md`), which includes counts of the 2024 board's flags and how mends move them.

## 1. WAR without VOE (I1593)

- **Test:** version 7's shipped weekly forecast against the same with `Pv` removed from every step. Same other columns (`uv0, std, Pg, P820, Pgu, qb`), same walk-forward fits, the defense's opponent step on each arm's own forecasts.
- **Score:** share of squared error the new arm removes from version 7 (negative = loss), unit-games 2020-2024, offense and defense apart, teams resampled whole, 2000 draws, 90% range.
- **Harmless:** the low end is above -0.25% **on both sides**.
- **Planted check:** noise added to the new arm so that it costs a known 0.25% and 0.5%; 200 draws each. The rule must call it harmless in at most 10% of draws. If a side's 90% range is wider than 0.5% in all, the test can't call anything harmless; say so.
- **If harmless:** version 8. The build reruns its own ladder; if it then ships a different column set, this test is rerun on what ships and must pass again.
- **Board:** every value column of the 2024 board (`war_forward, war_season, war_before, voe_war, grade, next_*, rush_hits`) identical to version 7's. Only `disagree` and `flag` may differ.

## 2. The two ratings compared

- **Who:** player-seasons 2017-2024, 200+ plays on the field, QB RB WR TE DL LB DB. No offensive linemen.
- **W (WAR):** the season value a play, as the board shows it: passes halved between passer and receiver and half of a quarterback's runs for QB, WR, TE (`war.split`); the history's `season_points` for the rest.
- **V (VOE):** each job's published points a chance, times this season's chances of that job, summed, over his plays. Coverage included, as on the board. The board's own `voe_war` multiplies by **pooled** chances on offense; it is reported beside, not used.
- **Both** less the mean of his position and season, then ranked within position and season (0 to 1).
- **Flagged:** the two percentiles differ by 0.40 or more (the board's rule).
- **Split:** one model puts him at the 70th percentile or higher and the other below the position's mean. "WAR up" or "VOE up". **Repeat:** split the same way in 2+ seasons.
- **Reproduction check before any reading:** the scratch rebuild of W must match the saved version-7 history (and the 2024 board for QB, WR, TE), and of V the saved VOE values, to rounding.

## 3. Why (I1594)

Switches, each moving WAR's design to VOE's. All combinations are computed, so each switch's share can be averaged over every order.

| Offense | WAR → VOE |
|---|---|
| situation | raw points → less the situation's expectation |
| luck | raw → smoothed |
| seasons | one → three (1, 0.5, 0.25) |
| shrink | none → toward zero by chances |
| pass | passer and receiver half each → both whole |
| runs | quarterback's half, receivers' unpaid → whole, all paid |
| baseline | replacement → zero |

| Defense | WAR → VOE |
|---|---|
| hits | hits bonus → none |
| situation, luck | as above, on the plus-minus |
| seasons | LB and DB three → one |
| teammates | plus-minus → his own on-field average, same shrinking strength |
| events | all the points on his plays → named events |
| shrink | the events: none → toward zero |

**Not switches, because the two don't differ:** neither adjusts an offensive player for teammates or quarterback; VOE's shipped offense uses whole points, not events.

- **Gap closed:** 1 - |new gap| / |old gap|, percentiles. **Explained:** one or two switches close half or more.
- **Claim holds (I1594):** 60% or more of flagged player-seasons explained, **and** more than in each of 19 null copies. Null: each player's set of changes is handed to another player of his position and season, so the best-of-many-pairs is matched.
- **Planted check:** a made-up VOE that is WAR with one known switch, plus noise the size of half a season's luck. The procedure must put that switch first by average share, for each switch that moves anything.
- **Both orders:** switches applied to WAR toward VOE (the reading) and to VOE toward WAR; also one forward and one reverse ladder.
- **Luck:** each rating on odd and even weeks. Report (a) how often two ratings of the same truth with each model's own noise would be flagged (independent noise, so an upper bound) and (b) how often a flagged player's gap keeps its sign in both halves and into next season.

## 4. Who was right (I1595)

Rating season s (2017-2023), judged on s+1. Players need 200+ plays in s+1. Outcomes are ranked within position and season among those followed; "above the middle" sides with the model that was up.

- **Judges:** (1) success rate on his plays, which neither model uses (skill players: his own dropbacks, runs and targets; defenders: the opponent's success while he is on the field, flipped); (2) the same, movers only; (3) his team's unit in games he misses, season s+1. Beside them, each model's own next value.
- **Tables:** by position and by leading reason (the switch with the largest average share), share siding with WAR, players resampled. **A cell is read only if a true 65% share would be found in 60% of draws**; otherwise "can't tell".
- **The rule test:** for each s, learned from earlier seasons only: for each position and direction, trust the model whose earlier forecasts of judge 1 missed less. Against: always trust the model that missed less overall in earlier seasons. Forecast = straight line on the trusted percentile, fitted on earlier seasons, all players. Scored on split players, s = 2019-2023.
- **Holds:** squared error lower with the 90% range above zero, players resampled, and beats 19 of 19 copies with the position-and-direction labels shuffled.
- **Planted size first:** outcomes made up so that the right rule would cut error by 0.4% (the odds' middle) and by 1.8% (the 80% high end); 200 draws each. **Found in under 60% of draws at 0.4% means "can't see it", and the real rule's answer is not opened.**

## Records
Each test's time, planted check, result and reason for stopping go in [META.md](META.md).
