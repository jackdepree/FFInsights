# Pocket shape 1.6: a rusher nobody blocks can sack (rules and odds, before any code)

Asked for by the CEO ("Fix it", 2026-12-30) after their 1.4 review found play 5. 1.5 was stopped before rules, so this is 1.6.

## The bug
A man is marked free only when he beats a block, and a sack needs a free man. A rusher nobody takes at the snap is never marked, in every version so far.

## The rule (switch `loose`)
**A rusher nobody takes at the snap is free from the snap.** Nothing else is added or tuned. Free already means three things, and all now apply to him: he can try the sack; he heads for the quarterback rather than an edge path; a blocker who has seen him, after the late-pickup wait, goes after him.

**Off with it:** the inside counter (1.4, left off). Switch `loose` off gives 1.4 as the CEO graded it.

## What is run, in this order
1. Replay the six plays of the 1.4 page with the same luck, before and after.
2. Sacks: four rushers, real 2023-2024 throw times, the gate's ten settings, 10,000 plays each, before and after, against 6.3% real and sack times 2.4, 3.2, 4.7 s. Report the share of plays with an unblocked man and how often those end in a sack. No tuning: if sacks come out too high, say so.
3. The gate, once, same lines. If "passes behind" fails, depth alone beside it.
4. A page: six plays, seed 1606, four rushers, the gate's first setting, cut at 3.5 s, same buttons. Picked in draw order: the first with an unblocked rusher, the first with a snap winner, then the first others with an edge rusher going outside. The page's notes say so.

The saved settings were fitted with the bug in, including how often a man goes unblocked. Refitting is not part of this version.

## Odds (Claude, 2026-12-30, before any code)
| | Bet | Odds | Middle | 80% |
|---|---|---|---|---|
| I1875 | The 1.6 four-man sack rate is above 8.3% (too high) | 80% | 11% | 7 to 16% |
| I1876 | All seven gate lines pass | 8% | 6 of 7 | 5 to 6 |
| I1877 | In the replay of 1.4's play 5 the left tackle now sacks by 3.5 s | 65% | | |
| I1878 | The CEO calls 4 or more of the 6 pocket 1.6 plays believable | 55% | 4 | 3 to 5 |
