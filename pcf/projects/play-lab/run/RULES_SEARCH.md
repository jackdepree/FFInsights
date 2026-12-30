# Running lab: the settings search, rules and odds (written before any run, 2026-12-30)

The movement rules are frozen at 2.2 ([`RULES_V2_2.md`](RULES_V2_2.md)). Only the sizes of guesses move.

## The 12 settings, each drawn evenly from its range
| Setting | Lab now | Range | What it is |
|---|---|---|---|
| `BEAT_RATE` | 0.09 | 0.03 to 0.20 | chance a second a lineman defender beats an even block |
| `LB_BEAT` | 0.35 | 0.10 to 0.80 | the same for a linebacker |
| `OFF_RATE` | 1.5 | 0.3 to 3.0 | the same once the back is near |
| `MIN_HOLD` | 0.8 s | 0.5 to 1.4 | contact before a block can be beaten |
| `PUSH` | 0.8 yd/s | 0.4 to 1.2 | how fast an even block moves upfield |
| `SPREAD` | 0.7 | 0.3 to 1.2 | spread of a man's strength from play to play |
| `TACKLE_P` | 0.28 | 0.18 to 0.60 | chance a free man's try brings the back down |
| `LUNGE_P` | 0.35 | 0.15 to 0.60 | the same for a lunge |
| `FALL` | 0.6 yd | 0.2 to 1.2 | how far the back falls forward at full speed |
| `NOISE` | 0.35 yd | 0.10 to 1.00 | the back's error in judging a lane |
| `REACT` | 0.25 s | 0.10 to 0.50 | delay after a blind linebacker sees the back |
| `WAIT` | 0.25 s | 0.10 to 0.60 | how long the spare man stands after the handoff |

Not searched: anything measured (top speeds, box shares, real gains) or given by the CEO (press speed, the free
safety's distances).

## Fit
Seven targets (REAL_RUNS.md, 2021-2024): stuffed share and median yards in boxes of 6, 7 and 8, and 5+ overall
(weighted 45 / 40 / 15). Score = root mean square of the misses, each divided by its unit: stuffed 2.5 points,
median 1 yard, 5+ 3 points. 0 is exact.

**Held out** until the kept set is fixed: who makes short tackles, and the slope of mean yards across box counts
(real: about -0.30 yd for each extra man). The 2025 Weeks 1-16 table stays unopened.

## Steps
1. **Screen:** 300 settings (the first is the lab now), 200 plays a box, seed 8501, same luck for all.
2. **Plant first:** setting number 7 of the 300 is the pretend truth; its seven numbers are made on seed 8502 with
   1,000 plays a box. The screen is scored against them, the best 30 are re-run with 700 a box on seed 8503, and
   **the test passes if number 7 is kept.** If it is not, stop.
3. **Real targets:** the best 40 of the screen are re-run with 1,000 a box on seed 8503.
4. **Kept:** every re-run setting scoring within **0.25** of the best one; at most 30. Fewer than 10 is reported as
   such, not widened.
5. **Finds nothing:** if the best setting does not beat the lab now (on seed 8503) by 0.10, stop.
6. Box of 6: if every kept setting has stuffed runs above 19.5%, it needs a rule; go on.

## Bets
| Bet | Odds |
|---|---|
| The planted setting is kept | 80% |
| Best score beats the lab now by 0.10 or more | 90% |
| Settings kept | 15 (5 to 30) |
| Some kept setting has box-of-6 stuffed at 19.5% or less | 75% |
| Held out: most kept settings pass 3 of 4 tackler lines, safeties failing | 80% |
| Held out: most kept settings have a slope between -0.6 and 0 yd a man | 60% |
