# Counting a quarterback's runs in WAR (I1242), and the CEO's credit split

2026-12-25, the strategy chat. The CEO: "Quarterbacks first (1 and 2)."

## A mistake first
**Counting each pass once (I1243) was already done.** WAR's 2024 board has split a targeted pass 50/50 since 2026-12-15 ([decision 0100](../../docs/decisions/0100-war-pass-split.md), the CEO's approval). I read an old line in `war/RESULTS.md` and offered it as new work. I1243 is closed, not run. The 50/50 is one number for every throw. **The CEO's split by depth is new**, and is H364.

## What the CEO said about credit
| Pass | Quarterback | Receiver (and blockers) |
|---|---|---|
| Screen (under 2 air yards) | 15% | 85% |
| Quick game, slant (3-9) | 45% | 55% |
| Intermediate (10-19) | 50% | 50% |
| Deep, in stride (20+) | 65% | 35% |
| Deep, a contested jump ball (20+) | 35% | 65% |

On a running quarterback: "the indirect gravity accounts for roughly 60% to 70% of the total offensive lift, while his own rushing yards account for 30% to 40%."

Recorded as **H364** (the split by depth), **H365** (60-70% is what his legs open up) and **H366** (defenses play less man against him). None is tested until the CEO gives a confidence. That his backs gain room is already H339. A slower pass rush and play-action are not logged: say so if either should be.

## I1242: the rules, written before the test
**Seen already:** I832's side reading, WAR's link with the offense's next game +0.042 (+0.011 to +0.071), weekly error +0.17% (-0.04 to +0.39), 2017-2024.

- **Data:** play-by-play 2006-2024, regular season. Quarterbacks with 200+ dropbacks and runs in a season and 200+ the next. Kneels, spikes and two-point tries out.
- **Shipped way:** points a dropback where he is named the passer. **New way:** those plus his scrambles and designed runs, points a play.
- **The number that decides:** error in forecasting his next season's points a play, passes and runs together. Each year's fit uses earlier seasons only, forecasts 2010-2024. Range is 90%, resampling quarterbacks.
- **Held:** range above zero, and better than all 19 copies with the change dealt to other quarterbacks. **Failed:** range all under +1%. **Unclear:** anything else.
- **Beside it:** his offense's points a play in his next season's starts (runs can't win that by definition); 2007-2016 and 2017-2024 apart; quarterbacks who changed teams.
- **A third version:** each of his runs counted at the league's average value for that kind of run. How often he runs is his, how well each run goes isn't (F183), so this may beat the plain version.
- **Does it pay?** WAR's weekly error, both versions, 2018-2024.
- **What changes:** the weekly forecast only if its range is above zero. WAR's **season value** is credit as it happened, and today his runs are credited to nobody. That is a hole in the count, not a forecast, so I show the 2024 board both ways and the CEO decides.

---

# Results (2026-12-25)

## As a forecast: unclear, so nothing changes
| Test | Runs as they went | Runs at the league's average value |
|---|---|---|
| **His next season (decides)**, 403 pairs | **+1.13% less error (-0.57 to +2.91)**, beats 18 of 19 copies | +0.48% (-0.35 to +1.28) |
| ... 2010-2016 | +0.46% (-1.71 to +2.55) | +0.39% |
| ... 2017-2024 | +1.82% (-0.96 to +4.79) | +0.57% |
| ... changed teams, 54 pairs | -1.31% (-4.38 to +1.70) | -0.50% |
| His offense in his next season's starts | +1.71% (-0.07 to +3.59) | +0.57% |
| WAR's weekly error, offense | +0.17% (-0.04 to +0.39) | -0.19% (-0.56 to +0.10) |
| WAR's weekly error, offense and defense fit together | +0.10% (+0.005 to +0.20) | +0.02% (-0.02 to +0.07) |

- A separate rebuild of the deciding number gives +1.11% on the same 403 pairs.
- **The weekly forecast stays as it is.** My rule said "range above zero" without naming the side. Offense alone doesn't clear it, and the joint fit clears it by a hair. A quarterback only plays offense, so I read it as not cleared.
- Claude's 40%: not shown. The middle (+1%) was right; 403 pairs can't tell +1% from nothing.

## As credit for the season: a real hole
**Replaced 2026-12-25:** these numbers charge fumbled snaps as runs. The board now leaves them out: [`QB_CREDIT_RULES.md`](QB_CREDIT_RULES.md).

WAR's season value is meant to be credit as it happened. Today a quarterback's runs are credited to nobody. The 2024 board, passes split 50/50 as shipped (it rebuilds to within rounding for 46 quarterbacks):

| Quarterback | Wins now | With his runs | Rank | His runs |
|---|---|---|---|---|
| Josh Allen | 3.41 | 4.82 | 3 to 1 | 94, +58 points |
| Lamar Jackson | 3.81 | 4.16 | 1 to 2 | 127, +16 |
| Jayden Daniels | 1.93 | 3.73 | 14 to 3 | 137, +68 |
| Jared Goff | 3.66 | 3.37 | 2 to 4 | 20, +9 |
| Patrick Mahomes | 2.67 | 3.10 | 6 to 5 | 38, +34 |
| Jalen Hurts | 0.94 | 2.44 | 20 to 10 | 129, +54 |

- The largest fall: Kirk Cousins, 1.40 to 0.66 (12 runs, -10 points).
- A quarterback can fall with a small gain on his runs, because the replacement level rises too.
- Runs count as they went, fumbles included. That is what season value means.
- **Changed 2026-12-25 on the CEO's yes** (decision 0114). `war_forward` and the weekly forecast did not move.

Code: [`qb_runs.py`](qb_runs.py), [`qb_runs_check.py`](qb_runs_check.py).
