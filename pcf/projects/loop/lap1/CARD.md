# Lap 1: beat the closing line on player props

**Written 2026-12-22, before any idea is tried.** The loop's rules: [`../README.md`](../README.md).

## The aim
The CEO: "I think we should focus on weekly betting first ... the most verifiable proofs and ideas and findings."

**Why props, and not spreads or totals** (Claude's technical call): thirteen tests of game lines found almost nothing ([market's exploration](https://github.com/jackdepree/FFInsights/blob/pcf/market/pcf/projects/market/EXPLORATION.md), branch `pcf/market`, parked), and WAR, VOE and coaches add nothing beside the spread (F740, F585, F722). `VISION.md` names props as the realistic edge. They also give the most proof: dozens of results a game instead of two.

## The target
Four lines: passing yards, rushing yards, receiving yards, receptions. For each line, **the chance the player goes over the closing line.** The opponent is the line itself, with each stat's usual over rate.

| | Real lines | Overs win |
|---|---|---|
| 2024, weeks 1-18 | 5,645 | 48.6% |
| 2025, weeks 1-13 | 5,563 | 46.3% |

(The scorer's count, 2026-12-22. It replaces [`first_count.txt`](first_count.txt), which lost 2025's receptions and players who played without a catch or carry.)

**Trap found while counting.** ESPN's file mixes the real line with alternates (Harrison at 9.5 yards and at 149.5). The real one is listed more than once, for the over and the under. The median of all rows made overs win 32-45%, so "bet every under" looked like a goldmine and was only bad data.

## Seasons
| Stage | Games |
|---|---|
| Search | 2024, walked week by week |
| Second gate, for at most five tries | 2025, weeks 1-13 |
| Exam, once, by Opus | 2026: the props vault (VALIDATION §1), from our own timed lines, with real prices where we have them |

Nobody reads a 2026 result before the exam.

## Pass rule
- **Search → gate:** log loss better than the opponent's, and more than 15 of 19 shuffled copies beaten.
- **Gate → frozen (two at most):** a gain above zero on 2025 and all 19 copies beaten. **Changed 2026-12-22, before any try:** the first rule also asked for a 90% interval above zero, and it caught a real 4-point edge only 43% of the time. This one catches it 85% of the time and lets 2% of random columns through (`scorer/proof/gate_rules.txt`). The exam stays strict.
- **Exam:** the gain on 2026 has a 95% interval above zero (two finalists share the 90%). **Second reading:** the win rate on the quarter of lines it likes most, against the 52.4% needed at usual prices.
- **A lead, not a win:** a gain above zero on 2026 with all 19 copies beaten, but an interval that includes zero. It's followed on new games and never called held.
- **Always beside the opponent's own quarter.** Unders on receptions already win 51.5% (2024) and 53.0% (2025) with no idea at all, so 54% on a try's favourite lines may be mostly that.
- The rules are fixed from here.

**What this can and can't see.** The exam has about as many lines as the gate, so it can confirm only a big edge, about 5 points of win rate or more. A real 2-to-3-point edge would most likely show as a lead.

## Odds (Claude, before any try)
- A finalist passes 2025: 40%. **One holds on 2026: 10%** (first written as 20%, lowered 2026-12-22 when the power check came in, before any try). A lead or better: 25%. Beats 52.4% with its interval clear: 5%.
- Gain in log loss of the best finalist on 2026: middle +0.05%, 80% between -0.15% and +0.4%.

## The CEO's beliefs, tried first
Word for word in `HUNCHES.md` (H291-H296). **H291 (40%), H292 (45%), H293 (35%) and H294 (25%) are ready. H295 and H296 aren't tested until the CEO's confidence is in: eight tries are kept for them.** The CEO on them: "really nuanced and mostly intuition and probably originate from my own bias."

| Hunch | In props terms (Claude's translations) | What we already know |
|---|---|---|
| H291: a QB depends on his teammates and can lift them | (a) A receiver's or back's line is off when his QB changes. (b) A QB's passing line is off when his best targets are out or back. (c) A better QB, over his receivers' history, pushes their overs. (d) The CEO, 2026-12-22: such QBs "spread the ball around" and use new players well, so score each QB on earlier seasons only: how far teammates beat their own record with other QBs, how evenly he spreads targets, how his new receivers do against their record. Then his receivers' overs, new ones apart. Stafford, Rodgers and Mahomes are named after the fact, so the measure decides, not the names | A starter's absence costs 3.1 points (F633); the spread prices most of it (F185, F869). Nobody has checked the props |
| H292: calls are made to counter, avoid or exploit the defense | (a) What this defense gives up by position and depth, against the line. (b) Teams steer toward a weakness: a run-weak defense raises the back's carries. (c) The answer to a star: extra attention moves targets to teammates: **everyone else** gains, not one man. (d) A weak spot gets targeted, then the defense answers: production a defense gave up to a position lately, against what it gave up before that; the CEO expects the first to fade | Matchup terms failed on our own forecasts (F588, F674, F896). Defenses do answer a good tight end (F859) |
| H293: offense is planning, rules and execution; defense is reaction, athleticism and recovery | (a) The offense's numbers repeat more than the defense's, so a line cut because of a "great defense" is cut too far. (b) Combine numbers say more about defenders than about offensive players | Pressure is mostly the offense's (F313). Combine numbers barely predict a rookie's role (F688) |
| H294: with a backup QB, the quick-catch receiver gains most | The receiver with the shortest targets, most yards after the catch and highest catch rate, when the expected QB isn't the usual one. The CEO, 2026-12-22: "I meant when a backup quarterback comes in", so the star-out reading isn't tried | 50 to 60 QB changes a season: only a large effect can show |
| H295 (**waits**): bettors are slowest on an uncertain injury | Questionable against Out, his own tag and his teammates' | The close may come after the news |
| H296 (**waits**): the QB decides who takes over from a quiet star | The same QB, the same kind of teammate, one star-less game to the next | Few such games per QB |

**Plain twins** (Claude's ideas, homed here): I1092-I1097 in `IDEAS.md`.

## Then the search's own ideas
Starting points: our shipped targets and carries forecast against the line; the line's own move from open to close (the spread drifts on after moving: +0.52 points a point); teammates ruled out; the team total and spread beside the player's line; two lines of one player that disagree (receptions against yards).

**Seen while checking the scorer (2026-12-22), so not a blind test:** when a line moves up, the over at the *opening* number won 62% in 2024 and 58% over 2024-2025; at the close, 48% and 47%. When it moves down, the over at the open won 38% and 39%, and at the close, 51% and 49%. The move is mostly right, and the close leaves little of it. The money is in knowing the move early, but ESPN's history doesn't say when the opener was posted.

## Closed: don't try
Turnover luck, popularity, last week's blowout (H199-H201). Named role-against-role matchups (F674). Boom-or-bust labels (axiom 12). Weather on players' yards beyond wind and rain on totals.

## The case against
Thousands of people price these lines, and a book moves them within minutes. We have one book, no historical prices, and no time stamp on the open. Thirty-one weeks of history is thin, and a player's lines move together, so 9,300 lines are worth far fewer independent bets.
