# Scrimmage 3's scorer: proofs

2026-12-23. Made-up credit or already shipped values only; no row of the card was tested.
Re-run with `python prove.py`, `python prove_era.py` (raw output: `proofs/out_*.txt`) and
`python f626.py`.

## In short

- F626 rebuilds exactly.
- A planted effect comes back at its size in judges 1 and 2.
- Random credit passes search about 7% of the time and the pooled gate 0.5%.
- Regression to the mean, a team-only effect and a look-ahead try are all stopped.
- **The gate now pools two eras** (moves into 2010-2016 and 2023-2024). It sees about +2% where
  2023-2024 alone saw +12%. That is still above the card's expected real gains of under 1%.
- The old era's denominator (team dropbacks in games played) is **close for efficiency and not the
  same as passing snaps for playing time**.

## VOE's receiver value and F626

| | Shipped | Rebuilt |
|---|---|---|
| Receiver values (player-seasons) | 6,678 | 6,678, biggest gap 0 |
| Share of EPA a target kept on a move | 22% (90% -29 to 77), 104 movers | 22% (-29 to 77), 104 movers |

## The pooled gate

### The old era's denominator against passing snaps (2017-2022, where both exist)

Team dropbacks in the games he played, beside the passing snaps he was on for, on the same 603
moves. The target floors (12 before, 6 after) keep 649 moves where the snap floors keep 631.

| Input or outcome | r |
|---|---|
| Situation, depth chart, team levels, position, VOE, points and yards a target, depth of target | 0.97-1.00 |
| Points a snap (his own shrunk) | 0.95 |
| Yards a snap (his own shrunk) | 0.87 |
| **Target share a snap** | **0.76** (RB 0.64) |
| **log of snaps (playing time)** | **0.41** |
| Outcome: points | 0.88 |
| Outcome: yards | 0.81 (RB 0.72, WR 0.76, TE 0.85) |

Gains of 40 made-up planted columns (0 to 0.4 sd), moves into 2019-2022: r 0.98 between the two
denominators; the dropbacks one reads 1.13 times as large (+8.7% against +7.7% on average).

So the two eras ask nearly the same question of efficiency, and a somewhat different one of volume:
in the old era an outcome "per dropback" mixes how often he played with how well. The old era has
744 moves into 2010-2016, against 273 into 2023-2024.

### Planted effect

A random column's own effect added to both eras' outcomes, 10 columns a size.

| Planted | Found, 2010-2016 | Found, 2023-2024 | Pooled gain | Passes |
|---|---|---|---|---|
| nothing | +0.004 sd | 0.000 sd | -0.12% | 0% |
| 0.10 sd | 0.106 sd | 0.100 sd | +1.05% | 50% |
| 0.20 sd | 0.208 sd | 0.199 sd | +5.02% | 100% |

### Random credit

1 of 200 passed (0.5%). The interval was above zero 1.5% of the time and all 19 copies were beaten
5%.

### Smallest gain seen 80% of the time

| Planted | Pooled gain | 2010-2016 | 2023-2024 | Passes |
|---|---|---|---|---|
| 0.06 sd | +0.44% | +0.46 | +0.40 | 31% |
| 0.08 sd | +0.87% | +0.90 | +0.81 | 43% |
| 0.10 sd | +1.42% | +1.45 | +1.34 | 60% |
| 0.12 sd | +2.08% | +2.12 | +1.97 | 79% |
| 0.14 sd | +2.85% | +2.89 | +2.72 | 86% |
| 0.16 sd | +3.71% | +3.77 | +3.57 | 94% |

**80% of the time at about +2.2% (0.123 sd), interpolated,** against about +12% for 2023-2024
alone. A true +1% passes a bit under half the time.

The column is unrelated to what the opponent knows, so a real design needs at least this much that
is new.

### Traps

| Credit | Pooled | 2010-2016 | 2023-2024 | Result |
|---|---|---|---|---|
| His own shrunk points a target | +0.98% (+0.02 to +1.98), 19 of 19 | +0.83% | +1.41% | wrong direction: **fail** |
| Raw points a target | +0.62% (+0.07 to +1.18), 19 of 19 | +0.87% (+0.22 to +1.55) | -0.06% | wrong direction: **fail** |
| His old team's passing level (I814) | -0.00% | -0.00% | -0.00% | **fail** |
| The same credit stacked on itself | -0.00% | -0.00% | +0.01% | **fail** |

**At the pooled gate, direction is the only thing that stops his own points.** With more moves its
interval clears zero and it beats all 19 copies, though the opponent holds the same number. The
likely reason is that a second copy lets the fit weaken the ridge penalty on it. A real design that
passes with a small gain should be read beside this +1%.

A league with team effects and no player skill, 60 seeds, a league for each era:

| Credit | Pooled gate passes | Search passes |
|---|---|---|
| Raw points a target | 0 of 60 | 4 of 60 (6.7%) |
| Old team's level | 0 of 60 | 4 of 60 (6.7%) |

Search's rate matches random columns (6.5%), so the earlier 3 of 20 was chance.

### Two real pieces stack

Two made-up columns, each with its own 0.2 sd effect in the outcomes, 10 pairs.

| | Pooled gate gain | Search gain |
|---|---|---|
| First alone / second alone | +4.89% / +5.27% | +4.57% / +4.47% |
| Second on top of first / first on top of second | +5.64% / +5.26% | +4.96% / +5.05% |

All passed. Each piece adds as much on top of the other as alone.

### --thin

Moves into 2023-2024, weights cross-fit by player.

| Planted | Found | Gain | Passes |
|---|---|---|---|
| nothing | -0.016 sd | -0.85% | 0% |
| 0.20 sd | 0.181 sd | +4.3% | 50% |
| 0.30 sd | 0.281 sd | +10.4% | 95% |
| 0.45 sd | 0.430 sd | +21.7% | 100% |

Random credit: 0 of 200 passed. It is strict and weak: it sees about +8%.

### The flag, and search's silence

A made-up man-coverage try (`proofs/coverage.py`) is flagged and judged on 2023-2024 alone. A search
report names nothing about the old era. A gate run takes about 6 seconds.

## Planted effects (judge 2)

The tables from here to "Traps" judge 2023-2024 alone at the gate, which is now the rule only for
flagged tries, team he left and absences.

A random column's own effect (0.2 sd of the outcome per sd) was added to the real outcomes, 10
columns a row.

| Stage | Found, search | Found, gate | With nothing planted |
|---|---|---|---|
| Moves | 0.201 sd | 0.197 sd | 0.000 / 0.002 |
| Team he left | 0.201 sd | 0.193 sd | 0.003 / 0.008 |
| Absences | 0.213 sd | 0.200 sd | 0.013 / 0.002 |

## Planted truth (judge 1)

A made-up credit with a known r to the true skill comes back at that r.

| Planted r | v: receivers / passers | stages: receivers / passers |
|---|---|---|
| 0.0 | +0.00 / +0.02 | +0.04 / +0.07 |
| 0.3 | +0.30 / +0.32 | +0.33 / +0.34 |
| 0.6 | +0.60 / +0.61 | +0.61 / +0.61 |

The 90% interval is about ±0.05 for receivers and ±0.08 for passers, so judge 1 can tell apart
differences of roughly that size. It has no pass rule.

## Random credit

| Stage | Search | Gate |
|---|---|---|
| Moves (decides), 200 columns | 13 passed (6.5%) | 1 passed (0.5%) |
| Team he left, 100 | 7% | 1% |
| Absences, 100 | 7% | 0% |

With up to six tries a round, expect a noise pass at search fairly often. The gate is what stops it.

## The smallest gain each stage sees 80% of the time

The planted column is unrelated to everything the opponent knows. Sizes are the first grid step
that reached 80%, so the true threshold lies at or just below it. "Gain" is the share of squared
error removed at that step.

| Stage | Search: planted / gain | Gate: planted / gain |
|---|---|---|
| Moves (decides) | 0.10 sd / +1.3% (passed 85%) | 0.30 sd / +12% (passed 95%; 0.20 sd passed 65%) |
| Team he left | 0.30 sd / +8.6% (0.20 sd passed 78%) | not reached by 0.45 sd (62%) |
| Absences | 0.15 sd / +1.5% | 0.45 sd / +18% (0.30 sd passed 78%) |
| Judge 3, WAR weekly | | 0.20 sd / +3.6% |
| Judge 3, VOE sum | | 0.60 sd / +29% (0.30 sd passed 40%) |

Off the field has no pass rule. The card puts expected real gains under 1%, so **the gate and judge
3 are unlikely to see them.** The cause is the sample: 273 gate moves, 128 and 64 team-seasons.

Sample sizes:

| | Search | Gate |
|---|---|---|
| Moves (receivers) | 506 | 273 |
| Team he left (team-seasons) | 128 | 64 |
| Absences (player-games) | 410 | 193 |
| Off the field (receivers) | 762 | 394 |

## Traps

| Credit | Search | Gate |
|---|---|---|
| His own shrunk points a target | +0.66%, 18 of 19, wrong direction: **fail** | +1.41% (-0.35 to +3.15), 19 of 19, wrong direction: **fail** |
| Raw points a target | +0.66%, 19 of 19, wrong direction: **fail** | -0.06%: **fail** |
| His old team's passing level (I814) | -0.00%: **fail** | -0.00%: **fail** |
| The same credit stacked on itself | -0.04%: **fail** | +0.01%: **fail** |

**Beating the copies alone doesn't protect.** A credit the opponent already holds can beat all 19.
Direction and, at the gate, the interval are what stopped it.

A made-up league with team effects and no player skill (20 seeds):

| Credit | Search passes | Gate passes |
|---|---|---|
| Raw points a target | 3 of 20 (15%) | 0 |
| Old team's level | 1 of 20 | 0 |

No planted team effect passed the gate. The 60-seed run above settles the 3 of 20 as chance.

## Refused

| Try | Why |
|---|---|
| Leans on next season | 344 values changed when later seasons were removed |
| Blank; constant; missing for 90% of receivers | each named |
| Reads a file; returns a season it wasn't handed | each named |
| Any read reaching 2025 | the seal raises |
| Gate without a search pass; a second look at the same file and stack; a fifth look | refused |
| `--thin` for a design with credit before 2022 | refused |
| `pay.py` without a gate pass | refused |

## Speed

About 2 seconds a try for search and for gate, with the data and the leagues already built. A heavy
model will take as long as its own fit, run once a season and again per league.

## Not proven

- **A real credit overlaps the opponent.** The power table uses an unrelated column, so a real
  design needs at least that much that is new.
- **The old era's denominator** differs from passing snaps on playing time (above), and the weights
  learned on 2018-2022 are assumed to hold in 2010-2016.
- **The old era isn't untouched data for a try's author:** a search try is handed 2016 targets,
  which are one old season's outcomes (t=2016).
- **The flag can't see** a design that uses `data["snaps"]` to ask who was on a given play.
  It has to say `NEW_ERA_ONLY = True`.
- **The agreement line (r 0.70)** that flags a try is a chosen number.
- **Depth charts and rosters before 2016** are nflverse's history; how they were recorded at the
  time can't be checked.
- **The credit splits** assume value is per target and per throw unless the try writes `split`.
  A per-snap design reads about 16% receiver by default for that reason.
- **The made-up leagues' skill sizes are chosen,** not tuned until the league repeats like the real
  one. `composite` is our own definition of a receiver's true value.
- **The opponent** adds his own shrunk points and yards a snap and yards a target to the brief's
  list, so plain yards a snap can't pass as new. It does **not** include N27's forecast changes,
  whose forecast half isn't merged.
- **The guard is not a sandbox.** It stops file reads and look-ahead in the data handed over. It
  can't stop a number the author learned from the real data and typed in, and the log that counts
  gate looks is a plain file.
