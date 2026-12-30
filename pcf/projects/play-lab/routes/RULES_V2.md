# Receiver against coverage, version 2: rules, targets and bets

**Started 2026-12-30** (the CEO asked for this piece that day). Version 1: [`RULES.md`](RULES.md), [`RESULTS.md`](RESULTS.md). Each step's rules and odds are committed before its code. Every step is one switch in [`sim.py`](sim.py); with all switches off, version 1 replays exactly (tested).

## What is fitted and what is held back
**Written before any version 2 real number was computed.** Seen before writing: everything in `RESULTS.md` (so man catch and interception rates on hitch, quick out, slant, drag, 2023-2024, are not blind), and by season the throw counts, man share, air yards and time to throw of each route label.

| | Numbers | Status |
|---|---|---|
| **Fitting targets (12)** | Man coverage, 2023-2024, throws to wide receivers: caught, intercepted and **broken up**, on hitch, quick out, slant, drag | Catch and interception seen in version 1; breakup new |
| **Held back** | The same three against man on go routes | Never opened |
| **Held back** | All five routes against zone | Never opened |
| **Held back** | NGS average separation | Never opened |
| **Held back** | 2021-2022 man coverage on hitch, slant and go (same route names, a different coverage charter) | Never opened |
| **Inputs** | Time to throw and air yards by route, man share, cushion, coverage type | Read as inputs |

Held-back numbers are opened only if a man version fits, and the opening is recorded in the results.

**Labels.** 2021-2022 and 2023-2024 name routes differently. `HITCH` and `HITCH/CURL` look like one route (same air yards). `SLANT` and `GO` keep their names. `OUT` (2021-22) mixes quick outs and deep outs (2023-24 splits them), and `CROSS` mixes drags and deep crossers. So quick out and drag are **2023-2024 only**, and the eras are never pooled. Man share and time to throw also shift between eras (different sources).

**Broken up:** an incomplete pass with a pass defender credited in play-by-play who is not a defensive lineman. Passes a lineman got a hand on are dropped from the throws altogether, since the lab has no line.

**Which throws the data shows.** Only the targeted receiver has a route, and the quarterback threw where they liked the look. So real catch rates come from better-than-average looks. The lab throws **every** route. The fit compares all lab throws with real throws, and also reports the lab with its most tightly covered quarter removed, to show how much that choice could matter.

**Separation is not visible to us** except as the held-back NGS average. A place is left for the CEO to chart how close the defender was on about 20 throws: [`ceo_separation.csv`](ceo_separation.csv). Nothing waits for it.

**The CEO's view of corners** (2026-12-30; theirs, not measured by us): a corner looks for the ball only once hip to hip with the receiver; trailing, they never look and play the hands.

## Stop rule
If two rounds of changes to one step don't move its numbers, stop and report. No part is tuned against another to hit the gate. The only searched knobs are version 1's six, searched once, after the steps are fixed. The gate is all 12 targets within two error bars.

## Step 1: a man defender who stays attached (switch `ATTACH`)
Man coverage only. Zone is unchanged.

| Part | Rule | Where the number comes from |
|---|---|---|
| **Press or off** | 35% of man snaps the defender lines up 1.2 yards off (press). The rest keep version 1's cushion | Claude's hand number; free data has no cushion by play |
| **Jam** | Press only. One die at the snap: **good** (30%) holds the receiver to 35% of top speed for 0.5 s; **neutral** (45%) to 60% for 0.25 s; **poor** (25%) the receiver is free and the defender is 0.3 s late for the first second. Odds move by the difference in quickness, as the read of the break does | Hand |
| **Off and patient** | Gives ground at no more than half speed until 4 yards of cushion are left (version 1: 65% and 2.5 yards) | Hand |
| **Turn and run** | Once turned, runs with the receiver at their speed and aims at their hip (0.5 yards to their side, 0.3 over the top), correcting twice as hard as version 1 | Hand |
| **The break** | Version 1's delay and read, unchanged. After the break the defender drives at the receiver, not at a cushion | Version 1 |
| **Finding the ball** (the CEO's rule) | In the last 0.5 s the defender looks back only if **hip to hip**: within 1.5 yards and no more than 0.5 behind. Hip to hip, they go to the ball and can intercept. Trailing, they never look: they keep running at the receiver, can only play the hands (within reach of the receiver), and **cannot intercept** | The CEO; the 1.5 and 0.5 yards are hand |

**Judged by**, at version 1's six default knobs and at its closest setting, switch off against on, with the same dice: gap as the ball arrives, share of throws with the defender within 1.5 yards, broken up, caught, intercepted. The step "moves its numbers" if the gap on the four routes falls by at least 0.5 yards on average **and** breakups rise.

**Note on the order:** the ball still leaves early until step 2, so step 1 is judged on what the defender does, not on the gate.

| Idea | Claim (at version 1's default knobs, average of hitch, quick out, slant, drag) | Odds | Middle and 80% range |
|---|---|---|---|
| I1890 | The gap at arrival falls by 0.5 yards or more | 70% | falls 0.8 yd (0.3 to 1.6) |
| I1891 | Breakups rise by 2 points or more | 60% | +3 points (0 to 8) |
| I1892 | After step 1 the gap is still over 1.5 yards on the quick out and drag (the early ball, no help) | 75% | 2.0 yd (1.3 to 2.8) |

## Bets for the whole version
| Idea | Claim | Odds | Middle and 80% range |
|---|---|---|---|
| I1893 | After steps 1 to 3, one setting of the six knobs fits all 12 targets | 25% | closest worst miss 3 bars (1.5 to 6) |
| I1894 | The closest setting breaks up at least two thirds of the real share on the four routes (version 1: about none) | 65% | 0.9 of real (0.4 to 1.2) |

Later steps add their rules and odds below, before their code.

## Step 1, measured ([`gate_v2_step1.txt`](gate_v2_step1.txt))
At the default knobs the gap on the four routes fell 3.61 to 3.07 yards (I1890, bar 0.5: met, only just) and breakups rose 10.7 to 11.6% (I1891, bar 2 points: missed; I1892 held). New: balls out of reach rose on slant and drag, because the throw is aimed where an unjammed receiver would be, early. Step 2 changes who aims and when. **The switch is kept.**

## Step 2: a quarterback who waits (switch `WAIT`)

| Part | Rule | Where the number comes from |
|---|---|---|
| **When** | The ball leaves at a real `time_to_throw` for that route, drawn with the same die as before, go routes included | Data (input) |
| **Where** | At the throw the quarterback leads the receiver: from where the receiver actually is, along the rest of the route. The ball arrives after its flight at 22 yards a second | Version 1's ball speed |
| **Route pace** | A receiver with time to fill cannot sprint the whole way. Until the ball is in the air they run at a share of top speed: **slant and go: the share that puts their median catch point at the median real air yards** (at median throw time); **quick out: the share that puts it 7 yards outside where they started** (1.5 inside the sideline); **hitch and drag: 0.75** | Air yards (input); 7 yards and 0.75 are hand |

Air yards on hitch, quick out and drag are then not fitted: a weak check, since I have seen the real medians.

**Judged by** the same numbers as step 1. It "moves them" if the gap falls by at least 0.5 yards on average and breakups rise.

| Idea | Claim | Odds | Middle and 80% range |
|---|---|---|---|
| I1895 | The gap at arrival falls by another 0.7 yards or more (default knobs, four routes) | 75% | falls 1.1 yd (0.4 to 1.9) |
| I1896 | At version 1's closest knobs breakups rise from under 1% to 5% or more | 40% | 4% (1 to 10) |
| I1897 | Median air yards are within 2 yards of real on hitch, quick out and drag | 55% | worst of the three off by 2 yd (1 to 5) |
