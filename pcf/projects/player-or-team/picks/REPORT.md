# What follows a player to a new team (H343 to H346)

2026-12-25. Rules: [`../PICKS_RULES.md`](../PICKS_RULES.md). Definitions and checks: [`METHOD.md`](METHOD.md). Run once, [`run.py`](run.py). Tables: [`results_stats.csv`](results_stats.csv), [`results_gaps.csv`](results_gaps.csv), [`results_positions.csv`](results_positions.csv).

**How to read it.** "Movers" is the correlation between last season on the old team and this season on the new one (0 = last season tells you nothing, 1 = everything). "Stayers" is the same for men who stayed. "Kept" is movers over stayers.

## The four picks
| | The pick | The three against the rest of the list | Gap (90%) | Call (proposed) | In the true top or bottom three |
|---|---|---|---|---|---|
| **H343** | Receivers, follows him most: yards per route run, separation, depth of target | 0.42 against 0.28 | **+0.14** (+0.08 to +0.20) | **Held** | 1 of 3 |
| **H344** | Receivers, follows him least: target share, screen share, drop share | 0.34 against 0.30 | **-0.03** (-0.17 to +0.10) | **Unclear** | 0 of 3 |
| **H345** | Rushers, follows him most: pressure rate, QB hit rate, snap share | 0.40 against 0.24 | **+0.16** (+0.09 to +0.23) | **Held** | 2 of 3 |
| **H346** | Rushers, follows him least: sacks, time to throw, tackles for loss | 0.17 against 0.38 | **+0.21** (+0.14 to +0.29) | **Held** | 3 of 3 |

For the "least" picks a positive gap means the three follow him less than the rest. Four tests carry about one chance in five of a lucky "held" if none were true.

**H345 and H346 hold on one reading and not the other.** They hold on the mover correlation, which decides. On the share kept they are unclear.

## Receivers (WR and TE, 2016-2024)
| Rank | Stat | Movers | 90% | Stayers | Kept | Movers (pairs) |
|---|---|---|---|---|---|---|
| 1 | target share (H344) | 0.59 | 0.49 to 0.67 | 0.73 | 81% | 174 |
| 2 | **depth of target** (H343) | 0.51 | 0.40 to 0.61 | 0.69 | 74% | 174 |
| 3 | share of receiving yards | 0.51 | 0.41 to 0.60 | 0.67 | 76% | 174 |
| 4 | **yards per route run** (H343) | 0.38 | 0.25 to 0.49 | 0.56 | 68% | 174 |
| 5 | **separation** (H343) | 0.36 | 0.23 to 0.48 | 0.37 | 97% | 172 |
| 6 | yards per catch | 0.35 | 0.24 to 0.47 | 0.43 | 82% | 174 |
| 7 | screen share (H344; 2022 on) | 0.25 | -0.09 to 0.60 | 0.58 | 42% | **44** |
| 8 | catch rate | 0.23 | 0.12 to 0.34 | 0.41 | 57% | 174 |
| 9 | drop share (H344; 2018 on) | 0.17 | 0.05 to 0.29 | 0.25 | 69% | 125 |
| 10 | 20+ yard catch rate | 0.15 | 0.03 to 0.26 | 0.25 | 59% | 174 |
| 11 | yards per target | 0.14 | 0.03 to 0.26 | 0.28 | 52% | 174 |
| 12 | cushion | 0.11 | -0.03 to 0.23 | 0.33 | 32% | 172 |
| | *drops per catchable ball (side; 2022 on)* | -0.07 | -0.28 to 0.15 | 0.17 | | 44 |

Only 42 movers had all 12 stats, so by the rules each stat uses all the movers it has.

## Pass rushers (2018-2024; the same 234 moves, 158 players, for every stat)
| Rank | Stat | Movers | 90% | Stayers | Kept |
|---|---|---|---|---|---|
| 1 | **share of team's pass-play snaps** (H345) | 0.53 | 0.44 to 0.61 | 0.73 | 73% |
| 2 | tackles | 0.41 | 0.28 to 0.52 | 0.46 | 90% |
| 3 | **pressure rate** (H345) | 0.34 | 0.24 to 0.44 | 0.57 | 60% |
| 4 | **QB hit rate** (H345) | 0.32 | 0.22 to 0.41 | 0.51 | 63% |
| 5 | how often he rushes (a stand-in) | 0.29 | 0.15 to 0.41 | 0.25 | 115% |
| 6 | time to throw (H346) | 0.19 | 0.07 to 0.30 | 0.31 | 61% |
| 7 | tackles for loss (H346) | 0.18 | 0.06 to 0.29 | 0.29 | 62% |
| 8 | sacks per pass-play snap (H346) | 0.13 | 0.01 to 0.23 | 0.28 | 45% |
| | *sacks, season total (side)* | 0.24 | 0.10 to 0.36 | 0.48 | 50% |
| | *tackles for loss, season total (side)* | 0.22 | 0.09 to 0.35 | 0.49 | 46% |

## Beside them (none of these decides)
**The same gaps on the share kept**

| Test | Gap (90%) | Reading |
|---|---|---|
| H343 | +0.19 (+0.02 to +0.34) | held |
| H344 | +0.02 (-0.30 to +0.34) | unclear |
| H345 | **-0.10** (-0.34 to +0.11) | unclear; points the other way |
| H346 | +0.24 (-0.06 to +0.53) | unclear |

**Each position on its own**

| Test | WR or edge | TE or interior line |
|---|---|---|
| H343 | WR +0.19 (+0.13 to +0.25), held | TE -0.05 (-0.19 to +0.13), unclear |
| H344 | WR +0.06 (-0.10 to +0.18), unclear | TE **-0.35** (-0.53 to -0.09), failed |
| H345 | edge +0.16 (+0.08 to +0.24), held | interior +0.18 (+0.06 to +0.30), held |
| H346 | edge +0.21 (+0.11 to +0.29), held | interior +0.24 (+0.09 to +0.37), held |

H343 is a receiver result: it doesn't show for tight ends (42 moves).

**Leaving out near twins, and the stand-in**

| Left out | H343 | H344 | H345 | H346 |
|---|---|---|---|---|
| target share | +0.18 held | +0.10 unclear | | |
| share of receiving yards | +0.17 held | -0.06 unclear | | |
| pressure rate | | | +0.19 held | +0.22 held |
| QB hit rate | | | +0.20 held | +0.23 held |
| how often he rushes | | | +0.17 held | +0.24 held |

## What surprised me
- **Target share follows a receiver more than anything else on the list,** which is why H344 can't hold: one of its three is the top stat. Without it the other two are lower than the rest, but still unclear.
- **Separation follows him almost as much as it repeats at all** (0.36 against 0.37). It isn't very repeatable, but changing teams costs it almost nothing.
- **Cushion is at the bottom for receivers,** and keeps only a third.
- **Snap share is what follows a pass rusher most,** ahead of pressure rate. A man who moves tends to get about the playing time he had before.
- **Tackles come second for rushers** (0.41), ahead of pressures.
- **Pressures and hits keep about 60% here,** less than the 94% logged for the pass-rush job (F441). The sample, the measure and the centering all differ, so this isn't a contradiction shown, and I didn't chase it.

## What could be wrong
- **Movers aren't picked at random.** Teams sign men for jobs they already do. This says what follows him, not why.
- **H345 leans on snap share,** which is playing time, not skill, and on a high stay-put repeat. Its three don't keep more of their own repeat than the rest (the share kept points the other way).
- **Time to throw is mostly not the rusher's.** It's how long the QB held the ball with him on the field, so a low number for it was close to built in. It is one of H346's three.
- **Sacks are a rate here.** As season totals sacks (0.24) and tackles for loss (0.22) follow more. Put in place of the rates they would give H346 a gap of about +0.16; no interval was computed for that.
- **Drop share carries volume:** a man thrown at more has more of the team's drops. Per catchable ball, drops show nothing for movers.
- **Screen share has 44 moves** and three seasons, so it says little. The tight ends' 0.89 rests on 11 moves; ignore it.
- **"Routes" are dropbacks on the field,** pass blocking included.
- **How often he rushes is a stand-in** (pressures over pressures plus coverage targets); it also picks which outside linebackers count. Leaving the stat out changes no call, but the sample choice wasn't tested another way.
- **A 3-4 end counts as edge,** because he is listed as DE.
- **These receiver numbers are now seen,** so the chain test's grid model can't be scored on them again.
