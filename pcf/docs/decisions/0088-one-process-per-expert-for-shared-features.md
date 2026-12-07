# 0088: one process per expert where its variants share features

**Date:** 2026-12-07 · **Decided by:** Claude (technical call for `live-experts` round 2; for the CEO's veto) · **Applies to:** `pcf.validation.share`, `pcf ledger run` · **Changes:** decision 0084, calls 1 and "why not the alternatives"

## Context
Decision 0084 gave every model its own process and rejected sharing features between variants, because running side by side already met the budget. Step 2 changed that: a td-expert player forecast takes 16 to 22 minutes, almost all of it building features week by week back to 2013, and td-expert, opportunity-quality and availability add 18 models. One process each would not fit in 60 minutes.

## Calls
1. **participation, team-efficiency, td-expert, opportunity-quality and availability each run all their variants in one process,** where the shared feature function remembers its result per moment, games (in order) and the declared parts of the tables it reads. The feature code is unchanged. Everything else keeps its own process.
2. **Failures stay per model for a crash:** one variant's error is recorded and the others still run. **A hang is now per expert:** it costs the variants not yet made. Variants are saved as each finishes.
3. **The time limit is the job's:** 3 × the shared job's trial time.
4. **The longest jobs start first.**

## The check
The same rows come out. The full run at week 13's Saturday moment was compared with rows of the same models made one process each, on the same data: every row of 21 models across the five experts and the adapters that read them matched, the largest difference 0.00000002 (`explore/round2_shared_check.py`).

**The effect:** participation's five models take 8.5 minutes together (about 40 before), td-expert's eight 14, opportunity-quality's six 13, availability's four 10. The whole run, 72 models, took 22.4 minutes.

## Why not the alternatives
- **Cache past weeks' features on disk:** nflverse revises past seasons, so a cache can silently go stale. This remembers only within one run.
- **More processes:** the PC is short of memory, not cores.
