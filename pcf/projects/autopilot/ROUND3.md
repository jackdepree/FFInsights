# Round three: the four line hunches, a next-season card, and VOE's weakest values (2026-12-26)

## In plain words

- **The line hunches:** one held (a feared lineman frees the others, a little), one failed, two can't be seen.
- **The new card works on real claims, but it is weak.** On one season of values per player it usually can't see a gain of 1% to 2%.
- **Coverage, run defense and a back's after-contact yards: nothing found.** 2 cards failed and 8 couldn't see the size we expected.
- **Matchups can't be seen in WAR's weekly units.**

## The line hunches

[`../shifts/H377_H380.md`](../shifts/H377_H380.md). Proposed: H377 failed (second half unclear), H378 held but small, H379 and H380 unclear.

## The `next_season` card

One row per player and season ([`players.py`](players.py)); outcome is next season's; players resampled; 19 shuffled copies within season and position; a minimum of chances; men who changed teams reported beside.

| Proof | Settled answer | Kit's answer | Planted effect found |
|---|---|---|---|
| F9, pressure to sacks | held | **pass**, +11.6% (+8.2 to +15.3), 19 of 19 | 100% |
| F140, years to snap share | held | **pass**, +1.1% (+0.5 to +1.6), 19 of 19 | 95% |
| 20 random columns | | **0 of 20 passed** (at most 2 allowed) | |
| F110, F16, F3, F143, F532, F1007 | one held, five no gain | **can't see it**, all six | 10% to 48% |

**Not met: no settled "no gain" claim came back as "fail".** All five tried were too small to see. The only fails on the proof designs are the 20 random columns. I stopped rather than keep shopping for one that would.

Also: the quarterback cards were first refused (too few earlier rows) and F143's once (no previous season in 2016); each was moved a season later before any answer.

## VOE's weakest values: 10 cards

Outcome, chosen first: **next season's VOE value** (coverage, run defense), because that is what today's value is meant to forecast. For backs, I1245's own: next season's EPA a carry. Each column is something other than the value itself. Run defense avoids stops, pass rush and on-field gaps (F1132, F1133).

| Card | Added beside today's value | Result | Planted size, found |
|---|---|---|---|
| COV1 | draft slot | **fail**, +0.1% (-1.3 to +1.4) | 2%, 70% |
| COV2 | snap share | **fail**, -0.2% (-0.5 to +0.1) | 1.5%, 60% |
| COV3 | passes defensed per dropback | can't see | 1.5%, 50% |
| COV4 | how often thrown at | can't see | 2%, 52% |
| COV5 | yards allowed per target | can't see | 1%, 10% |
| RUN1 | draft slot | can't see | 1.5%, 48% |
| RUN2 | share of run snaps | can't see | 1.5%, 22% |
| RUN3 | weight | can't see | 1%, 15% |
| RUN4 | how far downfield his tackles come | can't see | 1%, 12% |
| I1245 | yards after contact (255 backs) | can't see | 1%, 30% |

**Why so blind:** about 1,000 to 1,400 player-seasons, and a value that repeats about 0.3 is mostly noise next season. To see 1% we would need several times the rows. Better tries: a finer outcome (weekly), or two or three seasons of values pooled as "today's".

## Matchups

| Card | Test | Result |
|---|---|---|
| M1 | rush value times the opposing line's | can't see (+0.3% found 50%) |
| M2 | coverage value times the opposing receivers' | can't see (+0.3% found 57%) |

Each sits beside both teams' forecasts and both values on their own ([`matchups.py`](matchups.py)).

**Proposed, not run (I1280):** a play-level version. On each dropback, does pressure rise by more than the two values' sum when a strong rush meets a weak line? About 190,000 dropbacks against 7,400 unit-games. It needs a new card kind with an interaction term, and its own planted check first.

## A bug fixed on the way

Running cards in parallel could lose a line of `results.jsonl` (two writes at once on Windows), and the log is what keeps closed cards closed. One row was lost, the card rerun, and the log now takes a lock.
