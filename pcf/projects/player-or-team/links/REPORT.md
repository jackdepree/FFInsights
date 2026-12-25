# H347 to H350: four links from "what follows a player"

2026-12-25. Rules: [`../RULES_H347_H350.md`](../RULES_H347_H350.md). Definitions: [`METHOD.md`](METHOD.md). Run once, [`links_run.py`](links_run.py). Tables: [`results_calls.csv`](results_calls.csv), [`results_beside.csv`](results_beside.csv), [`results_scales.csv`](results_scales.csv). The calls are proposals; only the CEO closes a hunch.

**How to read it.** A weight is how many standard deviations next season moves when last season's number is one standard deviation higher, with the other predictors held. Intervals are 90%, drawing whole players.

## The four calls

| | Claim | Call (proposed) | Size (90%) | Counts |
|---|---|---|---|---|
| **H347** | Cushion comes from scheme and alignment, not separation | **Unclear** (one part of two held) | new team over own, cushion: **+0.04** (-0.13 to +0.21). That gap, cushion over separation: **+0.49** (+0.27 to +0.74) | 172 moves, 122 receivers |
| **H348** | A rusher's tackles are big plays that nearly happened | **Failed** (one part held, one failed) | other tackles add: **-0.06** (-0.11 to -0.02). Near over far: **+0.10** (+0.02 to +0.18) | 952 season pairs, 325 rushers |
| **H349** | Target share predicts next receptions per pass play | **Held** | share beyond his own past: **+0.24** (+0.16 to +0.30) | 853 pairs, 299 WR and TE |
| **H350** | QB hit rate predicts next sack rate | **Held** | hits beyond his own past sacks: **+0.33** (+0.26 to +0.41) | 952 pairs, 325 rushers |

Four tests carry about one chance in five of a lucky "held" if none were true.

## H347: unclear
Per yard: a yard more of his own old cushion goes with 0.13 yards on the new team; a yard more on his new team-mates' cushion goes with 0.31 yards. But team averages vary half as much (one SD 0.42 yards against 0.76), so per SD the two are close: own **0.12** (-0.02 to +0.25), new team **0.15** (+0.03 to +0.29). Neither says much.

Separation is the other way round: own **0.36** (+0.21 to +0.51), new team **-0.10** (-0.19 to -0.01). So the second part held mostly because **separation travels with the man**, not because cushion comes mostly from the team.

**Beside**
- **Team-mates the season before he arrived:** weight **0.06** (-0.06 to +0.19), against his own 0.10. With both seasons in, this season's team-mates 0.14 (+0.01 to +0.29), last season's 0.03 (-0.10 to +0.16). The team's edge is largely a same-season thing, which shared opponents could also produce.
- **Coverage and depth** (147 moves, 2018 on): man share 0.03 (-0.08 to +0.15), nothing. **Depth of target -0.37** (-0.51 to -0.21): the deeper he is thrown to, the less cushion, by more than either other input. It hints at alignment, but it is same-season and we can't see where he lined up. With both added, new team over own is +0.18 (+0.04 to +0.33); on the same 147 moves without them it is about +0.11.
- **Old separation on new cushion:** 0.07 (-0.05 to +0.20). Nothing.
- **Noise correction:** the two halves of a season agree poorly on a man's own cushion (reliability 0.20; team-mates 0.60). Corrected, own is 0.63 (-0.49 to 3.22) and new team 0.31 (+0.02 to +0.96), so **the first part's point flips** to -0.32 (-2.35 to +0.68). The second part's +0.47 is no longer clear (-1.50 to +1.65). The call stays unclear either way, but the held part **depends on not correcting**, and the correction is too noisy to lean on.

**What would change the call:** a clear new-team-over-own gap. With 172 moves the planted check finds a real gap of 0.10 only 25% of the time (0.20: 66%), so this needs many more moves, or data on where receivers line up.

## H348: failed
Other tackles, with big plays and pressures already known, go with **fewer** big plays next season: -0.06 SD, about 0.04 fewer per 100 snaps for 1.7 more tackles per 100. Near tackles don't add either (0.01, -0.04 to +0.06). Near beats far only because **far tackles point down** (-0.09, -0.14 to -0.04). So the gap is real, but it isn't near misses turning into big plays.

**Beside**
- **The plainer reading fits.** On the same 234 moves, tackles carry 0.41 and sacks 0.13. **Tackles thinned to a sack's rarity carry 0.09** (+0.06 to +0.13; single thinnings -0.02 to +0.20). Other tackles carry 0.47, tackles for loss 0.18, big plays 0.25.
- **Plain correlations with next big plays:** big plays 0.31, pressure rate 0.37, other tackles -0.14, near -0.06, far -0.16.

| | Other tackles add | Near over far |
|---|---|---|
| Run plays | -0.07 (-0.12 to -0.02) | +0.12 (+0.04 to +0.21) |
| Pass plays | +0.02 (-0.03 to +0.07) | 0.00 (-0.07 to +0.07) |
| Linemen (385 pairs) | -0.08 (-0.15 to -0.02) | +0.08 (-0.06 to +0.22) |
| Edge (567 pairs) | -0.04 (-0.11 to +0.01) | +0.12 (+0.02 to +0.22) |

- **Per tackle** rather than per SD, near minus far is +0.06 big plays (+0.01 to +0.10).

**What would change the call:** other tackles adding, clearly above zero. The interval is wholly below it, and a real +0.10 would have been found 89% of the time.

## H349: held
One SD of target share (6.3 points of his team's targets) goes with **0.9 more catches per 100 pass plays** next season, about 4 more over 500, with his own past rate held.

**Beside**
- **Plain correlations:** target share 0.59, his own past rate 0.63; share minus own -0.04 (-0.07 to -0.01). As a single guide, his past catching is slightly better. Share adds to it.
- **Gain in squared error**, each season forecast from the others: **3.1%** (1.1 to 5.0).
- **With targets per pass play in the base:** share still 0.32 (+0.24 to +0.41), gain 4.0% (1.9 to 6.1). So the share says something beyond being thrown to. A reading I haven't tested: share also counts how much he is on the field, which the per-pass-play rates don't.

| | Share's weight | Plain: share / own past | Gain | Pairs |
|---|---|---|---|---|
| Running backs | -0.01 (-0.17 to +0.13) | 0.39 / 0.56 | -1.2% (-1.8 to -0.4) | 199 |
| Movers (WR, TE) | +0.27 (+0.09 to +0.44) | 0.48 / 0.49 | 2.5% (-2.2 to +7.2) | 174 |
| Stayers | +0.23 (+0.15 to +0.31) | 0.60 / 0.65 | 3.1% (0.8 to 5.5) | 679 |

**What would change the call:** the weight's interval reaching zero; it starts at +0.16. It does not carry to running backs.

## H350: held
One SD of hit rate (1.5 hits per 100 pass-play snaps) goes with **0.25 more sacks per 100** next season, about 1 over 400 snaps. His own past sack rate then adds **0.01** (-0.08 to +0.09).

**Beside**
- **Sacks taken out of hits:** hits without sacks 0.23 (+0.18 to +0.28), past sacks 0.20 (+0.13 to +0.26). Per play rather than per SD, the weight on a hit is the same both ways, 0.17 sacks (that check was added afterwards); what moves is the weight on past sacks.
- **Plain correlations:** hit rate 0.34, sack rate 0.25; difference +0.09 (+0.05 to +0.13).
- **Gain in squared error:** **5.2%** (3.0 to 7.5).
- **With pressure rate in the base:** hits **0.07** (-0.04 to +0.18), gain 0.1%. Pressure 0.34. **Hits add nothing clear once pressures are known.**
- **Play-by-play's hit credit only** (the earlier test's version): 0.31 (+0.24 to +0.38).

| | Hit weight | Plain: hits / sacks | Gain | Pairs |
|---|---|---|---|---|
| Linemen | 0.40 (+0.28 to +0.51) | 0.41 / 0.33 | 7.1% (3.1 to 11.1) | 385 |
| Edge | 0.29 (+0.20 to +0.39) | 0.30 / 0.21 | 4.2% (1.3 to 6.9) | 567 |
| Team defenses | 0.09 (-0.10 to +0.28) | 0.15 / 0.14 | -0.2% (-2.4 to +1.7) | 192 (32 teams) |

It is a player result; for whole defenses it shows nothing.

**What would change the call:** the weight's interval reaching zero; it starts at +0.26. If the claim were "beyond pressures", it would be unclear.

## The checks
- **Known numbers:** cushion's mover correlation 0.107 (logged 0.11), tackles' 0.410 (0.41).
- **Shuffled:** every tested column, swapped within position and season, averages a weight between -0.02 and +0.02.
- **Planted** ([`checks_planted.csv`](checks_planted.csv)):

| Part | Held with nothing planted | Found 0.10 | Found 0.20 |
|---|---|---|---|
| H347 new team over own | 4% | 25% | 66% |
| H347 cushion over separation | 5% | 17% | 41% |
| H348 other tackles add | 5% | 89% | 100% |
| H348 near over far | 5% | 57% | 99% |
| H349 | 6% | 71% | 100% |
| H350 | 4% | 67% | 99% |
| Whole H347 / H348 | 1% / 0.1% | 11% / 42% | 36% / 99% |

H347 is a weak test. Only H348's first part had the 80% power the "below +0.05 is failed" clause needs, and its interval was below zero anyway.

## Changes to the rules, made before any number
1. **H348, near:** also includes the roughly 2% of other tackles that lost yards with no tackle-for-loss credit.
2. **H350, hits:** a sack counts as a hit even where play-by-play gives no hit credit (about 6% of sacks), so "hits include sacks" is true.

**Readings the rules left open** ([`METHOD.md`](METHOD.md)): standard deviations are over each regression's own rows; a two-part hunch fails if either part fails; H347's "other receivers" are WR and TE.
