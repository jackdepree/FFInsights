# Running lab: the swap tool and experiment A, rules and odds (written before they run, 2026-12-30)

**Every number here will be an answer about the lab, not about football.**

## Swap tool (`swap.py`)
Replays one play with the same dice, changing only: the strength added to named men, the back's kind (smart, called,
random) or the box. Every man's dice are drawn by name before the play, so a change can't reshuffle another man's.
Tests: adding nothing gives a zero difference on every play; adding strength changes that one number in the dice and
no other; strength added to a man who is not on the field changes no play.

## Experiment A: what moves a run's yards most?
2,000 plays (seed 8600), both run types, on every kept setting and the lab now. Boxes weighted 45 / 40 / 15.

| Step | Measured as |
|---|---|
| Line, one spread | all five linemen up one `SPREAD`, against down one, halved |
| Line, one team spread | the same with `SPREAD / sqrt(5)`: how far a five-man average moves if men are independent |
| Back's lane | smart back minus called back (also shown: smart minus random) |
| One man in the box | the same plays with one man fewer minus with him: 6 against 7 and 7 against 8, weighted 45 : 40 |

Outcomes: mean yards, and success, which here means a gain of 4 or more (the lab has no downs). Reported: the lab
now, the median and range over kept settings, and every pair of steps whose order flips between settings.

**Limit:** past 5 yards the gain is drawn from real runs, the same for every back and line. So the lab credits the
back only with getting to 5; his speed, tackle-breaking and vision downfield are not in any number here.

## Bets
| Bet | Odds |
|---|---|
| The line at one spread is the biggest of line, lane and box in yards, in most kept settings | 75% |
| The back's lane beats one box man in yards, in most kept settings | 55% |
| One box man costs 0.1 to 0.6 yd in most kept settings (real slope about 0.3) | 60% |
| At least one pair of steps flips order between kept settings | 70% |
