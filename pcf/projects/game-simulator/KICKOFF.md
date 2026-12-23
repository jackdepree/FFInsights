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

## Ideas the CEO pasted (2026-12-23)
A list written as advice to Claude, on what plain simulators miss. It isn't in the CEO's own words, so each point is an idea (`IDEAS.md`) until the CEO takes it up as a hunch.

| Point | Idea | What we already know | Claude's odds |
|---|---|---|---|
| Down 10 late: more completions, fewer big plays | I1124 | Trailing teams call wider-spread plays (F408), which leans against "fewer big plays". The tilt is the same for every team (F410) | 35% |
| No-huddle narrows the menu | I1125 | Not looked at | 70% offense, 45% defense |
| Fourth-down choices bend with score and clock | none needed | True, and a simulator must have it. A coach's own habit on top added nothing (F404) | a part, not a bet |
| A sack changes the next few dropbacks | I1126 | No momentum after big turnovers (H160); no faster throws after roughing calls (H184) | 15% |
| Blocking tires late | I1127 | Long drives raise rotation and injuries, not later play (F88) | 20% |
| Runs set up play action | I1128 | Play action helps by about 2.6 points of completion (F389); whether runs set it up, not looked at | 15% |
| Interceptions jump when trailing late | I1129 | Not looked at | 75% |
| False starts bunch on the road late | I1130 | False starts mostly aren't the crew's (F580) | 55%, bunching 25% |
| Backed up inside the 5 | I1131 | Not looked at | 80% |

**Pattern in our own record:** what the *situation* does to a play has held up; what the *last play* does to the next one hasn't.

## The goal (the CEO, 2026-12-23)
**Realistic games**, ahead of players' big days.

**How we'd judge "realistic" (Claude's draft, not agreed).** Simulate seasons the simulator wasn't built on, and compare with the real games:

| Check | Question |
|---|---|
| Scores | Do totals, margins and common finals (3, 7) come up as often? |
| Comebacks | From each deficit and time left, do teams come back as often? |
| Drives | Do they end in touchdowns, field goals, punts and turnovers as often, with the same number of plays and minutes? |
| Big plays and turnovers | Do they arrive as often, and bunch as much within a game? |
| Late game | Do leading and trailing teams run, pass and use the clock as real ones do? |

A real season differs from the next by luck, so the yardstick is how far one real season sits from another. The simulator passes a check when it sits no further away than that.

## A way in (Claude's suggestion, for the CEO to change)
Build the plainest simulator, with no memory from play to play, and compare its games with real ones: how often teams come back, how scores bunch, how turnovers and big plays arrive. **Each idea above gets in only if it fixes a mistake we can see.** The case against: a realistic game may still forecast no better, as the replay didn't.

## CEO hunches
- **H324:** blowouts are mostly one much better team, not a few plays that snowballed. "Better that day", not all season. Waits for the CEO's confidence. If it holds, the simulator needs a team's good or bad day that lasts the whole game.

*(more to come)*

## Sources
- NFLSimulatoR: https://arxiv.org/pdf/2102.01846.pdf
