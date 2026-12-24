# Results: Fantasy projections v1 (`fantasy-projections`)

**Date:** 2026-12-24 · **Brief:** [BRIEF.md](BRIEF.md) · **Bets:** [BUILD_BETS.md](BUILD_BETS.md) ·
**MLflow:** experiment `fantasy-projections` in this worktree's store · **Champion:** none registered

## In short
On 2022-2024 **both tracks pass their ship tests**. The ECR-free lasso matches FantasyPros'
consensus (−0.49%, 90% −1.15% to +0.15%), and the blend of the consensus with our lasso beats it
(**+0.44%, +0.04% to +0.80%**). Neither reaches the peak goal of beating it without using it.
**The 2025 vault is closed**, and opening it needs 2025 histories from 14 inputs first
([FREEZE.md](FREEZE.md)).

Gains are the share of the **range score** removed (the average miss of the 10th, 50th and 90th
percentile forecasts, in half-PPR points; lower is better). Rows: 12,650 player-games ECR ranked
for Sunday and Monday games. +1% is about 0.012 points per player-game.

**Against the frame:** the ECR-free track did better than the brief's amended expectation ("more
likely than not to miss"): the opener, the starter fix and the lasso closed R1's gap. Who-takes-over
added nothing, against a bet of +0.8% in departure weeks. The blend's edge (+0.44%) is under the
exploration's +0.53%. The rest matched.

## Ship tests

| Test | ECR-free (lasso) | ECR track (blend) |
|---|---|---|
| Against the ECR bar | matches: −0.49% (−1.15 to +0.15): **pass** | beats: +0.44% (+0.04 to +0.80): **pass** |
| PPR / standard | −0.23% (−0.76 to +0.29) / −0.33% (−0.89 to +0.24) | +0.65% (+0.38 to +0.91) / +0.64% (+0.33 to +0.94) |
| Box-score baselines (all four) | beats: +1.95% lasso, +4.66% season, +5.14% 4-week, +9.06% last season: **pass** | (beats the ECR-free models) |
| 80% ranges | 81.7% (QB 80.7, RB 82.0, WR 81.5, TE 82.3): **pass** | 81.1% (80.4 to 81.7): **pass** |
| Earlier seasons 2019-2021 | tie against R1 (+0.07%); +1.84% over the box lasso: **no block** | no earlier ECR to check |

| Old bar and amended bar (R1, half-PPR) | Gain |
|---|---|
| The exploration's R1 (Elo, no fix) against the old bar (coarse ranges) | +0.24% (−0.31 to +0.79) |
| The same against the amended bar (ridge, smooth ranges) | −0.78% (−1.35 to −0.23) |
| The build's R1 against the old bar | +0.43% (−0.11 to +0.97) |
| The build's R1 against the amended bar | −0.60% (−1.15 to −0.07) |

**Reproduction.** The exploration's R1 against its ECR bar reproduces exactly on its rows (bar
1.2417, R1 1.2437, 13,257 rows, −0.16%). The difference from the build: it scored 607 Thursday,
Saturday and Friday rows and 3 defensive-back rows; the brief's yardstick is Sunday and Monday.

## The ladder
| Step | Score | Against the ECR bar | Against the step below | Bet | Kept? |
|---|---|---|---|---|---|
| 0 box lasso | 1.2454 | −2.49% | | | baseline |
| 1 R1 | 1.2191 | −0.60% | +1.92% over the box lasso | opener +0.1% | **ships.** Opener +0.11% (−0.04 to +0.25); starter fix +0.12% (−0.01 to +0.24), QB +0.73% |
| 2 lasso | 1.2177 | −0.49% | +0.11% (−0.46 to +0.54) | ties R1 | yes (ties R1; the net doesn't beat it) |
| 3 net | 1.2145 | −0.22% | +0.26% (−0.16 to +0.87) | +0.1% | **no:** a tie, and −0.54% (−1.01 to −0.05) on 2019-2021 |
| 4 vacated-live | 1.2174 / 1.2146 | −0.46% / −0.23% | +0.03% / −0.00% | +0.03%, departure +0.2% | **no:** a tie overall; departure rows +0.60% / +0.97% |
| 5 who takes over | 1.2174 / 1.2155 | −0.46% / −0.30% | +0.00% / −0.08% | departure +0.8% | **no** |
| 6 blend | 1.2064 | +0.44% | | +0.1% | **ships** |
| 6 R4 | 1.2125 | −0.06% | −0.51% against the blend (−1.37 to +0.06) | +0.12% | no |

Scores with two numbers are lasso / net. On the net the blend is +0.78% (+0.49 to +1.06) and R4
+0.46% (+0.10 to +0.80).

**Per season (2022 / 2023 / 2024), against the ECR bar:** R1 −0.32 / −1.36 / −0.06; lasso
−0.53 / −0.89 / +0.01; blend +0.18 / +0.39 / +0.81. **Per position:** R1 QB −1.57, RB −0.58,
TE −0.15, WR −0.42; lasso −0.49, −0.04, −2.07, −0.18; blend +1.29, +0.79, −1.44, +0.61.
Each tested input's gain by season and position: `outputs/fantasy-projections/gains.csv`.

## The three cuts (against the ECR bar)
| | R1 | Lasso | Blend |
|---|---|---|---|
| QB (1,302 rows) | −1.57% | −0.49% | +1.29% (+0.60 to +1.95) |
| ECR top 36 (5,367) | −0.88% | **−1.21% (−2.30 to −0.30)** | +0.02% |
| Departure weeks (1,170) | **−1.91%** | **−1.87% (−3.56 to −0.17)** | +0.12% |

## The test table
Claude's bets are the brief's; "pooled" is 2022-2024. Column tests: beside the rung they extend,
against 19 shuffled copies, with a 1-point-per-standard-deviation planted effect.

| Test | Bet | Result | Verdict |
|---|---|---|---|
| I995 composing pays where volume just changed | 50%; 2x the average gain | R1 over the box lasso, 2019-2024: changed rows +3.03%, all +2.05% (1.5x); changed less unchanged +1.44 points (+0.94 to +1.96) | held, smaller |
| I1004 ECR's edge is early season and new faces | 55%; weeks 1-4 carry 2x their share | Lasso: weeks 1-4 0.2x, rookies 1.7x, movers 1.0x; R1: 1.7x, 1.2x, 2.4x. No per-row difference is clear | not held |
| I1010 net + fixed line + vacated-live beats R1 | 45%; +0.1% | +0.37% (+0.08 to +0.65); seasons +0.62 / +0.37 / +0.08; 2019-2021 −0.58% (−1.20 to +0.03) | held, small (the net does it, not vacated-live) |
| I1011 a QB's missing receivers and linemen | 25%; +0.2% QB | lasso +0.09% (−0.09 to +0.27), net +0.15% (−0.33 to +0.62) | failed |
| I1012 who takes over | 40%; +0.8% departure | lasso −0.06% (−0.30 to +0.17), net +0.07% (−0.61 to +0.75); the plant is found (+9% to +10%) | failed |
| H266 the opposing defense as columns | (held in exploration) | lasso +0.00% (−0.11 to +0.11), net **−0.22% (−0.45 to −0.01)** | doesn't stay |
| H269 ranges by the experts' disagreement | CEO 30%; +0.3% | **−0.90% (−1.16 to −0.65)**, every season | pays: no |
| H275 the net gains more on experts' columns | CEO 40%, Claude 40%; +0.4 points | the net's edge over the lasso: raw columns −0.09%, experts' +0.31%; difference +0.41 points (−0.16 to +1.16) | not shown: right direction and size, interval includes zero |
| H276 a working run game helps the QB | CEO 25%, Claude 20%; +0.2% QB | −0.03% (−0.55 to +0.47), beats 1 of 19 copies | failed |
| I1013 its plain twin: pressure alone | 30%; +0.2% QB | −0.48% (−1.02 to +0.02) | failed |

**What the QB nulls can see** (W37): at 1 point per standard deviation the planted effect was
**not** found on QB rows (1,302); at 2 points it was (+2.0% to +3.1%). I1011, H276 and I1013 rule out
effects of that size or larger, not smaller ones.

**Custom formats** (technical call 1 of the brief): R1's line scored plus the model's half-PPR
adjustment ties the direct fit, except standard scoring with the lasso: −0.20% (−0.43 to −0.04).

## Terms
No new terms.

## Findings
`F1030`-`F1036` in [FINDINGS.md](../FINDINGS.md).

## The case against
- **The ECR track's edge is small and new.** +0.18% in 2022, +0.39% in 2023. It is +0.02% on ECR's
  top 36, the players anyone starts, and −1.44% at tight end.
- **"Matches ECR" hides where it loses:** −1.21% on the top 36 and −1.87% in departure weeks, both
  clear. QB is no longer the hole it was.
- **Which experts exist was chosen while looking at 2022-2024.** Expect less on new seasons.
- **The bar was chosen on the test rows** (which favours it), but the blend's base was settled
  after both bases had been seen (which could favour us; the one kept is the lower-scoring one).
- **The ranges' method switch is one more choice** the models make on past loss.
- **Departure weeks are flagged at inactives**, so a Saturday user can get less than those rows show.
- **The vault may not be openable as planned**, so this result may have no unseen-season check soon.
- **What would change the answer:** 2025, or live 2026-27 weeks in the ledger.

## Pitfalls
- A kickoff-stamped input (`dline-play`) tripped the leak assert; it is now named where it is joined.
- The scramble check first failed on flexed games whose kickoffs had been scrambled.
- The vacated-live and takeover rungs look good on departure rows and add nothing overall.
- `ruff format src tests` reformats about 85 files this project doesn't own; format only your own paths.

## Slips
- The first build read `team-efficiency`'s 2025 rows into memory and dropped them unused (its saved
  history holds 2025). Nothing was fitted or scored on them; the reader now stops at 2024 and the
  rebuilt frame is identical.
- Checking which histories reach 2025, I read their latest dates and row counts (no values).
- The ECR track was first built on the net (decision 0110, call 1).
- Catch rate comes from box scores, not `skill-over-expected` as the brief's "Builds on" says. The
  exploration did the same, so the brief's numbers were measured this way.

## Not looked at
- Ideas that fit but weren't run: **I8** (ECR under-projects home players) and **I6** (ECR
  over-projects questionable stars), both homed in night batch N11, which waits for new seasons.
  I945 and I941 were already closed (night batch D13).
- Kickers, defenses, rest of season, rookies as their own model, weekly automation.
- The live run: `crude-forecaster`'s next-game lassos aren't in it, and their pins don't exist.
- 2025 depth charts (daily) and injury reports were never read.

## Could be improved
1. Vacated-live and who-takes-over on departure rows only (I1150).
2. Tight end: the lasso and the blend both lose there.
3. Pins and a live path for the crude forecaster's next-game lassos.

## Don't redo
Defense columns, QB run-game, pressure or missing-teammate columns, disagreement-sized ranges and
who-takes-over columns, as built here.

## Interface card
| | |
|---|---|
| **Inputs** | `player-opportunity` 2, `participation` (trees_week, active) 1, `availability` (next_logit) 1, `td-expert` 1, `crude-forecaster` (next-game lassos, unpinned), `elo` 1, the openers table part, ECR (the `ecr_blend` variant only). Built into the frame but feeding only tests and row labels: `vacated-live`, `team-efficiency`, `dline-play` |
| **Outputs** | `outputs/fantasy-projections/<variant>/<run_id>/history.parquet`: `r1` (the stat line, 9 quantities, and points), `lasso`, `net`, `ecr_blend`; points for half-PPR, PPR and standard; mean, q10, q50, q90 |
| **Level of detail** | player-game (QB, RB, WR, TE), next game |
| **Interval** | weekly; 2020 on (ECR blend 2021 on) |
| **Cadence** | in_season |
| **Known at** | the Saturday run (the Thursday run for Thursday games) |
| **How to use it** | `lasso` anywhere; never compare an `ecr_*` variant with ECR as if it were independent; forecasts assume he plays |
| **Feeds** | start-sit, the prediction ledger (gate 3), rest-of-season (v2) |

## Publish commands and pins (not run)
After the merge, from `pcf/` on the main checkout:

```powershell
uv run python projects/fantasy-projections/build/01_frame.py
```
then `03_bar.py`, `05_means.py box expert_lasso expert_net`, `08_ecr.py`, `12_outputs.py` in the same
folder, in that order. `06_ladder.py` rewrites the ladder table. Those write to `pcf/data`, with
new run ids.

Pins to add in `registry.yaml`:
- `fantasy-projections`: `history_runs` for `r1`, `lasso`, `ecr_blend` (the run ids `12_outputs.py`
  prints; `net` only if the CEO lets it ship).
- `crude-forecaster`: `receiving_next_lasso: 1e66e90ae44746c6890ac143ffdf22d5`,
  `rushing_next_lasso: 43a6d6b7b0354c438ad9a186a68213c9`,
  `passing_next_lasso: 4f33e228c0eb4f5ab3c407e968333397`,
  `qb_rushing_next_lasso: 2cd4858ae70f4e31848551567d9f7142`; then drop `sources.CRUDE_RUNS`.

## Technical calls, for veto
Decision [0110](../../docs/decisions/0110-fantasy-projections-v1-build-calls.md).

## Open questions for the CEO
1. The blend on the lasso (frozen) or on the net?
2. Does vacated-live go in for departure weeks, though it doesn't change the total?
3. Do the input experts open their 2025 vaults so this one can?
