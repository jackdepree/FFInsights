# Results: Fantasy projections v1 (`fantasy-projections`)

**Date:** 2026-12-24, blend switched 2026-12-26 · **Brief:** [BRIEF.md](BRIEF.md) · **Bets:** [BUILD_BETS.md](BUILD_BETS.md) ·
**MLflow:** experiment `fantasy-projections` in this worktree's store · **Champion:** none registered

## In short
Run on `player-opportunity` version 3 (round three's team pies). On 2022-2024 **both tracks pass
their ship tests**. The ECR-free lasso matches FantasyPros' consensus (−0.34%, 90% −1.04% to
+0.32%), and the blend of the consensus with our **net** beats it (**+0.87%, +0.57% to +1.15%**;
the base moved from the lasso on 2026-12-26, the CEO's call, made after seeing these seasons).
Neither reaches the peak goal of beating it without using it. **The 2025 vault is closed**, and
opening it needs 2025 histories from 14 inputs first ([FREEZE.md](FREEZE.md)).

Gains are the share of the **range score** removed (the average miss of the 10th, 50th and 90th
percentile forecasts, in half-PPR points; lower is better). Rows: 12,650 player-games ECR ranked
for Sunday and Monday games. +1% is about 0.012 points per player-game.

**Against the frame:** the ECR-free track did better than the brief's amended expectation ("more
likely than not to miss"). Who-takes-over added nothing, against a bet of +0.8% in departure weeks.
The blend on the lasso (+0.54%) matched the exploration's +0.53%; on the net it is +0.87%. The rest
matched.

## The blend on the net (2026-12-26)
"Switch the fantasy blend to the neural net" (the CEO, in the build chat, 2026-12-26). Only the blend's base changed: the same weight rule (per position and week, on earlier
weeks) and the same ranges. The lasso blend is kept beside it. Odds for PPR and standard were
committed first (BUILD_BETS), with half-PPR already seen. **Nothing reverses**: no format against
ECR, and not on 2021, the one earlier season with an ECR bar.

| 2022-2024, 12,650 rows | Against ECR (90%) | Lasso blend against ECR | Net over lasso blend (90%) |
|---|---|---|---|
| Half-PPR | **+0.87% (+0.57 to +1.15)** | +0.54% (+0.16 to +0.91) | +0.32% (+0.06 to +0.64) |
| PPR | **+0.91% (+0.62 to +1.17)** | +0.66% (+0.28 to +1.00) | +0.25% (−0.00 to +0.58) |
| Standard | **+0.92% (+0.66 to +1.17)** | +0.81% (+0.52 to +1.10) | +0.11% (−0.05 to +0.29) |
| Half-PPR, 2021 (4,220 rows) | +0.69% (+0.20 to +1.21) | +0.50% (+0.06 to +0.94) | +0.20% (−0.09 to +0.47) |
| PPR, 2021 | +0.70% (+0.27 to +1.18) | +0.55% (+0.14 to +1.01) | +0.15% (−0.11 to +0.42) |
| Standard, 2021 | +0.64% (+0.27 to +1.08) | +0.54% (+0.06 to +1.07) | +0.11% (−0.14 to +0.36) |

2021 is a thin check: the bar is first fitted there and the blend's weight has few earlier weeks.
ECR ranks start in 2020, so 2019-2020 can't be scored.

| Against ECR | 2022 | 2023 | 2024 | QB | RB | WR | TE |
|---|---|---|---|---|---|---|---|
| Half-PPR | +1.04 (0.46, 1.62) | +0.57 (0.10, 1.06) | +1.02 (0.46, 1.57) | +1.51 (0.83, 2.16) | +1.33 (0.55, 2.07) | +0.52 (0.22, 0.82) | +0.32 (−0.28, 0.89) |
| PPR | +1.10 (0.53, 1.70) | +0.62 (0.21, 1.03) | +1.01 (0.50, 1.50) | +1.40 (0.76, 2.04) | +1.33 (0.56, 2.05) | +0.72 (0.39, 1.06) | +0.27 (−0.17, 0.70) |
| Standard | +1.09 (0.58, 1.61) | +0.72 (0.39, 1.07) | +0.96 (0.46, 1.51) | +1.54 (0.86, 2.19) | +1.28 (0.65, 1.91) | +0.49 (0.20, 0.79) | +0.63 (0.22, 1.06) |

| Net over lasso blend | 2022 | 2023 | 2024 | QB | RB | WR | TE |
|---|---|---|---|---|---|---|---|
| Half-PPR | +0.74 | +0.07 | +0.13 | +0.24 | +0.11 | −0.07 | +1.78 |
| PPR | +0.70 | −0.06 | +0.08 | +0.30 | −0.21 | −0.06 | +1.71 |
| Standard | +0.24 | +0.01 | +0.09 | +0.15 | +0.03 | −0.11 | +0.80 |

**Where the gain over the lasso blend comes from:** mostly 2022, and tight end (lasso blend −1.49%
against ECR, net blend +0.32%, a tie; its tight-end weight is 0.49 against 0.11). In 2023-2024 the
two bases are nearly level.

| 80% range coverage | QB | RB | WR | TE | All |
|---|---|---|---|---|---|
| Half-PPR | 80.4 | 81.6 | 81.2 | 80.3 | 81.0 |
| PPR | 80.6 | 82.1 | 81.1 | 79.5 | 81.0 |
| Standard | 80.4 | 81.0 | 81.0 | 81.5 | 81.1 |

**Checks** (`build/16_netchecks.py`)
- **Seeds:** the net is five fixed seeds (0-4) averaged. Four other sets of five give, against ECR:
  half-PPR +0.94% to +1.03% (shipped set +0.87%); PPR +1.03% to +1.10% (shipped +0.91%); standard +0.96% to +0.97% (shipped +0.92%). The shipped set is the lowest of the five in every format, so the headline isn't a lucky draw.
- **Rebuild:** the net walked and blended again from scratch equals the saved history in all three formats
  (22,053 rows each, largest difference 0.0).
- **Leaks:** with later weeks deleted and the outcomes from the cutoff week on shuffled (cutoffs
  2022 week 10, 2024 week 10), the net's, the bar's and the blend's forecasts and ranges up to the
  cutoff are unchanged (largest difference 0.0). The input scramble check passes too.
- **Shuffled copies:** with the net's forecasts shuffled within position and week, the blend adds
  −0.25% to +0.01% (19 copies, half-PPR); the real +0.87% beats all 19. The lasso blend never had
  this check, nor a planted effect.

**Bets.** PPR against ECR +0.90% middle: got +0.91%. Standard +1.10% (0.80 to 1.40): +0.92%. Over
the lasso blend +0.25% each: PPR +0.25% (not clear), standard +0.11% (a tie); both inside. Tight end
stays behind ECR in PPR (85%): **wrong**, +0.27%. No reversal on 2021 (90%): held. Smaller gain over
the lasso blend in 2023-2024 than 2022 (70%): held.

## Version 3 against version 2
Run before the switch: the blend rows are the lasso base unless they say net.

Same procedure, rules and seeds, on identical rows with an identical ECR bar
(`build/14_versions.py`). Only the columns `player-opportunity` feeds changed: player targets and
carries (rung `rung4_pies`; team totals are unchanged), with no new nulls.

| Half-PPR, 2022-2024 | Score v2 → v3 | Against ECR, v2 | Against ECR, v3 | v3 over v2 (90%) |
|---|---|---|---|---|
| R1 | 1.2191 → 1.2186 | −0.60% | −0.56% | +0.04% (−0.02 to +0.10) |
| Lasso | 1.2177 → 1.2159 | −0.49% | −0.34% | **+0.15% (+0.02 to +0.28)** |
| Net | 1.2145 → 1.2125 | −0.22% | −0.06% | **+0.17% (+0.07 to +0.26)** |
| Blend on the lasso (then shipped) | 1.2064 → 1.2052 | +0.44% | **+0.54%** | +0.10% (−0.07 to +0.27) |
| R4 | 1.2125 → 1.2117 | −0.06% | +0.01% | +0.07% (−0.03 to +0.17) |
| Blend on the net (shipped now) | 1.2024 → 1.2013 | +0.78% | +0.87% | +0.09% (−0.02 to +0.19) |

| v3 over v2 | 2022 | 2023 | 2024 | QB | RB | WR | TE | 2019-2021 |
|---|---|---|---|---|---|---|---|---|
| Lasso | +0.07 | +0.14 | +0.26 | +0.12 | +0.39 | +0.07 | +0.01 | +0.26% |
| Blend | +0.12 | +0.11 | +0.08 | −0.02 | +0.43 | −0.02 | −0.04 | +0.28% (tie) |

| Against ECR, by position (v2 → v3) | QB | RB | WR | TE |
|---|---|---|---|---|
| Lasso | −0.49 → −0.37 | −0.04 → +0.35 | −0.18 → −0.12 | −2.07 → −2.06 |
| Blend | +1.29 → +1.27 | +0.79 → +1.22 | +0.61 → +0.59 | **−1.44 → −1.49** |

**Tight end did not improve.** In PPR it got worse: lasso v3 over v2 −1.10% at tight end (from
−0.95% to −2.06% against ECR), blend −0.79% (−0.67% to −1.46%), with +0.76% and +0.34% at RB.

**Bets (BUILD_BETS addendum).** Lasso +0.20% middle, 55% interval above zero: got +0.15%, above
zero, inside the 80% range. Blend +0.07%, 40%: got +0.10%, a tie, inside. RB gains most (70%):
yes. Tight end stays behind (85%): yes. No ladder, column or hunch verdict changes (80%): held,
though one reason changed (below).

**What changed under version 3**
- **The net no longer loses to the lasso on 2019-2021** (−0.54%, −1.01 to −0.05, is now −0.37%,
  −0.79 to +0.07). The earlier-seasons check no longer blocks it. The ladder still stops at the
  lasso, because the net only ties it. F1035 is reworded.
- **Vacated-live's departure-week gain shrank** (lasso +0.60% → +0.27%, still clear; net +0.97% →
  +0.75%, no longer clear). Still left out; I1150 has a smaller prize. F1033 updated.
- **The opener's gain is now clear** (+0.14%, +0.01 to +0.28). It shipped already.
- **Standard scoring's custom-format gap is now a tie** (−0.16%, −0.45 to +0.03).
- Kept and killed columns, the ladder's choice, I-row outcomes and H269/H275/H276: unchanged.
  F1030-F1036 carry version 3's numbers; F1037 is new (what better volume is worth).

**A football flag** (rule h): version 3 gives 7 player-games more than 25 "carries if he plays"
(up to 32; version 2's largest was 23.5). None of them played, so no score includes them.

## Ship tests

| Test | ECR-free (lasso) | ECR track (blend) |
|---|---|---|
| Against the ECR bar | matches: −0.34% (−1.04 to +0.32): **pass** | beats: +0.87% (+0.57 to +1.15): **pass** |
| PPR / standard | −0.18% (−0.90 to +0.48) / −0.16% (−0.73 to +0.40) | +0.91% (+0.62 to +1.17) / +0.92% (+0.66 to +1.17) |
| Box-score baselines (all four) | beats: +2.11% lasso, +4.81% season, +5.29% 4-week, +9.14% last season: **pass** | (beats the ECR-free models) |
| 80% ranges | 81.5% (QB 80.9, RB 81.4, WR 81.4, TE 82.2): **pass** | 81.0% (80.3 to 81.6): **pass** |
| Earlier seasons 2019-2021 | tie against R1 (+0.19%); +2.09% over the box lasso: **no block** | 2021: +0.69% (+0.20 to +1.21): **no block** |

| Old bar and amended bar (R1, half-PPR, version 3) | Gain |
|---|---|
| R1 with Elo and no fix against the old bar (coarse ranges) | +0.31% (−0.26 to +0.87) |
| The same against the amended bar (ridge, smooth ranges) | −0.77% (−1.35 to −0.22) |
| The build's R1 against the old bar | +0.53% (−0.02 to +1.06) |
| The build's R1 against the amended bar | −0.56% (−1.12 to −0.03) |

**Reproduction** (run on version 2, which the exploration read). The exploration's R1 against its
ECR bar reproduces exactly on its rows (bar 1.2417, R1 1.2437, 13,257 rows, −0.16%). The difference
from the build: it scored 607 Thursday, Saturday and Friday rows and 3 defensive-back rows.

## The ladder
| Step | Score | Against the ECR bar | Against the step below | Bet | Kept? |
|---|---|---|---|---|---|
| 0 box lasso | 1.2454 | −2.49% | | | baseline |
| 1 R1 | 1.2186 | −0.56% | +1.96% over the box lasso | opener +0.1% | **ships.** Opener +0.14% (+0.01 to +0.28); starter fix +0.12% (−0.01 to +0.25), QB +0.77% |
| 2 lasso | 1.2159 | −0.34% | +0.22% (−0.41 to +0.70) | ties R1 | yes (ties R1; the net doesn't beat it) |
| 3 net | 1.2125 | −0.06% | +0.28% (−0.16 to +0.93) | +0.1% | **no:** a tie with the lasso; published beside it |
| 4 vacated-live | 1.2153 / 1.2127 | −0.29% / −0.07% | +0.05% / −0.02% | +0.03%, departure +0.2% | **no:** a tie overall; departure rows +0.27% / +0.75% |
| 5 who takes over | 1.2154 / 1.2123 | −0.30% / −0.04% | −0.01% / +0.03% | departure +0.8% | **no** |
| 6 blend (on the net) | 1.2013 | +0.87% | +0.32% over the lasso blend | +0.1% | **ships** |
| 6 R4 (on the lasso) | 1.2117 | +0.01% | −0.87% against the blend (−2.19 to −0.05) | +0.12% | no |

Scores with two numbers are lasso / net. The blend on the lasso was +0.54% (+0.16 to +0.91); R4 on
the net is +0.61% (+0.25 to +0.96).

**Per season (2022 / 2023 / 2024), against the ECR bar:** R1 −0.31 / −1.40 / +0.11; lasso
−0.45 / −0.75 / +0.27; blend +1.04 / +0.57 / +1.02. **Per position:** R1 QB −1.49, RB −0.58,
TE 0.00, WR −0.40; lasso above, blend in its own section. Each tested input's gain by season and position:
`outputs/fantasy-projections/gains.csv`.

## The three cuts (against the ECR bar)
| | R1 | Lasso | Blend |
|---|---|---|---|
| QB (1,302 rows) | −1.49% | −0.37% | +1.51% (+0.83 to +2.16) |
| ECR top 36 (5,367) | **−0.86% (−1.50 to −0.18)** | **−1.22% (−2.39 to −0.28)** | +0.58% (+0.27 to +0.87) |
| Departure weeks (1,170) | **−1.73%** | −1.63% (−3.44 to +0.01) | +0.34% |

## The test table
Claude's bets are the brief's; "pooled" is 2022-2024. Column tests: beside the rung they extend,
against 19 shuffled copies, with a 1-point-per-standard-deviation planted effect. Version 3 numbers.

| Test | Bet | Result | Verdict |
|---|---|---|---|
| I995 composing pays where volume just changed | 50%; 2x the average gain | R1 over the box lasso, 2019-2024: changed rows +3.13%, all +2.13% (1.5x); changed less unchanged +1.48 points (+0.95 to +2.01) | held, smaller |
| I1004 ECR's edge is early season and new faces | 55%; weeks 1-4 carry 2x their share | Lasso: weeks 1-4 0.4x, rookies 1.3x, movers 1.1x; R1: 2.2x, 1.5x, 2.4x. No per-row difference is clear | not held |
| I1010 net + fixed line + vacated-live beats R1 | 45%; +0.1% | +0.48% (+0.16 to +0.79); seasons +0.70 / +0.54 / +0.16; 2019-2021 −0.25% (−0.79 to +0.32) | held, small (the net does it, not vacated-live) |
| I1011 a QB's missing receivers and linemen | 25%; +0.2% QB | lasso +0.08% (−0.11 to +0.28), net +0.19% (−0.27 to +0.65) | failed |
| I1012 who takes over | 40%; +0.8% departure | lasso +0.01% (−0.22 to +0.23), net +0.04% (−0.67 to +0.72); the plant is found (+9% to +10%) | failed |
| H266 the opposing defense as columns | (held in exploration) | lasso +0.03% (−0.07 to +0.13), net −0.12% (−0.32 to +0.09) | doesn't stay |
| H269 ranges by the experts' disagreement | CEO 30%; +0.3% | **−0.86% (−1.10 to −0.62)**, every season | real yes, small; pays: no (closed; on the net blend −0.88%, −1.14 to −0.61) |
| H275 the net gains more on experts' columns | CEO 40%, Claude 40%; +0.4 points | the net's edge over the lasso: raw columns −0.09%, experts' +0.31%; difference +0.41 points (−0.14 to +1.14) | unclear (closed) |
| H276 a working run game helps the QB | CEO 25%, Claude 20%; +0.2% QB | +0.17% (−0.33 to +0.66), beats 1 of 19 copies | failed (closed) |
| I1013 its plain twin: pressure alone | 30%; +0.2% QB | −0.48% (−1.01 to +0.01) | failed |

H269, H275 and H276 closed as proposed under W39 (the CEO, 2026-12-24: "Merge player-opportunity,
publish it, and rerun fantasy on it").

**What the QB nulls can see** (W37): at 1 point per standard deviation the planted effect was
**not** found on QB rows (1,302); at 2 points it was (+2.0% to +3.1%). I1011, H276 and I1013 rule out
effects of that size or larger, not smaller ones.

**Custom formats** (technical call 1 of the brief): R1's line scored plus the model's half-PPR
adjustment ties the direct fit (standard scoring with the lasso: −0.16%, −0.45 to +0.03).

## Terms
No new terms.

## Findings
`F1030`-`F1037` in [FINDINGS.md](../FINDINGS.md).

## The case against
- **The ECR track's edge is small:** under 1%, about 0.01 points per player-game, +0.34% and not
  clear in departure weeks, a tie at tight end.
- **The blend's base was chosen after seeing the test seasons** (the CEO, on the half-PPR number).
  It overrides the simpler-on-a-tie default: without ECR the net only ties the lasso. Much of its
  edge over the lasso blend comes from 2022 (+0.74%, against +0.07% and +0.13%) and from tight end.
- **The shipped seeds are one draw:** other seed sets move the gain by up to 0.19% (all upward).
- **"Matches ECR" hides where it loses:** −1.22% on the top 36 (clear), −1.63% in departure weeks.
- **Version 3's columns were chosen on 2019-2024** (F1050 says so), so its gain here is not fresh
  evidence. Its unseen read (2026) is about volume, not this product.
- **Which experts exist was chosen while looking at 2022-2024.** Expect less on new seasons.
- **This is the second look** at these seasons for this product: the rerun followed seeing version 2.
- **The bar was chosen on the test rows** (which favours it).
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
| **Inputs** | `player-opportunity` 3, `participation` (trees_week, active) 1, `availability` (next_logit) 1, `td-expert` 1, `crude-forecaster` (next-game lassos, unpinned), `elo` 1, the openers table part, ECR (the `ecr_blend` variant only). Built into the frame but feeding only tests and row labels: `vacated-live`, `team-efficiency`, `dline-play` |
| **Outputs** | `outputs/fantasy-projections/<variant>/<run_id>/history.parquet`: `r1` (the stat line, 9 quantities, and points), `lasso`, `net`, `ecr_blend` (the ECR bar moved towards the **net**); points for half-PPR, PPR and standard; mean, q10, q50, q90 |
| **Level of detail** | player-game (QB, RB, WR, TE), next game |
| **Interval** | weekly; 2020 on (ECR blend 2021 on) |
| **Cadence** | in_season |
| **Known at** | the Saturday run (the Thursday run for Thursday games) |
| **How to use it** | `lasso` anywhere; never compare an `ecr_*` variant with ECR as if it were independent; forecasts assume he plays |
| **Feeds** | start-sit, the prediction ledger (gate 3), rest-of-season (v2) |

## Publish commands and pins (not run)
After the merge. Copying the build's histories keeps these run ids (the worktree must still exist):

```powershell
Copy-Item -Recurse "C:\Users\jacka\Documents\GitHub\FFInsights\.claude\worktrees\fantasy-v1-build-531c2f\pcf\data\outputs\fantasy-projections" "C:\Users\jacka\Documents\GitHub\FFInsights\pcf\data\outputs\fantasy-projections"
```

Run it only if the destination doesn't exist yet. The MLflow runs stay in the worktree's store. To
rebuild on main instead (new run ids), from `pcf/` run `build/01_frame.py`, `03_bar.py`,
`05_means.py box expert_lasso expert_net`, `08_ecr.py`, `12_outputs.py`.

Pins to add in `registry.yaml`:
- `fantasy-projections`, `history_runs`: `r1: daaf7c92af8e47a8abf56cc14f946a95`,
  `lasso: 6e342b343b1f4247b1a089db0e0a2d91`, `net: d24b87d44703485c88bf86466dbe79cc`,
  `ecr_blend: 8a6c54ee28b2497987d382dbb069c24c`. The copy also brings the lasso blend's old run,
  kept for comparison and not to be pinned.
- `crude-forecaster`: `receiving_next_lasso: 1e66e90ae44746c6890ac143ffdf22d5`,
  `rushing_next_lasso: 43a6d6b7b0354c438ad9a186a68213c9`,
  `passing_next_lasso: 4f33e228c0eb4f5ab3c407e968333397`,
  `qb_rushing_next_lasso: 2cd4858ae70f4e31848551567d9f7142`; then drop `sources.CRUDE_RUNS`.

## Technical calls, for veto
Decision [0110](../../docs/decisions/0110-fantasy-projections-v1-build-calls.md).

## Open questions for the CEO
1. ~~The blend on the lasso or on the net?~~ Closed, on the net: "Switch the fantasy blend to the neural net" (the CEO, in the build chat, 2026-12-26).
2. Does vacated-live go in for departure weeks, though it doesn't change the total?
3. Do the input experts open their 2025 vaults so this one can?
