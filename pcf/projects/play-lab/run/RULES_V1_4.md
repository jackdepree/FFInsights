# Running plays, version 1.4: rules (committed before any v1.4 code or run)

2026-12-30. Asked for by the strategy session: the long runs come from missing players (8 on offense against 7 to 9
on defense, nobody outside). Version 1.4 is 11 against 11. Everything in `RULES.md` and `RULES_V1_1.md` to
`RULES_V1_3.md` holds unless it is changed here. **Guess** = our number. Plays are built going right and may be
mirrored on screen. x is across from the ball, y is yards past the line.

## Correction to version 1.3
`RESULTS_V1_3.md` says defenders do not go round other men. **That was wrong.** Free defenders already used the
blockers' rule from 0.6 s. The safety stuck because the rule only tries headings up to 80 degrees off his line and
looks 1.8 yd ahead: at a blocking pair every one of them was blocked.

## New men
| Man | Lines up (x, y) | Who | Mark |
|---|---|---|---|
| WL, WR, wide receivers | (-18, -0.5), (18, -0.5) | every play | Guess |
| SL, slot receiver | (-9, -1), away from the tight end | every play | Guess |
| LCB, RCB, corners | (-18, 5), (18, 5) | every play | Guess |
| NB, slot defender | (-9, 4) | box of 6 and 7 | Guess |
| S2, second safety | (-7, 12); the deep safety moves to (7, 12) | box of 6 | Guess |

Top speed for receivers and corners: 10.5 yd/s (**Guess**). The box of 8 keeps its down safety and has no slot
defender.

## Receivers
- They run straight upfield for 0.5 s (the release), then block their man: WL the left corner, WR the right corner,
  SL the slot defender, or the deep safety when the box is 8. **Guess**
- Weakly: 1.0 off their strength (the spread between men is 0.7). A block on the move can miss. Once beaten, they
  do not find a second man. **Guess**

## Corners and the slot defender
- **Read** 0.4 s later than a linebacker; until then they drift back at 1 yd/s. **Guess**
- **Set the edge:** while the back is behind the line and more than 5 yd away, run at 75% of top speed to a point at
  y = 1 that is 3 yd outside him, and never inside x = 7 on their side. **Guess**
- **Then tackle:** flat out to where he will be, aiming 1.5 yd outside him until within 2.5 yd. **Guess**
- Beating a receiver's block works as beating any block. They always see the back.

## Safeties
- Before the handoff as before; with two, each stays 5 yd to his own side of the back.
- After it, run to where the back will be, looking at most 1.5 s ahead (was 3 s), and never past the sideline.
- While he is behind the line, the safety on the back's side stays at 4 yd or deeper, and the other one (if there is
  one) at 8 yd or deeper. **Guess**

## Going round bodies (free defenders, after the handoff)
The same rule as blockers, but looking 3 yd ahead and trying headings up to 120 degrees. Blockers are unchanged.
**Guess**

## Leave alone
Both press speeds (no pick has come from the CEO), the linebackers (G3 stays), the line, the back's choices, the
tackle numbers. The engine is not converted to numba.

## Gate: the same eight lines, run once for each speed, 1,000 plays, **seed 8205**, no fix
G1, G2, G3, G5, G6, G8, G9, G10 with the version 1.1 ranges. Added as reported, not gated: of runs that get 5 yards
deep, the share that go 30 or more; yards by box; plays a second.

## One test: the second look on gap runs
On and off, same plays, same luck, 1,000 plays on seed 99, at both speeds. "Off" is version 1.2: a gap back does not
look again until he is past the line. Run on the committed version 1.3 code (to check the claim that it raised gap
long runs from 10% to 22%) and again on version 1.4.

## Page
Six plays, **seed 8305**, none picked, both speeds as A and B as before, one question added: "Did the corners and
safeties do their job? too soft / right / too good". The view is wider so the receivers show.

## Bets
| Bet | Odds | Middle (80% range) |
|---|---|---|
| I1837: at least one speed passes all eight lines | 5% | 6 of 8 (5 to 7) |
| I1838: switching the second look off takes gap runs of 30+ down 6 points or more (v1.3 code, 4.0 yd/s) | 55% | 7 points (2 to 12) |
| I1839: at 4.0 yd/s, of runs 5 yards deep, under half go 30+ | 70% | 35% (20% to 60%) |
| 30+ runs at most 5% of all plays, at either speed | 20% | 9% (4% to 16%) |
