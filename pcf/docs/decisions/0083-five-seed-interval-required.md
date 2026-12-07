# 0083: the five-seed interval is required; context-live keeps its season refit

**Date:** 2026-12-07 · **Decided by:** the CEO ("Yes the five seed test should be required. No context live should not be refit every week") · **Applies to:** every expert's no-noise test (VALIDATION §5), `context-live`

## Context
Night batch N6 built the seeded interval (I45, decision 0082). On snap-leverage's leverage share, 3 of 5 single seeds read "adds noise" and all five together read "neutral" (F570). N6 also found weekly refits gain 0.08-0.29% on 6 of 15 context-live outcomes, mostly in 2023, at about 20 times the fitting (I64, F573).

## Calls
1. **Required:** whenever the downstream model in a no-noise test has a random seed in its fit (for example boosted trees with early stopping on a random split), the test passes five seeds to `no_noise` (`compare_seeds`), and the verdict is read from that interval. A fit with no seed (linear, lasso on fixed folds, `early_stopping=False`) needs only one. Written into VALIDATION §5.
2. **Shipped verdicts are not re-run here.** I572 checks the seed-dependent verdicts already shipped.
3. **context-live keeps refitting once a season.** I64 stays graduated as a finding, flagged small. I570 re-tests weekly refits on 2026's live weeks (night batch N11); a change needs the CEO's go.
