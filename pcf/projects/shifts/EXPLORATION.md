# Shifts: does a lineman's own on/off gap repeat? (exploration, 2026-12-26)

## In short
- **Does a man's own gap repeat?** For the pass rush, no. For runs, the data can't tell.
- **What helped:** nothing to add to WAR yet. The test kit did the work: 4 cards, each a few seconds.
- **What failed:** pressure did not repeat in either test; both run tests stopped at "can't see it".
- **Why:** one season says very little about one man. About a tenth of the spread between linemen's gaps is more than chance.
- **Cards used:** 4 of 12. Stopped early by the rule: neither gap repeats.
- No go or no-go here; that is the strategy chat's review.

**The gap:** what changes when he sits, against plays with him on, in the same game, with down, distance, score, clock and the offense's personnel held. 2016-2024, edge and interior linemen who sat 10-60% of their plays. Men who changed teams are left out of every comparison (H376 waits for the CEO's confidence).

## The four cards
Each was committed with its odds before it ran. Nothing was tuned afterwards.

| Card | Question | Planted check | Answer | Claude's chance |
|---|---|---|---|---|
| S1 (I1297) | Do last season's 40 biggest pressure drops lose more pressure when they sit than other linemen? | 0.8 points found 60% (needs 60%) | **Not shown:** -0.16 points (-0.77 to +0.44), beat 8 of 19 shuffles | 35% |
| S2 (I1272) | The same for the 40 costliest to lose on runs, yards a run | 0.08 yards found 42% | **Can't see it** | 25% |
| S3 (I1273) | Does this season's pressure gap go with last season's? | correlation 0.10 found 82% | **Not shown:** +0.02 (-0.04 to +0.08); 1,161 pairs, 472 men | 55% |
| S4 (I1274) | The same for the run gap | correlation 0.04 found 20% | **Can't see it** | 20% |

## How much one season says about one man

| | Pressure | Yards a run |
|---|---|---|
| Spread of one-season gaps between linemen | 6.4 points | 0.78 |
| Typical error of one man's gap (median) | 4.9 points | 0.62 |
| Share of the spread that is more than chance | about 9% | about 10% |

A star rests and the pressure drops 1.5 points on average (F1190). One man's season has an error three times that size. Even a gap that never changed would correlate only about 0.09 from one season to the next, which is why the test looks for 0.10.

## The case against
- **A small repeat is not ruled out.** S3's interval reaches 0.08, close to what a fixed trait would give. S1's reaches a 0.8-point extra drop, about half the star average.
- **S1 only just cleared the planted check.**
- **Runs are unanswered, not absent.**
- **One season against one season.** Two or three pooled seasons would cut the error; the stop rule ended the round before that was tried.
- **The correlation weighs every man the same,** above a minimum of about 30 plays off. Weighting by plays might see more.
- **Only rotating linemen are measured.** A man who almost never sits has no gap, and those are often the best.
- **Choosing who stayed uses the season being tested** (a midseason trade drops him). Fine after the season; not a live rule.
- The one-season table counts every lineman-season, not split by anything.

## What follows
- **I1270** (the pooled gap beside WAR's line value) got its one test and **can't be seen** (192 team-seasons; a planted +0.3% found 0 of 40 times). Shifts closes. The pooled repeat of +0.08 (0.02 to 0.15) stays a lead: it was seen once, unplanned ([`pooled_repeat.py`](pooled_repeat.py)).
- The group result (F1190: stars' absences cost pressure) stands. It says something about 80 men together, not about one of them.
- Untried, if the review wants more: several seasons pooled; run and pass gaps by where he lines up; men who missed whole games.

Code: [`repeat.py`](repeat.py); cards in [`../autopilot/cards/shifts/`](../autopilot/cards/shifts/); every run in [`../autopilot/results.jsonl`](../autopilot/results.jsonl).
