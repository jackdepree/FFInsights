# The CEO's nine cases: one is strong (2026-12-27)

**In plain words.** The CEO expected 4 strong cases, Claude 5. **One came out strong**, which is what luck alone gives. Seven of nine lean toward damage (luck gives 4 or 5). Together they lean the CEO's way but aren't shown: luck does as much 9% of the time.

Rules first: [`CASES_RULES.md`](CASES_RULES.md). Code and output: [`cases.py`](cases.py), [`cases.txt`](cases.txt). Four strong cases' worth of damage would have been found 92% of the time.

| Star out | Who should suffer | Change without him, opponent held | Luck does as much |
|---|---|---|---|
| **Lane Johnson** | Hurts | **-0.16 points a dropback** (6 games) | **6%, strong** |
| Tagovailoa | Hill and Waddle | -0.98 yards a team dropback (5 games) | 11%, just misses |
| Greenlaw | 49ers' run defense | +0.05 points a run allowed | 20% |
| Kelce | Chiefs receivers over the middle | -0.37 points a throw, on 6 throws | 26% |
| Hutchinson | Lions' outside coverage | +0.09 points a throw allowed | 28% |
| Jones | Chiefs' edge rushers | -2.5 hits or sacks per 100 dropbacks, one game | 39% |
| Diggs | Cowboys' outside coverage | +0.02 points a throw allowed | 42% |
| Jefferson | Addison | **+2.0 yards a target: better** (23 targets) | 79% |
| McCaffrey | Purdy on play action | **+0.36 points a dropback: better** (14 plays with him) | 85% |

- **Rebuilt** in separate code ([`cases_check.py`](cases_check.py)): Johnson -0.158 (6%), Hill and Waddle -0.981 (11%). Raw: Hurts +0.10 with Johnson, -0.10 without; Hill and Waddle 118 yards a game with Tagovailoa, 73 without.
- **What it doesn't say:** not causal, and a miss isn't proof of no damage. Most cases have too few plays. Three measures stand in for what the CEO named: Chiefs receivers for the slot, throws outside the numbers for the corners, hits and sacks for the rush.
- Nothing in WAR or VOE changes. Not a finding: nothing settled.
