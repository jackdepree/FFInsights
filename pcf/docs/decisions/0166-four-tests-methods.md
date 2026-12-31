# 0166: how the four VOE and WAR tests were run

2026-12-30. Technical calls, listed for veto. Rules and results: `projects/war/FOUR_TESTS_RULES.md` and `FOUR_TESTS.md`.

1. **I1548 holds each model's own rating fixed**, not the two ratings' average size. For a split player that average is half the gap, so holding it removed part of what was tested.
2. **The receiver rebuild (I1690) converts to a predicted change the way VOE does** (times the sitting man's target share). Its pull toward the average is VOE's receiver constant (60 targets).
3. **A second reading is opened only if its own planted check passes**, and never changes a verdict.
4. **I1543 and I1544 predict today's, uncapped value**, so a changed rating gets no help from a changed target.
5. **WAR's values are rebuilt inside the test code, not by changing the package.** The rebuild matches the saved run exactly. Hit multipliers are the saved ones.
6. **No new WAR or VOE version, no saved run, nothing shipped.**
