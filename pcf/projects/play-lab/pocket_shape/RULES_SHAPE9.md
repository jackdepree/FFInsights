# Pocket shape 1.7: a held edge rusher turns in at the quarterback's depth (rules and odds, before any code)

The strategy chat's call, under the CEO's standing instruction. **The CEO has not said how ends do this**; if they do, their answer replaces this wording.

## What the trace found ([`trace_edges_1.6.txt`](trace_edges_1.6.txt), 2,000 plays held to 5 s, no change)
- A held edge rusher is aimed at a point behind the quarterback before he may turn (1.3e's "carried deeper"): 43% pass the quarterback's depth still held.
- **Every edge "win" at 2.5 s or later is that carry, not a beat:** the rule that frees a man carried 1.5 yd behind. All 1,282 are already past him (1.6 yd, 4.5 yd away). **5% get back to him.**
- **It does not explain all of the late-sack gap.** Inside rushers have no wins at all after 2 s (18.5% of plays have an early one, none from 2.5 to 4 s), and nothing here changes that.

## The rule (switch `bend`)
**A held edge rusher on an outside path turns for the quarterback when he is 1 yd in front of the quarterback's depth**, instead of being carried 1.5 yd behind him first. From the turn he heads at the quarterback. The tackle's rules are unchanged: he is still on him, still tries to stay between, and can ride him by or lose him by the existing rules (nearer the quarterback than the tackle, or out of reach). No die, no new strength.

| Number | From |
|---|---|
| Turn 1 yd in front of the quarterback's depth | already in the lab: the depth a man nobody holds turns at (1.2). Its use for a held man is **a judgment** |
| Everything else | unchanged |

This **sets aside the CEO's earlier "2 to 3 yd behind"** carry (1.2, cut to 1.5 in 1.3e after their "too deep"). The "freed when carried 1.5 yd behind" rule stays but should seldom be reached.

## What is run
1. The trace again under 1.7.
2. Sacks, four rushers, real 2023-2024 throw times, the gate's ten settings, 10,000 plays, 1.6 against 1.7: total, before 2.4 s, 2.4-3.2, 3.2-4.7, later; plays with and without an unblocked man. The unblocked rate (about 21%) is not changed.
3. The blitz's free-linebacker check again, with an unblocked man counted free (`sim4`, a flag, off by default). Not a 1.7 rule.
4. The gate once. Then a page: six plays, seed 1707, gate's first setting, cut at 4.5 s so a late sack can show, sacks on. Picked in draw order: the first with a sack, then the first others with an edge rusher going outside. The notes say so.

No strength or setting is chosen by looking at sacks. No refit in this version.

## Odds (Claude, 2026-12-30, before any code)
| | Bet | Odds | Middle | 80% |
|---|---|---|---|---|
| I1930 | Of edge wins at 2.5 s or later, over 25% reach the quarterback (1.6: 5%) | 35% | 15% | 5 to 45% |
| I1931 | Sacks from 3.2 to 4.7 s are 1.0% of dropbacks or more (1.6: 0.1%) | 20% | 0.3% | 0.1 to 1.5% |
| I1932 | The 1.7 total four-man sack rate is above 1.6's 8.7% | 35% | 8.4% | 7.5 to 10.5% |
| I1933 | All seven gate lines pass | 30% | 6 of 7 | 4 to 7 |
| I1934 | The CEO calls 4 or more of the 6 pocket 1.7 plays believable | 55% | 4 | 3 to 5 |
| I1935 | With the unblocked man free, the lane-rule linebacker still takes 2.5 s or more (median) | 90% | 3.2 s | 2.9 to 3.8 s |
