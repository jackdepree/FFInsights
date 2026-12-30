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

## Step 1 corrected, and step 2 measured
**A fault in step 1 as written.** The hip spot (0.5 yards to the side, 0.3 over) is 0.58 yards from the receiver, inside the 0.7 the two bodies need. The defender shoved the receiver off the ball, and halving the time step moved go-route catches by 2 points. **Changed to 0.7 and 0.4**, and step 1 re-measured: the gap fell 3.61 to **3.16** yards (0.45, under the 0.5 bar) and breakups 10.7 to 10.1%. **On its own, step 1 missed both of its bars** (I1890 and I1891 failed).

**Step 2** ([`gate_v2_step2.txt`](gate_v2_step2.txt)): gap 3.16 to 2.41 yards, breakups 10.1 to 26.6% (I1895 met). At the closest setting breakups stayed at 1.3% (I1896 failed). Median air yards 5.7, 3.7 and 5.5 against 6, 4 and 4 (I1897 held). Slant and quick out need a pace of 0.35 and 0.36 of top speed to land where real ones do (the solver's floor is 0.35, not stated above), and slant still lands 1.3 yards deep: **that is a jog, and a known fault.**

**Is step 1 worth keeping?** With the patient quarterback on, the stick-with-him defender takes another 0.3 to 0.4 yards off the gap ([`gate_v2_ablation.txt`](gate_v2_ablation.txt)). Both switches are kept.

## Step 3: one underneath defender (switch `HOLE`)
Man coverage only.

| Part | Rule | Where the number comes from |
|---|---|---|
| **When there** | On a share of man throws equal to the share that are Cover 1 with four or fewer rushers (0.47) | Data (input) |
| **Where** | 9 yards toward the middle of where the receiver lined up, 4.5 yards deep (spread 1) | Hand |
| **Who** | A linebacker: 40 of 4.65 | Combine |
| **What they do** | Watches the quarterback. Holds the spot; when the receiver comes within 6 yards moving toward them, steps into the path at 60% speed. Sees the throw at once and breaks on the ball | Hand |
| **At the ball** | Within 1.5 yards of it they get their own die, with the same play and interception knobs as the man defender. Bodies collide with the receiver | Version 1's rules |

**Judged by** slant and drag: it "moves them" if their catch rate falls by 2 points or more.

| Idea | Claim (default knobs) | Odds | Middle and 80% range |
|---|---|---|---|
| I1898 | Drag breakups plus interceptions rise by 3 points or more | 55% | +4 points (0.5 to 12) |
| I1899 | Drag catch rate falls by 3 points or more | 55% | falls 4 points (1 to 10) |
| I1900 | Hitch and quick out move by under 1 point | 90% | 0.1 (0 to 0.6) |

## Step 3, measured ([`gate_v2_step3.txt`](gate_v2_step3.txt))
Drag catch fell 77.8 to 61.6% (I1899 met) and drag breakups plus interceptions rose 17.4 to 21.8% (I1898 met). Hitch and quick out did not move (I1900 met); slant barely did. **Known side effect:** drag balls out of reach rose 0.5 to 14.8%, because the linebacker bumps the receiver off the line the quarterback led them to. **The switch is kept.**

## The one search (written before it runs)
Version 1's six knobs, version 1's ranges, all three switches on, against the 12 targets. 500 random settings (600 plays a route), 400 near the best 40 (1,500 plays), the best 40 re-run (8,000 plays). A setting fits if all 12 are within two error bars. Smaller than version 1's search, to stay short of heavy runs.

# Version 2.1 (rules and odds written before any of its code)

The strategy chat held version 2's page: its faults would decide the CEO's grades. Three fixes and one fairer comparison, each a switch on top of version 2, which replays exactly without them. The receiver's jog on slants and quick outs stays as it is; it is only traced. Round two for man coverage: if neither headline number moves clearly (below), we stop.

## Switch `SIT`: the off corner drives on the break

| Part | Rule | Where the number comes from |
|---|---|---|
| **What they see** | The receiver as they were one reaction ago (version 1's read: good, neutral or poor) | Version 1 |
| **A break is** | The receiver, as seen, heading more than 31 degrees off straight upfield (sideways speed over 0.6 of upfield speed, moving at 1 yard a second or more), or no longer going upfield (under 1 yard a second after 0.8 s) | Hand |
| **What they do** | From then on they stop giving ground and run at the receiver's hip spot. Before it, they backpedal as before | Version 2's hip spot |

This also fixes a fault found in the code: a slant runs at exactly 45 degrees, so the old test (sideways more than upfield) never saw it.

## Switch `STAY`: the press corner feels the receiver stop

| Part | Rule | Where the number comes from |
|---|---|---|
| **When** | Press corners only, while within 1.5 yards of the receiver and level with them or over the top | Version 2's arm's reach |
| **What** | They will not run upfield faster than the receiver is running **now** (hands on, so no reaction delay). Sideways is unchanged | Hand |

## Switch `FACE`: who can see the ball

| Part | Rule | Where the number comes from |
|---|---|---|
| **Trailing** | The corner is between the receiver and the line: more than 0.5 yards shallower. A trailing corner never looks back | The task; 0.5 is version 2's |
| **Otherwise they see the ball if** | they are within 1.5 yards, **or** they are facing the quarterback: still backpedalling, moving under 2 yards a second, or moving toward the quarterback's side of them | 1.5 is version 2's; 2 is hand |
| **When** | Decided once, when the ball can first be seen, as in version 2 | Version 2 |

## Which lab plays count as thrown

Real throws went to receivers the quarterback liked; the lab throws every time. **Rule:** the quarterback has two looks at the same route and throws to the more open one. Lab play *i* is paired with play *i + n/2* of the same setting, and the one with the larger gap to the nearest defender **at the moment of release** is thrown. Half the plays count. There is no number in it to tune. It reads nothing from after the release. Gates and the search are shown with and without it; **the verdict below is on the thrown plays**, fixed now.

## What counts as fixed, and as moved

| Fault | Fixed when (closest setting of the 2.1 search) |
|---|---|
| Off corner backs up for ever | On hitch, quick out and slant, off corners are a median of 2.5 yards or less deeper than the receiver at arrival |
| Press corner runs past a hitch | Median of how far they get beyond the receiver's deepest point is 1.5 yards or less |
| Trailing is wrong | True by the rule; a test holds it |

**Man coverage moves clearly** if the search's closest worst miss is 4.4 error bars or less (version 2: 5.4), **or** the lab's slant breakups exceed its quick out breakups by 3 points or more (version 2: −0.8; real: +10.3). If neither, no third round.

## The search
Version 2's, unchanged in size and ranges, with all six switches on, once with every play counted and once with thrown plays only.

## Bets (I1901, a setting fits all 12: 10%)

| Idea | Claim | Odds | Middle and 80% range |
|---|---|---|---|
| I1902 | `SIT`: off corners end 2.5 yards or less deeper than the receiver on a slant (median) | 80% | 1.2 yd (0 to 3) |
| I1903 | `STAY`: the press corner gets 1.5 yards or less beyond a hitch (median) | 70% | 1.0 yd (0.3 to 2.5) |
| I1904 | `SIT` takes 0.5 yards or more off the gap at arrival (default knobs, four routes) | 70% | falls 0.7 yd (0.2 to 1.4) |
| I1905 | `FACE` adds 2 points or more of breakups (default knobs, four routes) | 55% | +2.5 points (−1 to 7) |
| I1906 | At the closest setting, slant breakups exceed quick out breakups by 3 points or more | 30% | +1 point (−3 to +7) |
| I1907 | The closest worst miss is 4.4 bars or less | 40% | 4.7 bars (3 to 6) |
| I1908 | The thrown rule raises catches by 3 points or more (default knobs, four routes) | 70% | +4 points (1.5 to 7) |
| I1909 | The jog is forced by real throw time against real catch depth, not by how the route is drawn | 70% | not a size |

## `STAY`, round two (written before its code; measured round one first)
Round one did not fix the fault: the press corner still gets a median 2.2 yards past a hitch (fixed is 1.5). Traced on one play: the corner is beaten off the line, is still **behind** the receiver when the receiver throttles down, and passes them at speed, so a rule for a corner already over the top never bites.

**New wording, replacing round one:** while within 1.5 yards of the receiver, on either side, a press corner's upfield speed is at most the receiver's upfield speed now, plus the speed they could still stop from before passing the hip spot (square root of 2 × 8 × yards short of it; 8 is version 1's figure for closing on a body). No new number. This is the last round for this switch.

| Idea | Claim | Odds | Middle and 80% range |
|---|---|---|---|
| I1910 | `STAY` round two: the press corner gets 1.5 yards or less beyond a hitch (median, closest setting) | 55% | 1.4 yd (0.8 to 2.1) |
