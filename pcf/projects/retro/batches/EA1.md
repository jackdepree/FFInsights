# Night batch EA1: the expectation audit's follow-ups (I879, I880, I881)

**Run 2026-12-17** in a session started by the build chat (the CEO picked EA1). The design calls, odds and pass rules were committed first ([`EA1_bets.md`](EA1_bets.md), commit c3162c2). Every script starts with `seal()` (decision 0079); seasons end at 2024 and the 2025 vault stays closed. Runs used a copy of the data folder inside the worktree; the main checkout's data wasn't written. One package change: voe reads PCF's own expectations (I879). No MLflow runs (discovery). Least squares or ridge with fixed-seed resamples, so the five-seed interval doesn't apply. Code: [`ea1_common.py`](ea1_common.py), [`ea1_i879.py`](ea1_i879.py), [`ea1_i880.py`](ea1_i880.py), [`ea1_i881.py`](ea1_i881.py); output beside each (`.txt`, `_seasons.csv`, and `ea1_i881_h260` for the reread).

## In short

- **No forecast gain.** One graduates for consistency, two are killed.
- **I879, voe reads our completion chance and yards after the catch: graduated, no gain.** voe's shipped values are identical to the last digit. They never read either column.
- **I880, next-season pass lean and early pass yards: killed.** Adds nothing on weeks 1-4.
- **I881, the dropback measures without 2020: killed.** None passes. **The gain that was there rests on 2020**, so F854 is now marked unclear.
- **H260's reading doesn't change.** It read "failed" with 2020 and reads "failed" without it, more plainly: none of its 36 measures counts. It stays closed.

## Verdicts against the odds

| Bet | Odds (written first) | Result | Size bet (middle, 80%) | Size result |
|---|---|---|---|---|
| I879 R2b clearly better with ours | 10% | **No** | 0% (-0.2 to +0.2) | +0.67 points (-1.76 to +3.09): above the range, not clear |
| I879 shipped values identical | 95% | **Yes** | 0 | 0 |
| I879 R2b's and R3's verdicts against R1 unchanged | 90% | **Yes** (primary reading) | | |
| I880 passing board passes | 20% | **No** | +0.1% (-0.2 to +0.6) | -0.07%: inside |
| I880 team board passes | 10% | **No** | 0% (-0.2 to +0.4) | -0.08%: inside |
| I881 dropback success passes without 2020 | 40% | **No** | +0.4% (-0.2 to +1.0) | +0.30%: inside |
| I881 dropback yards passes | 30% | **No** | | +0.07% |
| I881 first downs pass | 20% | **No** | | +0.06% |
| I881 success passes with 2020 also out of training | 35% | **No** | | +0.05% |
| H260 still reads "failed" without 2020 | 90% | **Yes** | | |

## I879: voe on PCF's expectations (graduated: no gain, for consistency)

- **How different are they?** Across plays, theirs and ours correlate .971 (completion chance) and .993 (yards after the catch). Ours also has a chance on about 4,900 pass plays where nflverse's is empty.
- **Shipped values:** largest difference 0.00, offense and defense. The only places the columns are read are two rungs voe rejected (R2b "nearer offensive jobs", R3 "all additions") and a printed, unused passer and receiver number.
- **On those rungs** (roster-change test, offense, percent of last season's error removed):

| Rung | Theirs | Ours | Ours less theirs (90%) |
|---|---|---|---|
| R2b | +7.16 | +7.83 | +0.67 (-1.76 to +3.09) |
| R3 | +13.20 | +13.77 | +0.57 (-0.95 to +2.21) |

- Neither is clearly worse, so the swap went in by the rule written first. Verdicts against the shipped rung are unchanged.
- **Second reading** (ours only where nflverse's is filled): R2b +9.97 (+2.81 over theirs, +0.83 to +4.80), and R3 then "beats" the shipped rung. So scoring a throwaway as "no chance, no credit" helps that rung. It isn't shipped or pursued (I890, not planned): it was seen on the test seasons and only changes a rejected rung.
- **Planted:** 1% found 1 of 20, 3% 3 of 20, 6% 10 of 20. **This test is blunt**: it couldn't have seen a change much under 6%.

## I880: next-season pass lean and early pass yards (killed)

The forecast is stabilization's own next-season pass-rate-over-expected, rebuilt walk-forward. It is a real forecast (23% better than the average, the audit had 22%), but it says nothing about yards.

| Board, weeks 1-4 of 2019-2024 | Gain (90%) | Best shuffled copy |
|---|---|---|
| Passing yards beside participation (primary, 782 rows) | -0.07% (-0.26 to +0.13) | +0.41% |
| Passing yards beside participation and pace | +0.01% (-0.56 to +0.55) | +0.13% |
| Team yards beside Elo (764 rows) | -0.08% (-0.24 to +0.08) | +0.44% |

A planted 3% was found 5 of 5 on the passing board, 1.5% 3 of 5 and 0.5% 2 of 5 (the 3% size was added to the two written first). A gain under about 1.5% is left open.

## I881: the dropback measures without 2020 (killed)

The same expectations, history, board and seeds as the audit's `h260.py`; the all-years numbers reproduce it exactly.

| Measure (play level) | All years | Without 2020 (90%) |
|---|---|---|
| Dropback success | +0.97% | +0.30% (-0.30 to +0.95) |
| Dropback yards | +0.78% | +0.07% (-0.56 to +0.70) |
| Dropback first down | +0.59% | +0.06% (-0.42 to +0.56) |

- By season, success: 2019 +0.82, **2020 +3.99**, 2021 +0.46, 2022 +1.35, 2023 -0.99, 2024 -0.10.
- Game sums say the same (+0.28, +0.06, +0.09, none passes). With 2020 also out of the training rows, success is +0.05%.
- A planted 1% was found 5 of 5 and 0.5% 2 of 5, so the all-years size (+1.0%) would have shown.

## What this says about H260

H260 was closed "failed" by the CEO, and this is evidence only. Without 2020 the rule reads failed at both levels, and no measure counts at all, where with 2020 the dropback ones did (and run yards and run touchdowns on game sums). **So the closing stands, and it is if anything firmer.** What changes is F854, the finding that the dropback measures pay: it rests on 2020.

## Closed rows

- I879 graduated (no gain, for consistency). I880 and I881 killed. I890 (born here) closed, not planned (W28).
- Findings F880, F881, F882. F854 rewritten and marked unclear.

## The case against

- **"Without 2020" is five seasons and fewer rows.** A real gain of 0.3% to 0.5%, the size the success measure still shows, would mostly be missed (0.5% found 2 of 5). Three of the five seasons are still positive for success. "Rests on 2020" means we can't show it elsewhere, not that it is zero.
- **Dropping the one season that carries a gain will usually weaken it.** The charter keeps a one-season gain as real but small; a reader may prefer that to "unclear" for F854.
- **I880 used the QB's passing board**, since there is no team pass-yards board. A team pass-yards target could read differently.
- **I879's test can barely see anything.** "Not clearly worse" is a weak bar; the safety rests on the shipped values being identical.

## Technical calls (for veto)

1. voe reads our two columns as the table defines them, throwaways included (decision 0101, addendum), rather than copying nflverse's gaps.
2. voe's `load()` rebuilds its cached plays when they lack `pcf_cp`, so the main checkout refreshes itself after the merge.
3. I880's primary board is the passing board; a planted 3% was added beside the written 0.5% and 1.5%.
4. I881's primary drops 2020 from the scored rows and keeps it in training; the version without it in training is beside it.

## For the CEO

- Approve the merge of `claude/batch-ea1-311076`, or not.
- F854 is now "unclear: rests on 2020". If you would rather keep it as "real, small, carried by one season", that is a one-row edit.
