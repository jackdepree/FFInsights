# Scrimmage 2: next game's receiving yards 

**Status: done 2026-12-23, [`LEARN.md`](LEARN.md).** Card written 2026-12-22, before any try. The aim is the CEO's: "I think we should aim our scrimmage at receiving yards and possibly even something from qb-talent." Their confidences are in (H298-H303). The scorer comes next, then the search. Nothing here has been tested.

## The target
A receiver's yards in his next game (wide receivers, tight ends, backs). **The opponent is our own best forecast**: the yardstick's receiving forecast with participation and the shipped volume beside it (F347). Then whatever survives meets the betting line.

**Why our forecast first:** thousands of player-games a season instead of one season of lines, so smaller gains can be seen.

| Stage | Data |
|---|---|
| Search | 2019-2022 |
| Gate | 2023-2024 |
| Against the line | 2024 and 2025 weeks 1-13. Used in scrimmage 1, so a clue and not proof |
| Exam | 2026, once, both the yards and the line (`docs/VALIDATION.md` §1) |

The size of gain each stage can see is measured before any try.

## The CEO's beliefs (first on the list)
| | Claim | What we can see | Confidence |
|---|---|---|---|
| H298 | A QB who avoids sacks gives his receivers more chances | Sacks are in the play-by-play, and sacks per dropback follow the QB (F20) | 50% |
| H299 | Some receivers get open through role, scheme and the QB's bias, not by being impressive (Kelce) | Next Gen separation (targeted throws only), depth, slot share, and how often this QB looks his way | 30% |
| H300 | Some receivers beat their man and don't get the ball | **Not in the data we have.** Stand-in: separation against targets a pass snap. Their names (Garrett Wilson, Waddle, DeVonta Smith, Jeudy, McLaurin) are a check on the measure, never the test | 25% |
| H301 | When defenders play close, the QB goes deep for a huge gain | Cushion by game, throw depth, 40+ yard catches | 20% |
| H302 | Yards expected from separation, with the gap to his real yards, cut our error | Separation, cushion, depth, yards | 20% |
| H303 | A receiver who lost snaps but kept his efficiency or target share wins them back | Snap shares, targets, yards | 10% |

Also: QB lift (I1098), and QB and coach fit (H297, 40%).

## Claude's ideas
**Open Score is out.** ESPN's terms bar automated copying and any AI use, and its robots file turns away scripts. The CEO allowed it only "if terms allow it".

I1100-I1107 in [`IDEAS.md`](../../IDEAS.md).

## Already known, so not tried again
- Separation follows the receiver, but with depth held fixed it barely goes with yards a snap (H196).
- A player's target share carries across a QB change almost as well as without one (F490). This leans against the "QB's bias" part of H299.
- Boom-or-bust, weather, named role matchups.

## From the first scrimmage and the hidden test
Every group of columns gets at least one plain try (18). The scorer prints which way a column pushes (17) and refuses blanks (12). A second session reads each try before it's scored (14).

## Pass rule
- **Scored on** the range score (VALIDATION §3), beside the opponent refit without the new column. The readable number is yards of typical miss.
- **Search to gate:** a gain above zero, more than 15 of 19 shuffled copies beaten, and the direction written beforehand.
- **Gate:** a gain above zero, all 19 copies beaten, the same direction, each season shown. At most five tries go.
- **Then the line,** for whatever passes: does the improved forecast say anything the closing receiving-yards line doesn't?
- **Budget:** 40 scored tries. One claim, one try; a second form only if the first passed.
- **Real, apart from pays:** each belief also gets one football check on 2016-2022, with an interval, shuffled copies and a planted effect.

## What the scorer can see (measured on made-up columns, before any try)
- Search: about 0.3 to 0.45 yards per standard deviation of a column. Gate: about 0.5 yards, or +0.09% of the range score. The shipped volume forecast is worth +1.36%.
- Random columns pass the search 9% of the time and the gate 4%.
- The line check needs about 2 yards, so it can only be a clue.
- Checked by the strategy chat 2026-12-22: code, proofs and separation's coverage. Not explained: why a random column gains a hair (+0.008%) at the gate. The copies gain it too, so the pass rule holds.

## Odds (Claude, before any try)
- At least one try passes the gate: 60%. At least one passes and still holds in 2026: 25%.
- Best gate gain: middle +0.12%, 80% between +0.02% and +0.4%.
- One of the CEO's six passes the gate: 20%.
- Anything adds to the line: 7%.
