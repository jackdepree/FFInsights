# 0076: the unit term is published but left out of the total

**Date:** 2026-12-06 · **Decided by:** the CEO (relayed by the build chat), after the spot-check · **Project:** `voe`

The CEO's words, quoted: "publish it but leave it out of the total".

This supersedes **item 1 of decision 0075** (the unit term in the sums) and restores decision 0073 for the unit term. The rest of 0075 (items 2-6) stands, and coverage stays published and not summed.

## What ships
- The `unit` rows are published with `shipped = false`.
- Offense's shipped sum is pooled QB, back and receiver job values only: **+11.85% (90% +4.9 to +18.7)**. Defense is rush and run_d over the position group: +6.14%. Both sides together: **+9.00%**.
- The spot-check's with-term numbers (+12.79%, +9.47%) stay in RESULTS.md as the cost of the alternative, not as what ships.

## Why this is consistent with the evidence
The term repeats as a trait but adds +0.94 (-3.94 to +5.81) beside the jobs, is the team's prior rating in disguise (r 0.87) and counts the QB twice (r 0.88). The tie rule's answer and the CEO's answer now agree.

## Code
`ladder.UNIT_SHIPS = False`; `run.history` writes `shipped = UNIT_SHIPS` for `unit`. The history was rerun (registry `history_runs` updated).
