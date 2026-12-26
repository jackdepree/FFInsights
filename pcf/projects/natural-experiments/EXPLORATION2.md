# Natural experiments: the second look

2026-12-24. Method: [METHOD2.md](METHOD2.md), committed before any grade. Stage 1's report: [EXPLORATION.md](EXPLORATION.md). **Stage 1's no-go stands.**

## In plain words
**No-go again. The table stays a lookup, and there is no fourth method.**

- Judging games after a change against a forecast, instead of against the last 4 games, did cut the noise: the smallest effect we can see fell by about 12% to 26% for the A, H and I rows.
- It was not enough. **No kind of change passes** on the deciding sample (version 2 clean); 3 were needed. **Kind A does not pass either, so the smaller go (injury questions only) is also off.**
- **1 of 3 known answers came back**, where 2 were needed (stage 1 got 3 of 3).
- The closest row is **players hurt in the game**: it can see 0.0207 points a play, and 0.02 was needed. A near miss is still a miss.

## Go or no-go, by the written rule

| Needed | Got |
|---|---|
| 3 kinds of A to F pass | **0** |
| 2 of 3 known answers | **1** |
| Smaller go: kind A passes | **no** |

**I1195** (45%: "at least three kinds can see an effect we'd care about"): **failed**. 0 kinds pass, and 0 kinds pass check 3 alone. Claude's middle was 2 kinds (80% 1 to 4), so the result fell below the range.

## The grades, beside stage 1's
Version 2 clean. "Smallest seen" is the smallest effect the row can find, in the outcome's units; stage 1's is its version 2 clean. "Size needed" is the size worth seeing.

| Row | Changes / team-seasons | Smallest seen, stage 1 | Smallest seen, now | Size needed | Check 1 (slump) | Check 2 (fake dates) | Passes |
|---|---|---|---|---|---|---|---|
| A starting QB | 118 / 97 | 0.050 | 0.044 | 0.04 | ok | ok | no |
| A lead back | 130 / 105 | 0.047 | 0.040 | 0.02 | ok | ok | no |
| A top receiver | 91 / 74 | 0.059 | 0.049 | 0.02 | ok | ok | no |
| A tight end | 88 / 80 | 0.050 | 0.044 | 0.02 | ok | ok | no |
| A lineman | 542 / 225 | 0.040 | 0.035 | 0.02 | ok | ok | no |
| A hurt in game | 415 / 208 | 0.025 | **0.021** | 0.02 | ok | ok | no |
| A key defender | 475 / 202 | 0.039 | 0.029 | 0.02 | ok | ok | no |
| B suspension | 19 / 18 | 0.116 | 0.092 | 0.03 | ok | ok | no |
| C head coach | 11 / 11 | 0.123 | 0.095 | 0.03 | ok | fails | no |
| C offensive coordinator | 8 / 8 | 0.113 | 0.095 | 0.03 | ok | fails | no |
| C defensive coordinator | 4 / 4 | 0.200 | 0.128 | 0.03 | ok | fails | no |
| C pooled | 23 / 22 | 0.074 | 0.060 | 0.03 | ok | ok | no |
| D giving team | 25 / 25 | 0.082 | 0.052 | 0.02 | ok | ok | no |
| D receiving team | 44 / 43 | 0.057 | 0.041 | 0.02 | ok | ok | no |
| F same back, new line | 21 / 21 | 0.058 | 0.060 | 0.02 | ok | fails | no |
| F same line, new back | 31 / 31 | 0.052 | 0.055 | 0.02 | ok | fails | no |
| *H QB benched* (not counted) | 90 / 79 | 0.055 | 0.042 | 0.04 | ok | ok | no |
| *I starter back* (not counted) | 394 / 182 | 0.028 | 0.022 | 0.02 | ok | ok | no |
| *A lineman, time to throw* (not counted) | 509 / 212 | 0.052 | 0.041 | 0.02 s | **fails** | ok | no |
| *A starting QB, pass rate* (not counted) | 118 / 97 | 1.79 | 1.56 | 1.5 pts | ok | ok | no |

**Beside, not deciding (all changes):** two A rows pass, starting QB (0.034 against 0.04) and hurt in game (0.016 against 0.02), and so do H and the QB pass-rate row. All changes include ones with other major things going on at the same time, which is why they don't count.

**Fit on earlier seasons only** (the charter's rule; also beside): the same rows pass and fail on the clean sample.

## The three known answers

| Known | Our size | Stage 1 (v2 clean) | Now (v2 clean), 90% interval | Back? | All changes |
|---|---|---|---|---|---|
| QB out, points a play (F633, F653) | -0.056 | -0.052 | **-0.094** (-0.114 to -0.075), 208 changes / 147 team-seasons | **no**: too large | -0.103, no |
| Lineman out, time to throw (F656) | -0.024 s | -0.019 | -0.018 (-0.037 to +0.003), 493 / 209 | yes, but includes zero | -0.035, yes |
| Backup QB, pass rate over expected (F390) | -1.73 | -1.62 | **-2.59** (-3.44 to -1.76), 208 / 147 | **no**: misses by 0.03 | -2.29, yes |

**Read the QB miss with care.** Both QB answers came back with the right sign and a larger size. The forecast expects a team in a bad patch to bounce back toward its older form and the league, so a team that loses or benches its QB is held to a higher standard than "its last 4 games". F633 matched on recent form only. Which of the two is nearer the truth was **not tested**: these results don't overturn F633, and they don't confirm it.

## Graded for noise only (for H334, later)
No real effect was computed for these rows, and nothing was split by kind of star.

| Row | Smallest seen (all changes beside) | Size needed | Passes all three checks |
|---|---|---|---|
| Lineman out, depth of target (yards) | 0.28 (0.26) | 0.4 | **yes** |
| Lineman out, pass rate over expected (points) | 1.18 (0.99) | 1.0 | no (fake dates also fail); all changes: yes |
| Top receiver out, depth of target | 0.48 (0.37) | 0.4 | no; all changes: yes |
| Top receiver out, pass rate over expected | 1.70 (1.32) | 1.0 | no |

So **depth of target with a lineman out is the one place a star test on the ball's direction could work on the whole group**. Splitting it into kinds of star makes the groups smaller, and the smallest seen effect grows as they do.

## QB benchings that were listed as injuries
Stage 1 called 210 QB absences (2016 on) "health". 13 had no injury report entry, no reserve list and no mention of being hurt the week before. They moved to "benched" ([explore/qb_fixes.csv](explore/qb_fixes.csv)): Lamar Jackson 2019 w17, Mullens 2020 w5, Haskins 2020 w5, Mahomes 2020 w17, Zach Wilson 2022 w12 and w17 and 2023 w12, Kyle Allen 2022 w14, Matt Ryan 2022 w16, Dobbs 2023 w15, Keenum 2023 w17, Purdy 2023 w18, Rattler 2024 w9.

- **Not all are benchings.** Jackson, Mahomes and Purdy were final-week rest. Mullens, Keenum and Rattler were stand-ins giving way to a returning starter.
- **12 more look doubtful and were left alone** ([explore/qb_doubtful.csv](explore/qb_doubtful.csv)), because an injury entry or a mention the week before supports "health". Derek Carr 2022 w17 is the clearest: listed "not injury related, personal matter".

## The case against
- **The no-go could be too harsh on the near misses.** Hurt in game misses by 0.0007. The rule was written first, so it stands.
- **The checks that passed are weaker than they look.**
  - Check 1: look-alikes are the same kind of windows the forecast was fit on, so the average miss (about 0.001) was nearly sure to be small.
  - Check 2 (random team): the unchanged teams are both the comparison and the fake pool, so large rows almost never draw a false effect (0.4% for linemen; 10% is chance). The same-team-earlier check is the real one.
- **F's fake dates fail for a reason of my own making.** Fake picks must keep their coach and QB, while the comparison teams need only have neither F change, so fakes come out about 0.02 ahead. F fails check 3 regardless.
- **The QB answer may be the forecast's doing.** A linear pull toward older form may expect too much of a team whose decline is real (age, a lost season).
- **The forecast is one plain fit.** A richer one might cut more noise. The brief rules out a fourth method, and nothing here argues for reopening that.
- **Later seasons are used in the deciding fit** (leave one season out), against the charter's earlier-seasons rule. The earlier-only run gives the same verdicts.

## What is unverified
- The benching fixes rest on the absence of records. No second source says why any of the 13 sat.
- The coordinator list is still hand-built with no second source.
- The interval by team-season does not count that unchanged teams are reused across changes.
- Stage 1's spot-checks (changes in a team's first two games are not listed) still apply.
- `grades2.csv` matched on a second run; `known2.csv` was checked the same way before the commit.

## Proposed rows (not written to any shared file)
- **I1195: failed.** Judged against a forecast, 0 kinds of change pass (deciding sample), against 3 needed.
- **F1063** (method): *A forecast from a team's recent form, older form, opponent and home field lowers the smallest visible effect of a change by about 12% to 26% against a before-and-after comparison, not enough for any clean kind of change to see the size worth seeing.* Source: this run.
- **A note on F633 and F653, not a new finding:** against a forecast, the QB-out cost is 0.094 points a play (clean), above their 0.056 to 0.059. Unexplained.

## Files and how to re-run
From `pcf/`, with `PCF_DATA_DIR` set and `PYTHONPATH=src`:

| Run | Writes |
|---|---|
| `explore/events.py` | `changes.csv` (stage 1's table) |
| `explore/stars.py` | the star columns |
| `explore/qb_fixes.py` | `changes2.csv`, `qb_fixes.csv`, `qb_doubtful.csv` |
| `explore/second.py grade` | `grades2.csv`, `weights2.csv` (about 2 minutes) |
| `explore/second.py known` | `known2.csv` |
