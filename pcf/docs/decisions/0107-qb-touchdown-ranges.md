# 0107: QBs' rest-of-season touchdown ranges come from a negative binomial

2026-12-22, night batch N27 (I1045, F982, F983).

**Decision.** `td-expert/thrown_rest_volume` draws q10-q90 from the package's fitted rest-of-season spread (I116) instead of a Poisson. The mean doesn't change, and no chance of 1+ or 2+ is published for quarterbacks.

**The CEO overruled the pass rule.** The rule, written before the test, wanted 78-85% of outcomes inside the range; the new ranges hold 87.4% (the old ones 74.7%), and score 13.2% better. The CEO, 2026-12-22: "If they're 13% better and they miss the coverage, I feel like that's totally fine. Let's ship them."

**Known limits.** 2016 alone scored 4.9% worse. On 2014-2015 the new ranges hold only 69%. The spread-out reading that puts them at 77.9% (F983) was added after the result.

**With it:** `ledger_score.backtest_weeks` returns its weeks in order, so the scorecard's week interval no longer changes between runs (F985). It moves the interval's ends once, within the size of that noise. This replaces call 3 of decision 0106.
