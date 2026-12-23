# Scrimmage 3's search: the log

Every run has `scorer/proofs/shrunk.py` in its stack. Odds are Claude's, written before the try is scored.

## Round 1: the catch chain (I1108) and what to feed it (I1112)

| Try | Claim, direction | Odds it passes search |
|---|---|---|
| r1a_chain | Earning, catch and yards after over expected, each with its own pull, add to what the opponent knows: more chain value, more production next season | 20% |
| r1b_chain_stages | Letting the forecast weigh the three stages apart finds more than the sum does | 20% |
| r1c_capped | Capping points added at -2 and +3.5 takes out luck: more credit, more production | 20% |
| r1e_yards | Yards over expected, fed to the chain, beats points | 18% |
| r1f_rank | Rank within the situation, fed to the chain, beats points | 18% |

**Code read before scoring** (a fresh subagent): three defects, fixed before any score. Yards and rank
had lost the season's level, so earning a throw vanished; yards after was measured against the depth
bin, not our expected yards after; and the interception version (r1d) could not differ from plain,
since the chain already scores an interception as any miss. r1d is dropped (turnover luck is compared
in `real/i1112_carry.py` instead). Round 1 runs five tries.

**Round 1 read.** Passed: `r1e_yards` (+0.46% of error, 90% -0.16 to +1.00, 19 of 19) and
`r1f_rank` (+0.12%, -0.04 to +0.27, 17 of 19). Failed, all on direction: the chain on points added
(-0.72%), its stages apart (-1.37%), capped (-0.99%). On top of `r1e`, `r1f` adds nothing (-0.06%).
Misses: `r1e`'s gain sits in 2022 (+1.58; 2019-2021 about zero) and in high-snap receivers (+1.33),
with nothing for backs (-0.32); team change +0.33 and passer change only +0.54. In the made-up
stages league the yards and rank chains find who earns throws (r 0.69, 0.73) but lose who catches.
**Next:** the yards chain is the base of round 2, and `r1e` and `r1f` join the opponent.

I1112 apart from the chain (`real/i1112_carry.py`): with one plain credit model, capped points,
interception luck out and yards over situation each carry better than points added and predict next
points a snap better (intervals above zero); rank does not. The chain hides this: its carry is
mostly volume.

## Round 2: who pays (H308, H309)

Stack: `shrunk`, `r1e_yards`, `r1f_rank`. The charted versions are `--thin`, can't enter the stack
and each costs one of the four gate looks, so they're written and read now and scored with the gate.

| Try | Claim, direction | Odds |
|---|---|---|
| r2a_h309_thin | Not charging the receiver for an uncatchable throw makes his credit hold up better on a move (thin) | 8% passes |
| r2b_h308_thin | Giving open catches and misses whole to the receiver, and half the rest, does the same (thin) | 6% |
| r2c_lowcp_miss | Stand-in for H309: not charging him a miss on a throw with under a 40% completion chance adds | 14% |
| r2d_lowcp_both | Throws under 40% are the passer's both ways (the CEO's contested catch), receiver gets neither | 14% |
| r2e_highcp_full | Stand-in for H308: throws over 70% are his in full, the rest half | 12% |
