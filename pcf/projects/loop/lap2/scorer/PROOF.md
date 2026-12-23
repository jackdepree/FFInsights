# Proofs

Made-up columns only: no row of the card was scored. All numbers are from the final build (2026-12-22,
after the expert-table fix). Rerun with `python prove.py planted|random|line`, then `python prove.py report`.

## 1. F347 reproduces

Recorded +1.36% (+1.14 to +1.58); this build: **+1.36% (+1.14 to +1.58)**, best of 19 copies +0.005%.
`build.py` stops if it's off by more than 0.015.

## 2. A planted effect is found

A column z (standard deviation 1) was made up and `a × z` yards added to the outcomes; 24 draws each.
"Found weight" is the model's yards per SD of z. "Oracle" is the gain from moving the opponent's whole
range by exactly `a × z`.

| Stage | Planted yards per SD | Found weight | Gain (range score) | Oracle gain | Passes |
|---|---|---|---|---|---|
| search | 0.3 | 0.26 to 0.34 | +0.02 to +0.03% | +0.05% | 54-79% |
| search | 0.5 | 0.46 to 0.54 | +0.07 to +0.08% | +0.14% | 92-100% |
| search | 1.0 | 0.96 to 1.04 | +0.25 to +0.28% | +0.49% | 100% |
| search | 2.0 | 1.96 to 2.04 | +0.91 to +0.95% | +1.61% | 100% |
| gate | 0.3 | 0.28 to 0.34 | +0.05% | +0.06% | 29-62% |
| gate | 0.5 | 0.48 to 0.54 | +0.10% | +0.15% | 83-92% |
| gate | 1.0 | 0.98 to 1.04 | +0.30 to +0.32% | +0.54% | 100% |
| gate | 2.0 | 1.98 to 2.04 | +1.05 to +1.09% | +1.75% | 100% |

(Ranges are across three kinds of column: fresh each player-game, shared by a team in a game, fixed
per player.) Declaring the wrong direction passed **0 times in 864**.

**The weight is found at its size; the gain is only about 60% of the oracle's** (at 0.5 yards and up).
The reason is the opponent: its low and high forecasts are built from the middle one. With 2 yards per
SD planted, the mean moved 2.00, the 10th percentile 0.74, the 50th 1.70 and the 90th 3.43. A column
that slides a player's whole range evenly can't be fully used. Gains in this scorer read low for such a column.

## 3. The smallest gain each stage catches 80% of the time

Interpolated between the grid points above.

| Stage | Yards per SD | Gain in range score |
|---|---|---|
| search | about 0.3 to 0.45 | about +0.03 to +0.06% |
| gate | about 0.45 to 0.5 | about +0.09% |
| line check (beats all 19 copies) | about 2 | log loss about +0.2% |

For scale, F347 (the shipped volume forecast) is +1.36%.

## 4. Random columns

50 made-up columns of each of four kinds, each stage.

| Stage | n | Gain above 0 | 16+ of 19 copies (chance: 20%) | All 19 (chance: 5%) | Right direction | **Passes** |
|---|---|---|---|---|---|---|
| search | 200 | 38% | 18% | 6% | 50% | **9%** |
| gate | 200 | 70% | 20% | 6% | 52% | **4%** |

The shuffled copies sit where chance puts them. So over 40 search tries, expect about 3 or 4 passes by
luck alone, and about 4% of those (run at the gate) to pass it too.

**At the gate, "gain above 0" says nothing:** random columns gained 70% of the time (mean +0.008%).
Adding any column does that here; only the copies tell the difference. (Why is not established.)

## 5. Look-ahead and other refusals

| Made-up try (`proofs/`) | Result |
|---|---|
| this game's own targets | LOOKAHEAD: 196 values changed when week 10 of 2019 on was removed |
| his season's yards a game, later games included | LOOKAHEAD: 2,450 values changed |
| all blank | rejected |
| one value everywhere | rejected |
| filled on a quarter of rows | rejected (77% missing) |
| the week number | rejected (same for everyone in a week) |
| reads a file itself | rejected (`.read_parquet`) |
| `--stage exam` | refused |
| gate without a search pass; line check without a gate pass | refused |

## 6. The line check

The effect was planted in the outcomes and not in the closing lines, so the line can't know it. 40 draws
with nothing planted, 12 at each size; 4,051 lines.

| Planted yards per SD | Log-loss gain | 90% interval above 0 | Copies beaten (of 19) | All 19 | Top quarter of shifts won |
|---|---|---|---|---|---|
| 0 | -0.03 to -0.05% | 0% | 9.1 to 9.2 (chance: 9.5) | 2-10% | 50% |
| 1 | +0.02 to +0.03% | 0% | 15 to 16 | 50% | 52-53% |
| 2 | +0.22 to +0.23% | 58% | 18.7 | 92% | 55% |
| 4 | +1.05 to +1.09% | 100% | 19 | 100% | 60-61% |
| 8 | +4.5% | 100% | 19 | 100% | 71% |

**The line check is about four times blunter than the gate.** A column just big enough to pass the gate
(half a yard) would look like nothing against the line. A flat result there is not evidence against it.
(The one noise file, `proofs/noise.py`, beat 0 of 19 copies with a negative gain: a low draw.)

## Not proven

- Only even, linear effects on every player-game were planted. An effect that applies to a few rows,
  bends, or only shows together with something else needs to be bigger to be caught.
- Planted columns were unrelated to the opponent's inputs. A real column overlaps them, and only the
  left-over part counts.
- The look-ahead check removes data from one week (4 to 12) of each scored season. A leak that only
  happens in other weeks would get through.
- `pregame` carries nflverse's closing line and the actual starting quarterback, both settled only
  shortly before kickoff.
- The line-check seasons were already used by scrimmage 1.
