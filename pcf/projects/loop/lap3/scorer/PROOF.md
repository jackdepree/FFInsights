# Scrimmage 3's scorer: proofs

2026-12-23. Made-up credit or already shipped values only; no row of the card was tested.
Re-run with `python prove.py` (raw output: `proofs/out_*.txt`) and `python f626.py`.

## In short

- F626 rebuilds exactly.
- A planted effect comes back at its size in judges 1 and 2.
- Random credit passes search about 7% of the time and the gate about 0.5%.
- Regression to the mean, a team-only effect and a look-ahead try are all stopped.
- **The gate is weak.** It sees only large effects (below), so a gate fail doesn't show there is
  nothing there.

## VOE's receiver value and F626

| | Shipped | Rebuilt |
|---|---|---|
| Receiver values (player-seasons) | 6,678 | 6,678, biggest gap 0 |
| Share of EPA a target kept on a move | 22% (90% -29 to 77), 104 movers | 22% (-29 to 77), 104 movers |

## Planted effects (judge 2)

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

3 of 20 is above the 6.5% of random columns, and 20 seeds can't say whether that is chance. No
planted team effect passed the gate.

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
- **Stacking** was shown only on a duplicate (it adds nothing), not that two real pieces add.
- **`--thin`** has no planted or null proof. Treat its result as a hint.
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
