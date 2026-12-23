# Kickoff: the game simulator (2026-12-23)

**Why now:** the CEO froze the pass map and said to "begin with the next step, whether that's the simulation or something else." The [pass map](../maps/pass/PASS_MAP.md) is its blueprint for passes. No build is agreed; this is step 1 of a kickoff.

## The usual way
Professionals play each game thousands of times on a computer. The simple kind moves the ball by drawing real past plays from the same down, distance and field spot (NFLSimulatoR, an open R package, does this to compare strategies). The fuller kind builds each play in steps: run or pass, who gets the ball, yards, clock, next down, with rates set by the two teams. Adding up the fake games gives the chance of any result, and of results that go together, such as a QB and his receiver both having a big day.

## Analogies
- **A flight simulator.** It is good when a pilot can't tell it from flying. Where it feels wrong shows what its builders didn't understand.
- **A city traffic model.** No single car is forecast well, but the jams appear in the right places, because the cars react to each other.

## The data menu
| What | Where | Years | Known before kickoff? |
|---|---|---|---|
| Every play: down, distance, spot, score, clock, result, players named | play-by-play | 1999 on | Past games |
| Drives: start, plays, result, chance of a touchdown | our `drive` tables | 1999 on | Past games |
| Formation, personnel, coverage, rushers, pressure, time to throw | participation | 2016 on | After the season only |
| Read thrown, play action, screens, motion, blitzers, drops, contested balls | FTN charting | 2022 on | Past games |
| Who was on the field | our `player_play` table | 2016 on | After the season only |
| Snaps, injuries, depth charts, rosters | nflverse | vary | Mostly yes |
| Spread, total, weather, roof, rest | game tables | 1999 on, gaps early | Yes |
| **Our experts' forecasts:** team strength, targets and carries, pace, weather, touchdowns, fourth-down habits, pressure | their saved histories | mostly 2016 on | Yes |

**What free data can't show:** blocking and coverage assignments, routes, checks at the line, the open man not thrown to, and why a coach made a call.

## What we've already tried
| Tried | Result |
|---|---|
| Replaying a team's last eight games, 1,000 times | Its ranges held about as well as a simple curve on Elo, and its own middle was 5.7% worse (F401, game-replay) |
| Giving each game its own spread | No better than one spread for every game (F400) |
| Coaches' own fourth-down habits in the replay | No gain (F404) |
| Simulated stat lines for players | Ranges too narrow: 68% where 80% was wanted (outcome-distributions) |
| Forecasting a pass step by step from before the snap | No better than one step (F29) |
| The market's own range | Beats ours by 2% to 4% (F406) |

`outcome-distributions` (brief agreed, not built) already covers single players' ranges and stacking. The simulator shouldn't redo it.

## Next
The CEO's hunches, word for word, then the options and a draft brief. Nothing is tested before that.

## CEO hunches
*(waiting)*

## Sources
- NFLSimulatoR: https://arxiv.org/pdf/2102.01846.pdf
