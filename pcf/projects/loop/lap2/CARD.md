# Scrimmage 2: next game's receiving yards (draft)

**Status:** draft, 2026-12-22. The aim is the CEO's: "I think we should aim our scrimmage at receiving yards and possibly even something from qb-talent." Waiting for their confidence on H298-H300 and a yes or no on Open Score. Nothing here has been tested.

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
| H298 | A QB who avoids sacks gives his receivers more chances | Sacks are in the play-by-play, and sacks per dropback follow the QB (F20) | asked |
| H299 | Some receivers get open through role, scheme and the QB's bias, not by being impressive (Kelce) | Next Gen separation (targeted throws only), depth, slot share, and how often this QB looks his way | asked |
| H300 | Some receivers beat their man and don't get the ball | **Not in the data we have.** ESPN's Open Score rates every route, thrown to or not | asked |

Also: QB lift (I1098), and QB and coach fit (H297, 40%).

## Claude's ideas
I1100-I1105 in [`IDEAS.md`](../../IDEAS.md).

## Already known, so not tried again
- Separation follows the receiver, but with depth held fixed it barely goes with yards a snap (H196).
- A player's target share carries across a QB change almost as well as without one (F490). This leans against the "QB's bias" part of H299.
- Boom-or-bust, weather, named role matchups.

## From the first scrimmage and the hidden test
Every group of columns gets at least one plain try (18). The scorer prints which way a column pushes (17) and refuses blanks (12). A second session reads each try before it's scored (14).
