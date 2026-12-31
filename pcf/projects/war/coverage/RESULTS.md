# Coverage and sacks: results (I1599, I1621, H399-H404, I1620, I1597, H394)

2026-12-28. Rules: [`RULES.md`](RULES.md), committed before any answer. Free cached data, 2016-2024. 2025 was not opened and 2026 was not read. Nothing in `src/` changed.

## The answer first
1. **We cannot say who covered whom well enough.** Our table puts the right defender first on **36.6%** of hidden known throws (the plain guess: 24.8%). The bet was 70%.
2. **Don't start hand charting to rate corners.**
3. **None of the five corner hunches could be tested.** With the effect we expected planted in the real data, each test found it less than 60% of the time, so no answer was opened. This is "can't see it", not "false".
4. **Sacks do come easier when the offense must pass (H394):** **+2.9 sacks per 100 dropbacks** with the same quarterback and the same defense.

## Every hunch and idea
"Planted" is how often the test found the expected effect when we put it there. Under 60%, the answer stays closed.

| Row | Claim | Verdict | Number | Planted found | Separate rebuild |
|---|---|---|---|---|---|
| I1599 | The table names the right man on 70% of throws | **Failed** | 36.6% (95% 35.8 to 37.4) | 66% against the plain guess: 100% | 36.6%, matches |
| I1621 | 70% to 90% right lifts a corner's repeat by 0.05 | **Can't see it** (answer was printed anyway, below) | target rate +0.049; yards a snap +0.086 | +0.04: 51% and 44% | +0.060 and +0.082; 41-48%; matches in outline |
| H400 | Rarely thrown at means covering well | **Can't see it** | not opened | +1%: 6% | 5%, matches |
| H401 | Man avoidance is the corner's, two-high zone the scheme's | **Can't see it** | not opened | gap 0.05: 11% | 12% on a looser sample |
| H402 | A checkdown is a mark for corners and safeties | **Can't see it** | not opened | +0.01: 8% | 13%, same side of the line |
| H403 | A throw after a long hold follows the corner less | **Can't see it** | not opened | gap 0.05: 12% | 11%, matches |
| H404 | Top corners show in yards a snap and completion over expected | **Can't see it** | not opened | +0.7%: 4% | 4%, matches |
| I1620 | One target rate against call and time beats the plain rate | **Can't see it** | not opened | +0.5%: 29% | 30%, matches |
| H399 | Some kinds of sack follow the rusher better | **Can't see it** (both splits) | not opened | gap 0.05: blitz 11%, pass likely 13% | 11% and 13%, matches |
| I1597 | Sacks against the situation forecast better than plain sacks | **Can't see it** | not opened | +0.4%: 33% | 32%, matches |
| H394 | Sacks come easier when the offense must pass | **Held** | +2.90 per 100 (95% +2.66 to +3.13; 80% +2.74 to +3.06) | +1.0: 100%; nothing: 2% | +2.90 (+2.66 to +3.13), matches |

## The table (I1599)
121,483 targeted throws, 2018-2024, each with a chance for each of the 11 defenders on the field.

- **Totals match PFR closely.** Mean miss per defender per game: completions 0.02 (mean total 1.16), incompletions 0.004 (0.57), yards 0.75 (13.0), touchdowns 0.01 (0.08).
- **Matching totals is not the same as naming the man.** Totals raise the grade from 27.7% to 36.6%, and no further.
- **By season** (table / plain): 2018 39/25, 2019 38/26, 2020 37/24, 2021 35/25, 2022 35/24, 2023 36/24, 2024 37/25.
- **It is too sure of itself.** When it says 40%, 58% or 97%, it is right 32%, 47% and 65% of the time.
- **The tackler is often not the charged man.** At least **16.8%** of solo-tackled completions have more tackles by a man than catches charged to him, and 7.6% were tackled by a man charged with no completion that game. The table's own estimate is that tackler and charged man agree on 72%. 15% of passes defended or intercepted are by a man PFR charged with no target.
- **The grade is on an unfair sample.** Only 12.4% of throws have a known man, all incompletions a defender reached. Against the rest they are deeper (11.5 air yards against 7.4), harder (0.59 completion chance against 0.68), more to receivers (69% against 58%), and 12.5% of their defenders are linemen against 1.9% of PFR targets (batted balls, noticed after the grade). Accuracy on the other throws is unknown.
- **PFR charges 124,444 targets** in these games, 107 of them to men never on the field for a throw.

## What a right answer is worth (I1621)
81,264 throws with a named man (81% of completions named by the tackle), treated as true. 796 corner-seasons with 200+ snaps, 463 season pairs, 181 men.

| Share right | 60% | 70% | 80% | 90% | 100% |
|---|---|---|---|---|---|
| Repeat of target rate | 0.111 | 0.125 | 0.144 | 0.174 | 0.216 |
| Repeat of yards a coverage snap | 0.064 | 0.088 | 0.129 | 0.175 | 0.222 |
| Repeat of man-coverage target rate | 0.046 | 0.068 | 0.084 | 0.112 | 0.147 |

Lift from 70% to 90%: target rate +0.049 (95% +0.008 to +0.087); yards a snap +0.086 (+0.043 to +0.127); man target rate +0.044 (+0.005 to +0.081).

**Don't start hand charting for rating corners.**
1. PFR already gives each corner's season target rate and yards a snap. Better per-throw names can only change **splits** of them.
2. The test cannot reliably see a lift of 0.04 (44-53%).
3. Even 100% right gives a repeat of only about 0.22 under this stand-in.
4. A few hundred hand labels will not take the code from 37% to 90%.

**The case for starting it:** as measured, yards a snap rose by 0.086 with its range above zero, which is over the 0.05 line in the rules. If the CEO reads that number as it stands, the rule says start. We don't, for the reasons above. The CEO's labels for **safety help** and **who is at fault** are a different thing that this did not measure.

## Sacks (H394)
180,605 dropbacks, 364 passers, 2016-2024. "Must pass" is a pass chance of 80% or more (44% of dropbacks). Plain sack rates: 7.97 per 100 against 4.88.

| 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|
| +2.92 | +2.70 | +3.08 | +2.81 | +2.57 | +2.60 | +3.24 | +3.12 | +3.03 |

At 86% or more: +3.21 (+2.97 to +3.46). The size is above Claude's middle (+1.0) and above its 80% range (up to +2.5).

**The case against:** this is "goes together", not proof that being forced to throw causes the sack. Downs where a pass is certain are long ones, where routes are deeper and the ball is held longer. And it has not been shown to **pay**: the test of whether it improves a rusher's forecast (I1597) could not see its effect.

## Why the corner tests could not see
- A corner's numbers carry very little from one season to the next, and there are only about 460 season pairs.
- H401 and H403 split those numbers further, **and** lean on the table, which is right about a third of the time on the graded throws. Even a test with more power would be measuring its guesses.
- For H400 and H404, the games-he-missed design (team apart from the man) was also too weak: a planted 0.10 link was found 26% and 24% of the time.
- A better look needs who was near the receiver, which free data does not have.

## Disclosures
- **I1621 was opened when it should not have been.** The script printed the answer in the same run as the planted check. The verdict above follows the rule; the numbers are shown because they were seen.
- **I1621's first ranges were wrong** (each resample used one scramble, so they were too wide; planted found 9%). Fixed by averaging scrambles, **after** the answer had been seen. Both runs are kept: [`value_first_run.txt`](value_first_run.txt), [`value.txt`](value.txt).
- **The rebuild of I1621 is not exactly repeatable:** its range and planted rate move a little between runs (41-48%).
- **The first table run had a bug** (a count wrapped round below zero) that gave the plain guess 11.5% and the table 35.0%. Fixed before the numbers here.
- **The H401 and H403 planted checks were first degenerate** and were replaced by a power calculation from the resampled standard error. No answer had been opened.
- **Not rebuilt:** the games-he-missed checks of H400 and H404, and the table's side figures (calibration, totals, tackler rates, sample comparison).
- **The play-caller's habit** was stood in for by the quarterback-and-offense habit; no play-caller data was used.
- The beside-checks in the rules (movers, pass defense) were not opened wherever the deciding test was closed.

## The pilot sheet
[`pilot_sheet.csv`](pilot_sheet.csv): 40 throws from 2024 (our cached data has no on-field list for 2026), 31 games, with blank columns. 32 are the ones the table is least sure of (mean top chance 21%), 8 are random (70%), shuffled. The table's guesses are in [`pilot_key.csv`](pilot_key.csv); don't open it before labelling.

## To run again
From `pcf/`, in this order: `table.py`, `value.py`, `hunches.py`, `sacks.py`, `rebuild.py`, `rebuild_gates.py`, `pilot.py`. Each `.txt` beside them is its output.
