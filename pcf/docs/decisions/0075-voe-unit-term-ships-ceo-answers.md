# 0075: the CEO's answers to VOE's open questions; the unit term ships

> **Item 1 was superseded the same day by decision 0076** ("publish it but leave it out of the total"). Items 2-6 stand.

**Date:** 2026-12-06 · **Decided by:** the CEO (answers relayed by the build chat) · **Project:** `voe`

The CEO's words, quoted:
1. Unit term: "I think we can definitely include the unit term into the total." The `unit` rows publish with `shipped = true`, and offense's sum is pooled QB, back and receiver plus the term. This supersedes decision 0073's unit-term half (the tie rule would have left it out). **Coverage stays published, not summed** (0073 stands for coverage; the CEO's answer named only the unit term).
2. 2017-18 tie: "I think the 2017-2018 tie is enough to ship." The earlier-seasons test is read as "no reversal".
3. Vault: "Keep the vault closed."
4. Linemen: "Yes we can accept that linemen's value is his lin's, but we will investigate this in the future outside of this build." Accepted for this build; linemen are future work outside VOE.
5. Technical calls 0072-0074: "No vetoes."
6. I488 is not run now: an open idea with odds, homed in a future batch.

## What the spot-check found (RESULTS.md, "Spot-check: offense's unit term")
The term repeats (season to season r 0.58, a trait; players 0.63-0.72, movers keep 70-93%), but beside the job values it adds +0.94 (-3.94 to +5.81) on 2019-2024, less than the best shuffled copy (+1.80), and it correlates 0.87 with last season's team rate (added to jobs plus the team's rate history it is -0.02). It counts the QB's plays twice (player-level r 0.88 with his job value). Shipping it is the CEO's call over the rule; the conditions that would drop or shrink it are in the section.

## Code
`ladder.UNIT_SHIPS = True`; `run.history` writes `shipped = UNIT_SHIPS` for `unit`. The ladder's own rungs and the shipped-sum numbers in the report above the spot-check are unchanged (they test the jobs-only sum); the spot-check gives the with-term numbers (offense +12.79%, both sides +9.47%). The history was rerun with the flag (registry updated).
