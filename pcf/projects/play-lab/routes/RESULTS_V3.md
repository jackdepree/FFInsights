# Receiver against coverage, round three: results

**Date:** 2026-12-30 · **Rules and odds:** [`RULES_V3.md`](RULES_V3.md) · **Code:** [`sim.py`](sim.py) (switches `spot`, `turn`, `lane`, `settle`), [`gate_v3.py`](gate_v3.py), [`search_v3.py`](search_v3.py), [`diagnose_v3.py`](diagnose_v3.py) · An exploration: no package code. **No page: the bar for one was not met.**

## In short
- **Both bars are missed, so it stops here.** The best of 1,800 settings misses its worst number by **5.26 error bars** (bar: 3; round two: 4.48). Slants are broken up **1.8 points** more than quick outs (bar: 5; real: 10.3).
- **The receiver now runs at full speed and sits where real ones catch it,** and the catch depths match.
- **What is missing is a difference between the routes.** Each route's three numbers can be matched on their own. Slant and drag together miss by 5.0 bars, nearly as much as all twelve.

## The numbers, best setting and the kept ones
| Route | Caught: real / lab | Picked | Broken up |
|---|---|---|---|
| Hitch | 67.0 / 61.2 | 1.5 / 2.3 | 13.0 / 12.6 |
| Quick out | 72.8 / 75.1 | 1.0 / 0.4 | 6.5 / 9.1 |
| Slant | 62.4 / 68.7 | 2.2 / 1.4 | 16.8 / 10.9 |
| Drag | 66.0 / 58.0 | 1.8 / 3.5 | 9.6 / 15.8 |

Percent, thrown plays. **Only 5 settings were within 0.75 bars of the best** (the plan hoped for 10 to 30), from 5.26 to 5.90. Across them slant minus quick out breakups runs -0.8 to +3.6, median +1.8. Their knobs are in [`kept_v3.json`](kept_v3.json), the full table in [`search_v3.txt`](search_v3.txt). **Do not use them as a fitted model: none fits.**

**Interceptions** are no longer near zero, but they are in the wrong places: drag double the real rate, quick out under half.

## The search finds a planted setting
A random setting's own 12 numbers, made on other dice, were found to 1.88 bars. **The knob values came back loosely** (turn time 1.24 s against 0.90 planted, reach 2.6 yards against 1.9), so no single knob's kept value says much about football.

## What is missing
From [`diagnose_v3.txt`](diagnose_v3.txt), over the screen and refine settings:

| Numbers asked for | Closest worst miss, bars |
|---|---|
| Any one route alone | 0.2 to 1.0 |
| Picks alone, all routes | 1.3 |
| All but slant, or all but drag | 3.6, 3.5 |
| Catches alone | 3.9 |
| Breakups alone | 4.3 |
| Any two routes but slant with drag | 2.1 to 3.5 |
| **Slant with drag** | **5.0** |
| All twelve | 5.3 |

- **Real slants are broken up far more than drags (16.8 against 9.6); the lab has it the other way round** (10.9 against 15.8). Both are inward routes. One set of rules for hands and the ball cannot give both.
- **The lane barely matters.** At the best setting 92% of slant breakups are the corner at the catch, 8% a hand in the lane.
- **The best setting sits at the bottom of the range for reach** (0.3 yards), which says the search is squeezing a rule rather than finding one.
- **My reading, not tested:** the lab has one corner and one underneath man standing on one spot. It lacks what makes a slant a throw into traffic and a drag a throw to a man running away from help: the other defenders, where they are by route, and a quarterback who places the ball by route. That points to joining this to a full pass play, or to zone with several underneath men, more than to another switch here.
- **Who breaks up slants:** the CEO has not said, so there is nothing to check the lab's shares against.

## The switches, one at a time ([`gate_v3.txt`](gate_v3.txt))
| Switch | What it did |
|---|---|
| `spot` | Slants where the defender is nearer the ball: caught 38 to 24% (default knobs). Aimed at play 6 |
| `turn` | Nothing until searched; kept settings turn 0.6 to 1.0 s before the ball arrives (version 2: 0.5) |
| `lane` | 0 to 2% of throws get a hand on them |
| `settle` | Catch depths right (6.4, 4.4, 7.2, 4.1 against 6, 4, 6, 4). It also moved catches and breakups the most, and not toward the real ones |

**A fault found and fixed before the search:** a full-speed 90 degree cut drifted past its depth, so quick outs and drags were caught 3 to 5 yards too deep. The break now starts early enough to end at the drawn depth.

## The case against
- **"Each route alone fits" is the best of 1,800 noisy runs** per route, so it flatters the lab. The gap between under 1 bar alone and 5.3 together is large all the same.
- **The result is worse than round two's 4.48.** Round two's lab had a jogging receiver, which was wrong. I did not search with the new rules switched off one at a time, so I don't know which costs the most.
- **Three of the four rules carry hand figures** (the settle spots, the lane's reach and height), none searched.
- **One search, one seed.**

## Bets
| Idea | Claim | Odds | Result |
|---|---|---|---|
| I1950 | `spot`: slants with the defender nearer are caught 40% or less | 85% | Held (24%), from a starting point of 38% |
| I1951 | `lane` adds 3 points to slant minus quick out breakups | 45% | Failed (+0.3 to +1.0) |
| I1952 | `settle`: catch depths within 1.5 yd of real | 65% | Held after the fix (worst 1.2) |
| I1953 | `settle` alone adds 2 points to slant minus quick out | 35% | Failed (-8.5 at default knobs) |
| I1954 | The search finds a planted setting | 80% | Held (1.9 bars) |
| I1955 | Best worst miss 3 bars or less | 20% | Failed (5.26) |
| I1956 | Kept median slant minus quick out 5 points or more | 30% | Failed (+1.8) |
| I1957 | Both bars | 12% | Failed |
| I1958 | Kept settings turn earlier than 0.6 s | 55% | Held (median 0.74), weakly identified |
| I1959 | All four interception numbers within 2 bars | 50% | Failed (drag 3.5) |
