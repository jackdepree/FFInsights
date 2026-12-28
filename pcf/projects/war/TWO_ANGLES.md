# VOE and WAR: two angles on one question (the CEO, 2026-12-28)

"I want them to be distinct, but both aimed at the same thing ... I want their measures and their calculations and their assumptions to be slightly different so that they're coming at the same problem from a different angle."

**The rule from here:** differences between them must be **chosen, written down and useful**. An accidental difference, or a play paid wrongly inside one model, still gets fixed. This replaces "one system" in [`autopilot/PLAN.md`](../autopilot/PLAN.md).

## The same
Both ask how good a player is, use the same free plays, pull small samples toward average, and can be read in points.

## Different

| | VOE | WAR |
|---|---|---|
| Question | Did he do his job better than expected in that spot? | What would the team lose with a replacement? |
| Measures | His job's own events: completions, yards after the catch, hits, stops | All the points on his plays |
| Situation | Adjusted for down, distance, field, clock, score | Mostly not adjusted |
| Compared with | The average at his position | A replacement (the 25th percentile) |
| Natural test | Does the skill repeat and travel? | What happens when he is out, and in the unit's next game? |

## How alike they are
[`two_angles.py`](two_angles.py): the two rankings within a position and season, 300+ plays, 2017-2024 (1 = same order, 0 = unrelated).

QB 0.90, WR 0.88, TE 0.83, RB 0.75 (corrected 2026-12-28 from 0.87, 0.79, 0.72 and 0.72, which used the board's VOE column, inflated for veterans); DL 0.24, LB 0.21, DB 0.12. **No number for the offensive line:** VOE rates no linemen (corrected 2026-12-28; an earlier version said OL 0.04, a comparison with blanks).

On offense they mostly agree. On defense they barely do: either two useful views or two noisy ones. This can't say which.

## They aren't independent yet
WAR's weekly forecast reads VOE's values as an input. **Corrected 2026-12-28:** an earlier version said leaving them out changes nothing (-0.03%, F1170). That was measured before WAR learned about the opponent. Now the offense loses nothing, but the defense forecast is 0.48% worse (0.17 to 0.80), nearly all of it from 2021: [`REVIEW_SPLIT_AND_DATA.md`](REVIEW_SPLIT_AND_DATA.md). **The CEO, 2026-12-28: "I think we can separate them, and I think it's a good idea"** (I1593).

## Using both
1. **Agreement as confidence (I1548):** trust a rating more when both say it.
2. **Disagreement as a clue:** the biggest gaps are a list to study (teammates? scheme? noise?).
3. **One judge:** the on/off test (I1547) scores both.
- **Not a blend:** averages and learned mixes gained nothing (F1170).

# More data: what can and can't be filled in

- **A filled-in number is a guess from what we already have.** It can steady a noisy number or replace a missing input. It can't add new games, players or absences, and those are what narrow a range.
- **Tried:** lineups filled in for 2013-2015 got most spots right, yet valued players no better than snap counts alone (0.88 against 0.87 agreement with the truth; H325, I1201).
- **Real older plays help:** 1999-2015 cut one range by 47% (I1540). Going from 9 seasons to 26 narrows a range by about 40% by plain counting; the real cut depends on the question. It only works for questions that need no lineup.
- **Outside downloads** work the way the CEO describes, if they hold real observations we lack and overlap our seasons, so we can check them. None found free for before 2016. The Kaggle 2004-2019 set was reopened today: its snap counts start in 2014 (by game number), so it adds nothing.
- **Best order:** reopen the "couldn't tell" pile with 1999-2015; then filled-in pressure for 2006-2015 (I1549); then college data (approved source), which adds real players and moves.

# Next: learn from the disagreements (the CEO, 2026-12-28)

"War might say that they're positive and VOE might say they're negative. Let's do a deep dive into their disagreements and why these players happen to disagree, and maybe not how we can reconcile the difference, but how can we learn and improve the models based on these differences. I think that would be a good spot for autopilot to go next."

Why they split (I1594), who turns out right (I1595), and what each model should learn, without pulling them together.
