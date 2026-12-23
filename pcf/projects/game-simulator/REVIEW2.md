# Review of the simulator's round two (the strategy chat, 2026-12-23)

Reviews `EXPLORATION2.md` on branch `claude/game-simulator-1c3e37` (4563a5f3, not merged).

## What holds
- **Clear misses fell from 25 of 40 to 11 or 12** on 2019-2024 (23 to 6 on 2012-2018, where the fixes were chosen). Recounted here from the saved games with fresh luck units: 12 and 6. A few measures sit right on the line, so 11 against 12 is a coin flip.
- Three fixes kept: late plays by the exact clock, recent seasons counting more, offense and defense ratings (these move total points, not the margin).
- One check passes in full: the late game. Comebacks have no clear miss, but no check can yet see a planted good or bad day.
- Rules were committed before the runs, the code before the second look, and ratings use earlier weeks only.

## What was wrong
The note's 2012-2018 halftime table showed the version with the pull-back switched on. The kept simulator's fake games give back nothing there (-0.001 against real -0.099). The session was asked to correct it.

## What still gives it away (2019-2024, real against fake)
Margins 11.2 against 12.2; 17+ wins 25.8% against 29.9%; 7-point wins 8.1% against 5.8%; drives a little short, with more punts.

## A likely cause: leaders get their strength twice
The simulator copies plays from real teams in the same spot. **Real teams that are ahead are better teams.** Average pregame edge of the side with the ball, second half, 2006-2024 plays:

| Score | Pregame edge |
|---|---|
| Down 17+ | -3.4 points |
| Down 9 to 16 | -1.8 |
| Up 9 to 16 | +2.4 |
| Up 17+ | +4.0 |

So a fake team that gets ahead borrows good teams' plays, whoever it is, and the team tilt adds its own strength on top. That would widen margins, and hide the give-back after halftime. The direction fits both misses; **the size isn't tested** (I1136). It also means "the same calls work worse for the leader" may partly describe the simulator, so it isn't logged as a finding.

## Verdicts
I1134 held, barely. I1135 unclear: the test can't tell offense from defense. I1131 real and large (F1017). I1124 and I1129 are already in the copied plays.
