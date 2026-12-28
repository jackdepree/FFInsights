# META: how the books check ran (2026-12-28)

## Time per step (from file times)
| Step | Minutes |
|---|---|
| Reading docs and code, RULES.md committed | about 6 |
| Ledger and the check against shipped tables | 1 |
| Counts by play type | 2 |
| Mends and flags | 5 (each full run about 1) |
| Independent recount and its two gaps | 2 |
| Write-up and logs | the rest |

## Judgment calls
- The reading of I1546 drops the rushers' hits bonus (fixed in RULES.md before counting). The claim's verdict rests on it.
- A flag is "cleared" by the first of: no VOE value; mends; VOE over WAR's replacement rule. Thresholds flip, so BOOKS.md also counts newly created flags.
- "Other runners paid" rates receivers and tight ends only; the 41 runs by anyone else are left.

## Surprises
- The hits bonus is 85% of linemen's and linebackers' season points.
- Sharing VOE's passes without a baseline sends most quarterbacks below zero.
- Mending both makes more flags, not fewer.
- The built play table (2026-11-14) and the raw play-by-play download (2026-12-22) differ in EPA on almost every play (mean absolute gap 0.20). Not looked into.

## Added after the first report
- The CEO's "distinct models" call arrived after all counts. RULES.md carries the amendment and says what had been seen.
- VOE's "all mends" first included raw EPA and half a quarterback's run; both are now labelled what-ifs.
- Sorting differences into chosen, accidental and faults needed reading briefs and decisions by hand.

## What code could do alone next time
- `check.py`, `count.py`, `mends.py`, `recount.py` run unattended; change the two run ids in `common.py`.
- Turn into tests: ledger rebuilds the board; no play paid over 1; flags computed on the shown column.
- By hand still: reading the code for new payment routes, and the judgment calls in RULES.md.

## Run
`PCF_DATA_DIR=<pcf/data> PYTHONPATH=src python projects/war/books/{check,count,mends,recount}.py` (recount needs no PYTHONPATH).
