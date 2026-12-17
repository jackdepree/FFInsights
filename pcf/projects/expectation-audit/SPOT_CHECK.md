# expectation-audit: proposed spot-check

**Pick: why `stabilization` kept nflverse's expected yards after the catch.** It is the one place where the rule written before the run and the reason for the swap disagree, so your call changes what ships.

What to walk through:
1. **The rows:** receivers' next-season yards-after-catch forecasts, old against new, against what they actually averaged (`build/yac_era.py`, `build/yac_era.txt`).
2. **The alternative:** ship our expectation anyway, on the leak argument.
3. **What would change the answer:** the gap sits only in target seasons to 2019, where nflverse's model had seen the data, and is zero from 2020. A leak would look like that. So would a few odd seasons.

Other candidates, if you'd rather: H260's verdict (the band edges and what "pays" means), or the decision to drop live-now (I877's table, `build/i877.txt`).

Also worth your pick: `td-expert` keeps the new pass chance although the rule fired on three rest-of-season variants (decision 0101, call 8; `build/td_schemes_compare.txt`).
