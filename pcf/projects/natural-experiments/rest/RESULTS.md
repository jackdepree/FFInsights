# A weaker rush nobody chose, and the same secondary: results (2026-12-29)

**Short answer.** We still can't say whether the same defensive backs give up more behind a weaker rush. All three ways of finding changes nobody chose in the moment are **too weak to see an effect of the size we expect**, so none of the three answers was opened.

- **Planned rest (I1675):** a player's usual rest pattern says very little about who is on the field on a given play once the situation is held. It accounts for about **0.4%** of the within-game changes in the rush. A planted effect was found **7%** of the time (60% needed).
- **Top rusher ruled out before kickoff (I1680):** the closest of the three. The rush is clearly worse without him, but a planted effect was found **38%** of the time.
- **A rusher hurt mid-game (I1731, mine):** 1,406 cases, found **9%** of the time.

That also means nothing here contradicts or confirms the first try's +0.019 points a throw.

Rules written before any outcome: [`RULES.md`](RULES.md). Code: [`habits.py`](habits.py), [`est.py`](est.py), [`t1.py`](t1.py), [`t2.py`](t2.py), [`t3.py`](t3.py), [`second.py`](second.py), [`rebuild.py`](rebuild.py). Outputs: `data/interim/planned_rest/`. 2016-2024 only (2016 feeds habits).

**"A step"** is the first try's unit: roughly a good rush to a bad one. The planted effect is 0.015 points a throw a step (0.02 for test 2, from its row).

## One row per claim

| Claim | Planted check: found (false alarms) | What was opened | Verdict | Claude's odds before |
|---|---|---|---|---|
| I1675: points a throw behind the rush the rest habit predicts | **7%** (6%) | First stage and the two zero checks only | **Can't see it** | 35% the check passes (it did not) |
| Same, sacks in; completion over expected | 8%, 7% | nothing | Can't see it | none |
| The habit moves the actual rush | none (no outcome) | 0.47 steps a step of predicted rush, F 103 | Real but tiny: see below | none |
| Zero check: shotgun | would find the first try's -1.7 points **11%** of the time | -2.8 points (-5.7 to +0.2) a step of predicted rush | Reads zero, **but could not have moved** | 45% both read zero |
| Zero check: the play before | would find +0.020 **7%** of the time | -0.157 (-0.222 to -0.091) | **Moved**, and it was my controls: see below | (above) |
| I1680: points a throw without the top rusher | **38%** (8%) with any backs; 19% with the same backs | Only the rating: **0.64 steps worse** without him (0.56 to 0.72), 501 games | **Can't see it** | 30% the check passes (it did not) |
| I1731: points a throw while a hurt rusher is off | **9%** (10%) | First stage and the two zero checks only | **Can't see it** | 20% the check passes (it did not) |
| Zero check: shotgun (I1731) | 27% | +0.2 points (-0.1 to +0.6) | Reads zero, could not have moved | none |
| Zero check: the six snaps before the injury | 10% | +0.044 points a dropback (+0.002 to +0.085) | **Moved**, barely | none |

## Test 1: why planned rest can't see it

**The habit is real but weak.** Guessing who is on from earlier games is better than a flat guess (squared error 0.20 against 0.25). Today's own stints do much better (0.13), which is the point: most of a rotation is settled during the game.

| Instrument | Actual rush a step of predicted | How much the predicted rush varies (steps, actual 0.50) | Planted +0.015 a throw found |
|---|---|---|---|
| Share by drive number (simple) | 0.25 | 0.085 | 6% |
| **Stint chain (decides: larger F)** | 0.47 | 0.070 | 7% |
| Habit applied to today's actual stints (labelled, uses today's choices) | 0.72 | 0.330 | 30% (sacks in 42%, completion 65%) |

- **F is 103, so it isn't a "weak instrument" by the usual rule.** The link is certain. It is just far too small to carry a 0.015 effect: the check would need about **180 times** the data.
- **Even the version that uses today's stints can't see it** (30%). So no better rest habit will rescue this: rest timing alone can't settle 0.015 points a throw on 2017-2024.
- **With drive number, snaps so far and quarter not held** the first stage is 0.49 and the check still finds 6%.

**The play-before check that moved.** The predicted rush depends heavily on the play's place in its drive (about 0.13 steps worse at the first snap than the fifth), and I held that place as a straight line. Held as separate steps, the check reads **+0.012 (-0.047 to +0.071)**, and the first stage stays (0.58, F 133). This is a second look: it moves no verdict. The lesson: an instrument built from a rule of timing needs that timing held exactly, not as a line.

## Test 2: the top rusher out

- **Same backs costs too much.** Comparing only plays with the same defensive backs in both kinds of game leaves 352 games and 19% found. Across any backs, 501 games and 38%.
- **It is the nearest miss:** about **1.9 times** the games would reach the bar. Seasons before 2016 have injury reports but no VOE rush value, so the top rusher would have to be picked another way, and the backs couldn't be held. That would be a new test with its own rules, not a rerun.

## Test 3: a rusher hurt mid-game

1,406 injuries where a front man missed the next snap (median 5 snaps missed; 66% came back). One man out moves the on-field rating by only 0.13 of his own gap, because three others are still there and his replacement isn't always worse. Before the injury the offense was already doing a little better (+0.044 a dropback), so injuries may not be a clean draw: long, losing drives may produce them. I would not lean on one check that only just clears zero.

## Rebuilt in separate code ([`rebuild.py`](rebuild.py))
- The habit, one man and one snap at a time from earlier games only, on 60 games and 630 man-games: **identical**. That also shows no habit reads its own game or a later one.
- First stage 0.477 (0.473). The play-before check -0.158 as a line, +0.015 as steps (-0.157, +0.012).
- Test 2 from game totals: found 36% (38%).
- Every "found" share matches what its shuffled spread implies on paper (7% and 7%, 40% and 38%, 7% and 9%).

**What the rebuild found:** my first rebuild disagreed, for two reasons. It counted games before a man joined the team (the rebuild's mistake). And the original gives a man **no history from seasons he was listed at another position**, so a linebacker turned edge rusher starts as an unknown (about 3% of man-games). That is a weakness in the habit; it can't turn 7% into 60%.

## What was built differently from the rules, or isn't in them
- The play's place in its drive was held as a straight line (the rules said "the play's number", not which form).
- The extra planted checks (simple habit, today's stints, time not held) ran after the deciding one, for information. None opened an outcome.
- Before 2019, weekly rosters don't mark game-day inactives, so only injury reports rule a man out there.
- The earlier try's rating differs from the one rebuilt here by rounding only (correlation 0.99999).

## The case against
- **"Can't see it" leans on the size.** At twice the expected effect test 2 would probably pass. Tests 1 and 3 still would not.
- **The habit is simple.** It ignores down-and-distance specialists. But down, distance and package are held, so that part would be taken out anyway.
- **The zero checks tell us little** in either direction: none of them had much chance of moving.

## What I'd doubt
- That the -0.157 is all my controls. The fix was chosen after seeing it, though it has a plain mechanism and the rebuild agrees.
- The first try's number. It stays where it was: **unclear**, with coaches and offenses reacting. Three cleaner designs could not test it.

## Method
The predicted-dose instrument follows [Goldsmith-Pinkham, Sorkin and Swift (AER 2020)](https://www.aeaweb.org/doi/10.1257/aer.20181047) and the caution in [Borusyak and Hull (Econometrica 2023)](https://www.nber.org/papers/w27845) that exposure which isn't random has to be held. I read search summaries of both, not the papers.

## Don't redo
- A rest-habit instrument for anything near 0.015 points a throw.
- Mid-game injuries to one rusher as the change: it moves the rush too little.
- "Same defensive backs" across games with and without one man: it halves the sample.
