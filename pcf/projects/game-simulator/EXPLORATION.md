# The first simulator: what the exploration found (2026-12-23)

Plan: [`PLAN.md`](PLAN.md). Exact rules, written before any result: [`explore/MEASURES.md`](explore/MEASURES.md). Five fake games to read: [`explore/GAMES.md`](explore/GAMES.md).

## Short version
- **The stunt double passes from the stands.** On 2019-2024, a simulator that draws old plays with no memory sits within ordinary season-to-season distance of real football on all five checks.
- **But four of the five checks are too blunt to prove it.** They missed the mistake we planted, so by the written rule only **Late game** passes. I1132 (B passes at least three of five) fails.
- **Adding teams did not add realism.** B (tilted by Elo) has margins that are too wide; A (no teams) is closer on scores.
- **H324: no "day" shows up.** Blowouts in real games split the same way as blowouts in fake games that have no good or bad days. Proposed verdict: failed.
- **Go**, to a second round aimed at the late game and at sharper checks.

## The noise, first
How much one real season differs from another (typical gap between two seasons, 2012-2024):

| Measure | Typical gap | Measure | Typical gap |
|---|---|---|---|
| Total points a game | 2.3 points | Drives ending in a touchdown | 2.4 points of share |
| Margin | 1.1 points | Drives ending in a punt | 3.5 points of share |
| Games decided by 3 | 3.0 points of share | Drives a game | 1.1 |
| Blowouts (17+) | 5.2 points of share | Leader's seconds a play, late | 0.67 s |

- **Seeds barely matter.** At 200 games per matchup, five seeds move a check's distance by under 1% of its pass mark and any measure by under 0.03 of a typical gap. 200 was used throughout.
- **This is the limit of the whole test.** A season has only about 256 games, so seasons differ a lot by luck, and a simulator can hide inside that. Full tables: [`explore/noise.txt`](explore/noise.txt).

## The five checks
Distance is in typical season gaps, averaged over the check's measures. A check passes if the distance is at or under the pass mark **and** the check caught its planted mistake.

**2019-2024 (the one look, code committed first):**

| Check | Pass mark | A | B | Caught its mistake? | A | B |
|---|---|---|---|---|---|---|
| Scores | 1.39 | 0.73 | 0.99 | no | blind | blind |
| Comebacks | 1.61 | 0.18 | 0.34 | no | blind | blind |
| Drives | 1.57 | 1.33 | 1.34 | no | blind | blind |
| Big plays and turnovers | 1.41 | 0.81 | 0.75 | no | blind | blind |
| Late game | 1.43 | 1.18 | 1.04 | yes | **pass** | **pass** |

**2012-2018 (build seasons, pass marks from those seasons):** Late game and Big plays and turnovers passed for both. Scores and Comebacks were blind. Drives was blind and also just over its mark (A 1.51, B 1.55, mark 1.50). [`explore/checks_build.txt`](explore/checks_build.txt).

**In football units, 2019-2024:**

| Measure | Real | A | B |
|---|---|---|---|
| Total points | 45.7 | 45.3 | 45.4 |
| Spread of totals (sd) | 13.8 | 12.9 | 12.9 |
| Margin | 11.2 | 11.4 | 12.4 |
| Decided by 3 / by 7 | 13.9% / 8.1% | 11.7% / 6.2% | 10.9% / 5.8% |
| Blowouts (17+) | 25.8% | 25.5% | 29.6% |
| Won after trailing by 7+ entering the fourth | 7.8% | 8.0% | 7.1% |
| Won after trailing by 10+ at the half | 9.6% | 9.1% | 8.1% |
| Drives ending TD / FG / punt | 22.4% / 15.1% / 35.8% | 21.0% / 14.2% / 38.1% | 21.1% / 14.1% / 38.1% |
| Drives ending with the half | 7.0% | **7.8%** | **7.8%** |
| Plays / minutes per drive | 5.81 / 2.76 | 5.65 / 2.64 | 5.64 / 2.63 |
| Turnovers per side | 1.31 | 1.39 | 1.39 |
| Big plays per side | 3.69 | 3.83 | 3.81 |
| Leader, last 10 min: run share / seconds a play | 72% / 27.9 | 70% / **26.2** | 70% / **26.4** |
| Trailer, last 10 min: run share / seconds a play | 23% / 19.0 | 21% / 18.6 | 21% / 18.6 |

Bold = more than two typical season gaps from real. All 40 measures: [`explore/checks_final.txt`](explore/checks_final.txt).

## The planted mistakes
| Mistake put into B | Check | How far it moved B (mark) | Caught? |
|---|---|---|---|
| Every side has a good or bad day (±0.05 expected points a play) | Scores | 0.24 (1.39) | no |
| same | Comebacks | 0.09 (1.61) | no |
| Turnovers 20% too common | Drives | 0.83 (1.57) | no |
| same | Big plays and turnovers | 1.03 (1.41) | no (yes on 2012-2018: 1.27 against 1.26) |
| Leaders use 15% less clock late (added by Claude) | Late game | 2.29 (1.43) | **yes** |

**Why they were missed:** a check averages 6 to 10 measures, so a mistake that moves two or three of them a lot gets diluted. Turnovers 20% too common moved "turnovers per side" by about two typical gaps, and the check's average still stayed under its mark. A ±0.05 day is about ±3 points a game per side, which moves the average margin by only about half a point.

## H324: better that day?
Technical unit: a play's **points-value** is its expected points added.

### Real? No day shows up
Each game's drives are split into odd and even. The number is how much a side's edge in one half repeats in the other, real games minus fake ones, turned into the size of a "day" in points a play. 95% intervals.

| | 2012-2024 | 2019-2024 |
|---|---|---|
| **As written (deciding), all games** | **+0.02 (-0.04 to +0.05)** | +0.04 (-0.04 to +0.07) |
| A planted day of 0.05, same test | 0.026 (0.023 to 0.029) | 0.023 (0.018 to 0.028) |
| Without the score control, all games | -0.07 (-0.08 to -0.05) | -0.05 (-0.08 to +0.02) |
| A planted day of 0.05, same test | 0.052 (0.050 to 0.054) | 0.050 (0.048 to 0.052) |
| 17+ games only, as written | +0.09 (+0.05 to +0.11) | +0.09 (+0.03 to +0.12) |
| 17+ games only, without the score control | -0.06 (-0.09 to +0.04) | -0.01 (-0.09 to +0.08) |

- **The written test is weak.** It recovered only half of the planted day, because controlling for the score at each snap soaks up part of a good day. Claude added the version without that control after seeing 2012-2018; it recovers the planted day and is shown as a second opinion, not the decider.
- **Without that control, real sides repeat their edge less than fake ones,** which would fit teams easing off when ahead and pressing when behind. That reading is not tested.
- **The 17+ rows** lean yes under the written test and vanish without the control. They pick games by how they ended, so they were never the decider.
- **What can't be ruled out:** a small day. About 3 points a game per side is near the edge of what 3,400 games can show.
- **All season?** A side's edge does not carry to its next game (correlation 0.01).

### Whose doing is a blowout? The same as in a game with no days
Average 17+ game, 2012-2024, the winner's margin in points:

| | Margin | Expected gap (Elo) | Five biggest plays, net | Steady play-to-play edge |
|---|---|---|---|---|
| Real (871 games) | 24.4 | 4.2 | 6.3 | 14.0 (57%) |
| Fake, no days (B) | 25.1 | 3.6 | 6.9 | 14.5 (58%) |

- The steady edge is over half of the margin, which on its own looks like "one much better team that day". **The fake games, which have no days at all, show the same or slightly more** (difference -0.6 points, -1.1 to -0.1). So it is what any 24-point game looks like after the fact. **Not held.** 2019-2024 says the same (-0.2, -0.9 to +0.5).
- Counting only the winner's best five (21.1 points) leaves a steady part of -0.8: the answer depends on netting, and neither way beats the fake games.
- Added after the look, not deciding: close games (1-8 points) split alike in real and fake games (steady part 2.2 against 2.3 of 4.5), and a 17+ winner then beats its new Elo gap by +0.1 points (-0.8 to +1.1).

### Does a day pay? No
The day measured on 2012-2018 was zero, so there was nothing to add. Forcing a 0.05 day into B made 2019-2024 worse: margin about 12.9 against 12.4 (real 11.2), blowouts about 31% against 29.6% (real 25.8%).

**Proposed verdict: failed** (the CEO 40%, Claude 50%). Real? No, at any size this data can see. Pays? No.

## The pasted ideas (I1124-I1131)
**None was run.** The plan runs one only to fix a check that failed, and none did: Late game passed, and the other four were inside their marks but blind, which no idea can fix.

| Idea | Why not run |
|---|---|
| I1124 trailing late, more completions, fewer deep | No failed check; a draw from like situations already carries it |
| I1125 no-huddle narrows the menu | No check looks at call variety |
| I1126 a sack changes the next dropbacks | No check looks at it |
| I1127 protection tires late | No check looks at it |
| I1128 runs set up play action | No check looks at it |
| I1129 interceptions jump when trailing late | No failed check; the draw is already by score and clock |
| I1130 false starts bunch on the road late | No check looks at it |
| I1131 backed up inside the 5 | No failed check; the draw is already by field spot |

## What gives the fake games away
1. **The leader wastes the clock badly:** 26.4 seconds a play late, real 27.9.
2. **More drives die with the half:** 7.8% against 7.0%.
3. **The key margins are short:** 3 and 7 together are 16.7% of games, real 22.0%. Each is within season luck, but the shortfall shows in every window.
4. **Team strength overshoots:** B's margins and blowouts are too big. A, with no teams, already spreads margins about right.
5. **Reading the games:** a play can run across a quarter break, and odd late choices appear (in game 2 a second-down field goal with 2:00 left).

**The likely cause of 1, 2 and 5 (not proven):** the last two minutes are thin. To reach 25 plays the simulator borrows from earlier in the half, so it runs and passes when real teams kneel or kick. In the last 30 seconds a fake leader runs about six times as many runs and passes as a real one.

## Go or no-go
**Go.** Ordinary football comes out of a memoryless draw, and the tells are specific: the last two minutes and the team tilt. Two things should come first: checks that can see (they can't pass anyone today), and late plays drawn by exact clock.

**The case against:** "inside the mark" mostly reflects how noisy a season is. A simulator that had turnovers 20% too common also sat inside it. Nothing here says the games would help forecast anything.

## Engine and data faults found and fixed (all before the 2019-2024 look)
| Fault | Effect |
|---|---|
| Two-point tries logged as "no play" were skipped | 28 of 4,927 games had the wrong final score |
| One 2011 game logs two touchdowns twice | 37-23 instead of 31-17 |
| An overtime winner was logged as using the rest of the clock | Up to 15 minutes; such a play could be drawn in the fourth quarter |
| The two-minute stop was applied twice | About 1% too many plays |
| A missing "next down" | A warning, no effect on results |

All truth checks then passed ([`explore/test_engine.txt`](explore/test_engine.txt)). Nothing was found after the look, so there was no rerun. **Left as is:** the fake game has no quarter breaks, and fake games still have about 1% more plays than the pool, in the last two minutes of each half.

## Technical calls (for veto)
- Regular season only.
- Elo's gap for 2012-2015 is a refit on earlier seasons (matches the saved history at r 0.998, 0.2 points apart).
- Points-value is our own table from 2006-2011, so real and fake games are scored alike and add up to the margin.
- B's tilt draws a second play of the same kind from the same situation and keeps the better or worse one.
- A third planted mistake (late clock), and "caught" means further than the mark from clean B.
- The deciding distance pools 2019-2024; pass marks use 2012-2018 pairs for the build look and 2012-2024 for the final one.
- Kickoffs come only from seasons with the same kickoff line, so 2024's new kickoff has old returns.
- The last play of overtime takes 6 seconds; a play cut by the two-minute stop gets the time of a like play from 3:00-5:00.
- H324 uses 2012-2024, not the 2006-2024 its row names.
- The second H324 version (no score control) was added after the 2012-2018 look; the close-game and next-game reads after the 2019-2024 look.
- The five games are in their own file.

## Proposed rows (nothing edited outside this folder)
**`HUNCHES.md`, H324:** Verdict **proposed failed**. Size: day +0.02 expected points a play (-0.04 to +0.05); steady edge 14.0 of 24.4 points against 14.5 with no days. Real? no (small days can't be ruled out). Pays? no.

**`IDEAS.md`:**
- I1132: **killed**: B passes 1 of 5 by the rule (Late game). All five are inside their marks, four of them blind.
- I1124-I1131: open, unrun; re-home to the simulator's next round, or close if there is none.
- New (Claude, origin `project`; ids to be given): 
  - Judging each measure against its own season band catches both missed mistakes: 65%.
  - Drawing late plays by exact clock and timeouts brings drives ending with the half to 7.2% (80% 6.9 to 7.6): 55% that the gap at least halves.
  - A tilt of about half strength brings B's margin within 0.5 of real without hurting comebacks: 65%; margin 11.6 (80% 11.3 to 12.0).

**`FINDINGS.md`** (team/game level, source H324 and this note):
- No good or bad day shows within a game beyond what the score and the expected gap explain; small ones can't be ruled out.
- A blowout breaks down into gap, big plays and steady edge the same way a no-day fake game does.
- A 17+ win says nothing about the next game that Elo has not already taken in.
- Drawing past plays with no memory gives scores, comebacks and drive endings within season luck; late clock use and end-of-half drives are off.

**`registry.yaml`:** `game-simulator`, status `exploring` (go), depends on `elo`, cadence `retrospective`, goal: realistic games.

## Rerun
In `explore/`, with `PYTHONPATH` set to `pcf/src` and `PCF_DATA_DIR` to the data folder: `data.py`, `test_engine.py`, `run.py noise`, `run.py sim build`, `run.py report build`, `h324.py build`, then `run.py sim final`, `run.py report final`, `h324.py final`, `extras.py`.
