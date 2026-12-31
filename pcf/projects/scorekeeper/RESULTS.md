# Results: Scorekeeper (`scorekeeper`)

**Date:** 2026-12-31 · **Brief:** [BRIEF.md](BRIEF.md) · **Bets:** [build/BETS.md](build/BETS.md)
(committed before the scored run) · **Status:** validating · **MLflow:** not logged yet (publish step)

## In short

Stadiums do lean on the charted columns, and the leans repeat. Taking them out helped on
2010-2020, but **on the held-out seasons 2021-2024 it passed the brief's main test for one
column of the four** (run to the end). Assisted-tackle share got clearly worse once cleaned.
**The review: use the CEO's rule, road games x3, for a team's season rate, and don't use a cleaned
column by default.** Cleaning only ties that rule, and a tie goes to the simpler method (charter k).

**Against the frame.** The brief expected the strong four to beat the plain rate. Run-middle and
assisted didn't on 2021-2024, the shrinkage model (rung 4) was worse than the three-season mean,
and the two tenants of a building don't agree on pass-middle or assisted. The stadium leans and
the reliability order matched the exploration.

**Vault:** not opened. The code refuses 2025, and with four held-out seasons this mixed, one more
season couldn't settle anything, so no vault command is proposed. **Versions tried:** 1 (rungs 3
and 4).

| Check | Result |
|---|---|
| Signal against shuffled stadiums | run-end and pass-middle pass (100% of shuffles beaten); run-middle 70% and assisted 5% fail |
| Calibration and range coverage | 80% ranges on a stadium's lean are too narrow: they hold 42-66% on the strong four |
| Leakage | pass: season y's effect uses earlier seasons only (test), reads only through the gateway (scan), 2025 refused |
| Football sanity (CEO review) | pending; flag: cleaned assisted share in 2021 |
| CEO spot-check | pending |

## The numbers

Correlation with the team's next-season road-only rate, season means out. Gain = cleaned
(rung 3) minus plain, 90% interval.

| Column | Held out 2021-24: plain → cleaned | gain | 2010-20: plain → cleaned | gain |
|---|---|---|---|---|
| Run to the end | .154 → .309 | +.154 [+.027, +.265] | .318 → .349 | +.031 [-.026, +.089] |
| Pass over the middle | .346 → .389 | +.044 [-.062, +.131] | .230 → .330 | +.100 [+.038, +.169] |
| Run up the middle | .396 → .363 | -.034 [-.105, +.044] | .281 → .312 | +.031 [-.014, +.070] |
| Assisted tackles | .181 → .068 | **-.113 [-.213, -.012]** | .088 → .201 | +.113 [+.038, +.178] |
| Mean of the four | | +.013 [-.051, +.071] | | +.069 [+.034, +.099] |

Gains by season: [build/results/gains_per_season.csv](build/results/gains_per_season.csv).
Assisted's held-out loss is largest in 2021 (-.34), the season its league rate jumped 23%.

## The review (the build chat, 2026-12-31, after the score)

The numbers repeat exactly (`build/review_checks.py`). The build first recommended the cleaned run-end and pass-middle columns, because they beat the plain rate. The right bar is the simpler method that already does: the CEO's rule (road games count three times). Gains in correlation, 90% interval:

| Column | Rule over plain, 2010-24 | Cleaned over the rule, 2010-24 | Cleaned over the rule, 2021-24 |
|---|---|---|---|
| Run up the middle | **+.040 [+.014, +.059]** | -.023 [-.055, +.008] | -.057 [-.122, +.011] |
| Run to the end | +.018 [-.015, +.046] | +.036 [-.014, +.091] | +.087 [-.009, +.172] |
| Assisted tackles | **+.075 [+.021, +.129]** | +.002 [-.050, +.050] | -.103 [-.210, +.011] |
| Pass over the middle | **+.071 [+.034, +.107]** | +.014 [-.017, +.043] | +.024 [-.040, +.086] |
| Mean of the four | **+.051 [+.030, +.070]** | +.007 [-.017, +.032] | -.012 [-.063, +.037] |

- **Cleaning never clearly beats the rule,** on any column or span, so the rule is what to use for a team's season rate. On 2021-24 alone the rule's own gain over plain isn't clear either (+.025, -.008 to +.054).
- **Run to the end is the one lead for cleaning.** It isn't one team, but without 2024 its held-out gain over plain is +.127 (-.008 to +.241).
- **What the build ships:** the rule, the stadium-lean table and the break table. The cleaned plays are saved for a reader that needs a value per play, which must test them itself.

## Bets, scored

| # | Test | Claude odds | Result |
|---|---|---|---|
| T1 | Cleaned beats plain on the strong four | 75% on 3+ | **Failed:** 1 of 4. Its power was 3% for all four, so a fail says little by itself |
| T2 | Beats 95% of shuffles | 85% a column | 2 of 4 |
| T3 | Ties or beats road x3 | 85% not parked | Passed: mean -.012 [-.063, +.037], no column wholly below |
| T4 | Rung 4 replaces rung 3 | 35% | No: -.040 [-.070, -.007]. Rung 3 is the champion |
| T5 | Rung 4 beats road x3 | 50% | Failed: -.052 [-.115, +.016] |
| T6 | A weak column is cleaned | 20% each | None: QB hits -.008, passes defensed +.035 [-.024, +.090], receivers named .000. All stay raw |
| T7 | I2100: road x3 on cleaned plays | 45% | Failed: -.001 [-.037, +.030] |
| T8 | No reversal on 2010-2020 | 95% | Passed |
| T9 | Downstream yards gain of 0.2%+ | 30% | Failed: cleaned against raw -0.016% [-0.092, +0.061] squared error; range score 0.12% worse [0.04, 0.20] |
| T10 | Three most crew-affected are assisted, run-middle, run-end | 80% | Held |
| T11 | Pressure 2018 and man 2023 read as the recorder | 90% | Held after a fix; as first run, man 2023 read "unclear" (see below) |
| T12 | Tenants closer than strangers, all four | 70% | Failed: run-middle and run-end yes, pass-middle (ratio 1.21) and assisted (1.04) no |
| T13 | Over 1% of stadium-seasons are far from the last three | 70% | Held: 1.3% to 2.2% on the strong four (normal curve 0.27%) |

**Changed after seeing output:** the break table's pass-outcome reader. It read EPA a dropback as
a percent change, but EPA averages near zero, so it printed changes like +4528% and never counted
as tight. It now reads the share of dropbacks with EPA above 0. No pass rule changed. The first
table is kept in [build/results/breaks_as_run.csv](build/results/breaks_as_run.csv).

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F2000 | A stadium's lean on run location, run end, assisted tackles and pass middle repeats season to season (r .70-.84; offense and defense agree .69-.88); on QB hits, passes defensed and receivers named it barely does (.16-.28) | reproduces the exploration with package code | strong | 2006-2024 |
| F2001 | Taking the lean out of run-to-the-end share carries to the next season's road rate better: +.154 on 2021-24, +.031 (not clear) on 2010-20 | `build/results/results.json` | suggestive | team-season |
| F2002 | The same for pass-over-the-middle share: +.100 on 2010-20, +.044 (not clear) on 2021-24; beats every shuffle | same | suggestive | team-season |
| F2003 | Cleaned assisted share helped on 2010-20 (+.113) and hurt on 2021-24 (-.113): a lean learned before a league-wide scoring change can mislead after it | same | suggestive (the cause is a guess) | team-season |
| F2004 | The shrinkage model with crew resets and break terms predicts stadiums' own leans a little better than the three-season mean but the team target worse (-.040 held out) | same | strong on this data | method |
| F2005 | Road x3 beats the plain rate on 2010-20 (+.057 [+.032, +.078]); on 2021-24 it is not clear (+.025 [-.008, +.054]) | same | suggestive | team-season |
| F2006 | A building's two tenants agree more than strangers on run location and run end, not on pass middle or assisted share | T12 | suggestive (24 pairs) | 2006-2024 |
| F2007 | QB hits, passes defensed and receivers named gain nothing clear from cleaning | T6 | strong as a null at this size | team-season |
| F2008 | A team's run-middle and run-end shares, raw or cleaned, add nothing to a player's next-game rushing yards | T9, 10,207 rows, 2019-2024 | strong | player-game |

## Downstream (reported only, a build-chat call)

The brief's version can't be run: line-play reads no run direction. The stand-in adds a team's
run-middle and run-end shares (previous 8 games) to the crude forecast of a player's next-game
rushing yards. The brief's 30% odds were set for line-play's reader, not this one.

| Comparison | Squared error removed (90%) | Range score gain (90%) |
|---|---|---|
| Raw shares, against none | +0.007% [-0.065, +0.077] | +0.060% [-0.002, +0.124] |
| Cleaned shares, against none | -0.009% [-0.051, +0.029] | -0.059% [-0.123, +0.003] |
| Cleaned against raw | -0.016% [-0.092, +0.061] | -0.119% [-0.200, -0.042] |

**Raw adds nothing clear over none, so the raw-against-cleaned comparison says little** about
whether cleaning is worth anything downstream.

## The ladder

| Rung | Method | Against the rung below | Takeaway |
|---|---|---|---|
| 1 | plain rate | | |
| 2 | road x3 (the CEO's) | better on 2010-20, tie on 2021-24 | road games carry less of the recorder |
| 3 | last three seasons' lean, shrunk | tie with road x3; mean beats plain on 2010-20 | a tie, so rung 2 (the simpler) is what to use |
| 4 | shrinkage model, breaks, crew changes | worse on the target | stop |

## Where it misses

- **Ranges too narrow** (80% holds 42-66% on the strong four): a stadium's observed lean also
  moves with which stadiums its teams visit, which the sampling noise leaves out. Don't read
  q10-q90 as honest.
- **After a league-wide break** (assisted 2021) old leans can be wrong in size.
- The fixed miss lenses don't apply: this isn't a per-row forecast of an outcome.

## The case against

- **One pass in four on held out** is weak: run-end's interval starts at +.027, and four columns
  at 90% give a fair chance of one lucky pass. On 2010-20 run-end's own gain isn't clear, so no
  column passed on both spans.
- **The columns were chosen using every season,** held-out ones included.
- **The "lean" may not be all recorder.** A home team that plays differently at home than on the
  road looks the same, and tenants don't agree on pass middle (F2006).
- The power check says the main test couldn't see an effect of the expected size, so neither the
  pass nor the fails are decisive. What would settle it: more held-out seasons.

## Pitfalls

- A relative change is meaningless for an average near zero (EPA).
- With nothing planted, "cleaned beats road x3" still passed about 20% of the time in the dice.
- Tenants can't be tested against sampling noise alone: their road schedules differ.

## Not looked at

Season-level and team-level recorder effects, FTN columns, the measurement-error correction beyond
shrinkage, and 2025.

Open ideas that touch these columns, not run: **I1272** and **I1274** (a lineman's own run gap)
are autopilot cards at the player level; this build cleans a team's share of runs to the end, not
a man's gap. No other open idea fit.

## Could be improved

Widen the ranges with the road schedule's leans; refit after a league-wide break; test the cleaned
pass-middle share as an input to whichever expert next uses pass location.

## Don't redo

The shrinkage model as built (rung 4); cleaning QB hits, passes defensed or receivers named for a
team-season forecast; run shares as a next-game rushing input.

## Interface card

| | |
|---|---|
| **Inputs** | play (pbp, participation, ftn), game schedule, player_game (pfr, ngs, break table only) |
| **Outputs** | `outputs/scorekeeper/rung3/<run_id>/history.parquet`: `crew_effect_<column>` per stadium-season (mean, q10, q50, q90); `plays_clean/<run_id>/<season>.parquet`: cleaned strong four per play; `report/`: reliability and break tables |
| **Level of detail** | stadium-season; play |
| **Interval** | once a season |
| **Cadence** | retrospective |
| **Known at** | 1 September of season y, from seasons before y |
| **How to use it** | for a team's season rate, weight road games x3; read the lean and break tables as warnings; no cleaned column by default; ranges too narrow |
| **Feeds** | nothing yet |

## Shipped experts that read a crew-linked column today

None was changed. From the code on this branch:

| Column | Read by |
|---|---|
| pass location | tables `catch_expected`, `opportunity`, `touchdowns`; player-style; roles-archetypes; voe |
| run location / gap | tables `opportunity`, `touchdowns` (so xFP and xTD); player-style; roles-archetypes; voe (which defender a run goes to) |
| assisted tackles | participation-live; player-style; roles-archetypes (both); skill-over-expected; voe |
| QB hits | tables `catch_expected`, `tendencies`; line-play; participation-live; player-style; qb-talent; stabilization; team-capital; war; roles-archetypes (both); voe |
| passes defensed | participation-live; player-style; roles-archetypes (both); voe |
| receiver named | crude-forecaster; player-opportunity; aging; qb-talent; skill-over-expected; stabilization; vacated-opportunity; war; voe; tables `opportunity`, `touchdowns` |

The brief said dline-play, dline-run, schemes-v2 and context read run or pass location, and that
line-play has a run direction. On main none of their code names those columns, and line-play's run
rating is PFR's yards before contact.

## Open questions for the CEO

1. Settled by the tie rule unless the CEO objects: the road x3 rule and the tables ship; cleaned plays are saved, not recommended.
2. Does a column moving with the stadium (not the team) change how you read any scheme number you
   use?
