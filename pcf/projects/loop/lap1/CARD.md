# Lap 1: beat the closing line on player props

**Written 2026-12-22, before any idea is tried.** The loop's rules: [`../README.md`](../README.md).

## The aim
The CEO: "I think we should focus on weekly betting first ... the most verifiable proofs and ideas and findings."

**Why props, and not spreads or totals** (Claude's technical call): thirteen tests of game lines found almost nothing ([market's exploration](https://github.com/jackdepree/FFInsights/blob/pcf/market/pcf/projects/market/EXPLORATION.md), branch `pcf/market`, parked), and WAR, VOE and coaches add nothing beside the spread (F740, F585, F722). `VISION.md` names props as the realistic edge. They also give the most proof: dozens of results a game instead of two.

## The target
Four lines: passing yards, rushing yards, receiving yards, receptions. For each line, **the chance the player goes over the closing line.** The opponent is the line itself, with each stat's usual over rate.

| | Real lines | Overs win |
|---|---|---|
| 2024, weeks 1-18 | 5,566 | 49.3% |
| 2025, weeks 1-13 | 3,750 | 47.5% |

([`first_count.txt`](first_count.txt). 2025 receptions are thin: 392 lines.)

**Trap found while counting.** ESPN's file mixes the real line with alternates (Harrison at 9.5 yards and at 149.5). The real one is listed twice, for the over and the under. The median of all rows made overs win 32-45%, so "bet every under" looked like a goldmine and was only bad data.

## Seasons
| Stage | Games |
|---|---|
| Search | 2024, walked week by week |
| Second gate, for at most five tries | 2025, weeks 1-13 |
| Exam, once, by Opus | 2026: the props vault (VALIDATION §1), from our own timed lines, with real prices where we have them |

Nobody reads a 2026 result before the exam.

## Pass rule
- **Search → gate:** log loss better than the opponent's, and more than 15 of 19 shuffled copies beaten.
- **Gate → frozen (two at most):** the gain on 2025 has a 90% interval above zero, all 19 copies beaten.
- **Exam:** the gain on 2026 has a 95% interval above zero (two finalists share the 90%). **Second reading:** the win rate on the quarter of lines it likes most, against the 52.4% needed at usual prices.
- The scorer's power check may change these before the first try, never after.

## Odds (Claude, before any try)
- A finalist passes 2025: 40%. **One holds on 2026: 20%.** Beats 52.4% with its interval clear: 7%.
- Gain in log loss of the best finalist on 2026: middle +0.05%, 80% between -0.15% and +0.4%.

## The CEO's beliefs, tried first
Word for word in `HUNCHES.md` (H291-H293). **Not tested until the CEO's confidences are in.** The CEO on them: "really nuanced and mostly intuition and probably originate from my own bias."

| Hunch | In props terms (Claude's translations) | What we already know |
|---|---|---|
| H291: a QB depends on his teammates and can lift them | (a) A receiver's or back's line is off when his QB changes. (b) A QB's passing line is off when his best targets are out or back. (c) A better QB, over his receivers' history, pushes their overs | A starter's absence costs 3.1 points (F633); the spread prices most of it (F185, F869). Nobody has checked the props |
| H292: calls are made to counter, avoid or exploit the defense | (a) What this defense gives up by position and depth, against the line. (b) Teams steer toward a weakness: a run-weak defense raises the back's carries. (c) The answer to a star: extra attention moves targets to teammates | Matchup terms failed on our own forecasts (F588, F674, F896). Defenses do answer a good tight end (F859) |
| H293: offense is planning, rules and execution; defense is reaction, athleticism and recovery | (a) The offense's numbers repeat more than the defense's, so a line cut because of a "great defense" is cut too far. (b) Combine numbers say more about defenders than about offensive players | Pressure is mostly the offense's (F313). Combine numbers barely predict a rookie's role (F688) |

**Plain twins** (Claude's ideas, homed here): I1092, I1093, I1094 in `IDEAS.md`.

## Then the search's own ideas
Starting points: our shipped targets and carries forecast against the line; the line's own move from open to close (the spread drifts on after moving: +0.52 points a point); teammates ruled out; the team total and spread beside the player's line; two lines of one player that disagree (receptions against yards).

## Closed: don't try
Turnover luck, popularity, last week's blowout (H199-H201). Named role-against-role matchups (F674). Boom-or-bust labels (axiom 12). Weather on players' yards beyond wind and rain on totals.

## The case against
Thousands of people price these lines, and a book moves them within minutes. We have one book, no historical prices, and no time stamp on the open. Thirty-one weeks of history is thin, and a player's lines move together, so 9,300 lines are worth far fewer independent bets.
