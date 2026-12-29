# 0151: VOE's half-each version is built and fails its gate; version 3 stays

2026-12-28. The CEO: "use half each on passes, so a pass is no longer paid twice." Version 4 gives each man half of a targeted pass. On the roster-change test offense is clearly worse than version 3 (−3.32 points, 90% −6.21 to −0.74, 2019-2024), so by the rule written first it is **not in the registry and not saved as a run**. No reader's pin moved. Numbers: [`voe/half_each/RESULTS.md`](../../projects/voe/half_each/RESULTS.md); rules: [`RULES.md`](../../projects/voe/half_each/RULES.md).

1. **The baseline is half of the play's value over the situation,** not the average targeted pass taken off first (`pass_share`'s reading). Zero keeps its meaning and the two halves add up to the play. Both readings fail the test.
2. **A new module beside the old code** (`experts/voe/half_each.py`). `player_opportunity` runs VOE's own `epa_xn`, `value`, `K` and cache, so none of them changed.
3. **No refit.** The shrink constants are counted in chances, so halving the credit needs none.
4. **Carry's gate is "no range wholly below zero",** not `pass_share`'s "middle at or above zero". It didn't matter: no middle was below zero.
5. **The stop stands even though a likely cause is known.** Most of the loss goes when the passers' average is put back (−1.05, a tie), but that was seen after the result. It is idea I1700, not a change to this version.

Half each was never shown to be better than another share.
