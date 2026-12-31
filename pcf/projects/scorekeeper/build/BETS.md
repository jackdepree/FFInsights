# scorekeeper v1: bets and pass rules

Written 2026-12-31, before any scored run of this build. The only real numbers looked at first
are the exploration's and a check that the new crew-effect code reproduces its stadium repeat
(no predictor against the target). Odds and ranges are the brief's unless marked new.

## Setup every test shares

- Target: a team's next-season road-only rate. Score: correlation with it, season means taken out.
  Differences have a 90% interval from resampling teams (2,000 draws).
- Predictor seasons 2009-2023, targets 2010-2024. **Held out: targets 2021-2024** (128
  team-seasons). Earlier-seasons check (W14): targets 2010-2020.
- Every crew effect for season y is fitted on seasons before y.
- Neutral-site games are left out. 2025 is not read.
- **"Cleaned" means rung 3** (stadium's last three seasons, shrunk) unless rung 4 passes T4.

## Tests

| # | Test | Passes when | Claude odds | Expected |
|---|---|---|---|---|
| T1 | Cleaned beats plain, each strong column | that column's held-out interval is above 0. The brief's claim "the strong four beat plain" holds only if all four do | 75% on 3+ of 4 (brief) | gain in r 0 to +0.15 |
| T2 | Cleaned beats shuffled crew effects, each strong column | cleaned beats at least 95% of 200 shuffles (stadiums' effects swapped within a season), held-out targets | 85% a column (new) | share beaten 0.8 to 1.0 |
| T3 | Cleaned ties or beats road x3 | no strong column's held-out interval is wholly below 0. **Cleaning is parked** (rule ships with the break table) if the mean over the four is wholly below 0 | 85% not parked (new) | see T5 |
| T4 | Rung 4 replaces rung 3 | held-out mean gain over the strong four has its interval above 0; else the tie goes to rung 3 | 35% (new) | +0.01, 80% -0.01 to +0.04 |
| T5 | Rung 4 beats road x3 | held-out mean over the strong four, interval above 0 | 50% (brief) | +0.02, 80% -0.02 to +0.06 |
| T6 | A weak column (QB hits, passes defensed, receivers named) is cleaned | its held-out cleaned-minus-plain interval is above 0; else it stays raw | 20% each (new) | -0.03 to +0.06 |
| T7 | I2100 (new): road x3 applied to cleaned plays beats raw road x3 | held-out mean over the strong four, interval above 0 | 45% | +0.02, 80% -0.02 to +0.07 |
| T8 | W14: no reversal on 2010-2020 | no strong column (and not their mean) has cleaned-minus-plain wholly below 0 there. A reversal blocks shipping | 95% pass (new) | |
| T9 | Downstream (reported only): crude yardstick, run shares cleaned against raw | cleaned-minus-raw gain of +0.2% or more | 30% (brief) | +0.05%, 80% -0.2% to +0.5% |
| T10 | Reliability matches exploration (the brief's success line) | assisted, run_middle and run_end have the three largest crew shares (lowest mean reliability) of the seven cleaned-or-weak columns | 80% | |
| T11 | Break table | pressure 2018 and man 2023 are listed as `recorder` or `recorder, flagged` | 90% | |
| T12 | Tenants of a shared building agree (assumption) | per strong column, the tenants' squared gap is below 95% of random same-season team pairs' | 70% all four | |
| T13 | Crews change (assumption) | strong columns' share of stadium-seasons beyond 3 robust sd of the last three is over 1% (normal: 0.27%) | 70% over 1% | 0.5% to 4% |

## Power check (`power.py`, 100 simulated runs each way, before any scoring)

Dice on the real schedule and play counts; team spread set so the road rate's spread matches the
data's. Planted = stadium leans as wide as the observed ones; nothing planted = no lean.

| Rule | Planted | Nothing planted |
|---|---|---|
| T1, one column (rung 3, held out) | 44% | 6% |
| T1, three or more of four | 18% | 0% |
| **T1 as worded, all four** | **3%** | 0% |
| Mean of four beats plain, held out (not a pass rule) | 86% | 4% |
| Mean of four beats plain, targets 2010-2024 (not a pass rule) | 99% | 1% |
| T2, one column / all four | 69% / 22% | 6% / 0% |
| T4 | 31% | 18% |
| T5 | 24% | 19% |
| T7 (rung 4) | 43% | 2% |
| T6, one weak column | | about 4% |
| T12, share of columns agreeing | 100% | 5% |
| T13, share of runs over 1% | 100% | 0% |
| T11 style: a recorder-only shift read as recorder / a football shift read as football | 100% / 100% | any `recorder` listed: 2% |

What this says, stated before the scores:

- **T1 as the brief words it will very likely fail even if the leans are real and as big as the
  exploration saw.** Four seasons are too few for four separate verdicts. The rule stays as
  worded. The mean over the four (held out, and over 2010-2024) is reported beside it and can't
  turn a T1 fail into a pass. After this check my own odds for T1 on 3+ columns are 30%, not 75%.
- **T5 and T4 can't separate signal from nothing** (24% against 19%; 31% against 18%). Road x3
  loses to the plain rate in the dice when nothing is planted, so "beats road x3" alone is no
  evidence of a crew effect. Read either only beside T1 and T2.
- T3 and T8 are guards: a pass says little.

## Against the result, noted now

The columns were picked by the exploration using every season, held-out ones included. A pass on
2021-2024 is held out for the fitting, not for the choice of columns.

## Addendum on T9, written after the scored run

The build chat's call on the downstream test arrived after it had run, so **this note was not
written before scoring.** T9's row above (cleaned against raw on the crude forecast, 30% for
+0.2% or more) was committed before (fefc4589) and is unchanged.

- **Why the brief's version can't be run:** line-play reads no run direction. Its run rating is
  PFR's yards before contact.
- **The 30% is the brief's,** set for a reader inside line-play. This isn't that reader.
- Three versions are compared: the crude forecast without the shares, with raw, with cleaned.
