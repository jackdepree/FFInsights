# Pocket shape 1.8: a rusher who misses may try again (rules and odds, before the switch is built)

The strategy chat's call, under the CEO's standing instruction. The CEO flagged the fault on 1.4's play 5: the left tackle got to the quarterback "but the sack was not triggered in time".

## The trace ([`trace_miss_1.7.txt`](trace_miss_1.7.txt), 1,800 plays held to 5 s, no change)
205 men miss at least once. **68 of them (33%) then stay within 0.9 yd for 0.5 s or more** (3.7% of plays; longest stretch, middle 0.9 s, top tenth 1.8 s). 60% of those stretches start between 2.4 and 3.2 s. Cause: after a miss he must get 2 yd away before another try.

## The rule (switch `retry`)
**After a miss he recovers for 0.55 s, then may try again if he is within reach.** The same reach (0.9 yd) and the same chance per try; no new die (the lab's existing four extra dice per man). The 2 yd rule is off with the switch on; it stays with it off.

| Number | From |
|---|---|
| Recovery 0.55 s | the CEO's wait after a **slight** whiff (1.3b). Using it for every miss is **a judgment** |
| Chance per try, reach | unchanged |

Blocked rushers are not touched: late wins wait for the CEO's answer.

## What is run
1. Sacks, real 2023-2024 throw times, the gate's ten settings, 10,000 plays, 1.7 against 1.8: by time, and by who got them (unblocked, snap winner, other).
2. Then refit rules in their own file, committed before the refit: sack rate, time split and pressure together; the 400 searched settings first; no bar loosened.
3. The gate once. The edge width line (3.26 in 1.7, floor 3.3) is reported, not tuned for.
4. A new page: six plays with a mix of throw times, seed and picks written before it is drawn.

## Odds (Claude, 2026-12-30, after the trace, before any code for the rule)
| | Bet | Odds | Middle | 80% |
|---|---|---|---|---|
| I1936 | 1.8's four-man sack rate is above 9.5% (1.7: 8.8) | 55% | 9.6% | 9.1 to 10.8% |
| I1937 | Sacks from 3.2 to 4.7 s are 1.5% of dropbacks or more (1.7: 0.8) | 10% | 1.0% | 0.8 to 1.4% |
| I1938 | All seven gate lines pass | 15% | 6 of 7 | 5 to 6 |
| I1939 | At least one of the 400 settings fits sack rate, time split and pressure together | 5% | none | |
| I1940 | The CEO calls 4 or more of the 6 pocket 1.8 plays believable | 55% | 4 | 3 to 5 |

## The page's picks (before drawing)
Seed 1808, gate's first setting, sacks on. Each play gets its own throw time, drawn from the real 2023-2024 four-man throw times with the same seed, held to 2.0-5.0 s. Picked in draw order: the first with a second try, the first with a sack (if a different play), then the first others with an edge rusher going outside. The page's notes say so.
