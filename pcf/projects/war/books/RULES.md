# Balancing the books of VOE and WAR: the rules (I1546)

Written 2026-12-28, before any count of this project. It is accounting. No forecast is made or tested here, and no mend counts as better because a board looks nicer.

**Seen before writing:** the code of both experts, decisions 0100, 0114, 0118, 0130 and 0140, the saved runs' column names, the top rows of `board_2024_v4.csv`, a count of play types in WAR's play table, and the debate's counts of dropped targets and runs (13,067 and 1,792).

## What is read
- Regular season, 2021-2024. The 2024 board for player movements.
- WAR version 7 (player values) and version 6's weekly units; VOE job values version 3.
- Only data already on disk. 2025 is not read.

## "Balanced"
On every play:
1. **Shares add to one.** The offense's credit shares add to 1 of the play's points. The defense's add to 1 of the same points with the sign flipped.
2. **One price.** VOE and WAR value the same play with the same number.
3. **One rule** for the baseline (replacement) and for which plays count.

A share the code deliberately leaves with the team, the line or luck counts as paid **if the code states who gets it**. "Nobody yet" is not a payee.

## Credit and regression
- **Credit share:** this man is paid for this play (`w` times the play's number).
- **Regression estimate:** plus-minus over all plays (WAR's linemen and defenders). It does not pay play by play. For each, we say whether the same play also reaches a man through a credit share, and what it adds to the totals on the board. It is not counted in "paid once / twice / nobody".

## Play types
From the raw play-by-play, one type per play, the first that fits: two-point try; penalty with no play; kneel; spike; aborted snap; scramble; sack; interception; throwaway (a pass with no targeted man); completed or incomplete target to a back, a receiver (WR), a tight end, or anyone else; designed quarterback run; back run; receiver run; other run. A **fumble** is counted as a flag across these types. Special teams plays are out of scope.

## Paid once, more than once, nobody
For each play and side, add the credit shares: **once** (1), **more than once** (over 1), **in part** (between 0 and 1), **nobody** (0). Defense in VOE is paid by named events (sack, hit, tackle for loss, pass broken up), not by the play's points, so it is reported as events per play: none, one, or several for the same side.

## The two things counted
- **Player values:** WAR's history (`season_points`, `forward_points`), the shipped board (`war_season`, `war_forward`) and VOE's job values.
- **Weekly forecast:** the ratings the units are built from. A regression takes them, so "paid twice" there is a description of its inputs, not an error in a ledger.

## The check
The ledger must rebuild the shipped tables. A mismatch means the map is wrong, and it is fixed before any count is read.

## Mends and the reading of I1546
A mend is a stated convention applied in a scratch copy only. Where it needs a football judgment, two or three options are shown side by side.

**The reading** applies all mends together, and for each judgment call takes the option **closest to what the code does today**: the one that keeps the most of today's numbers and terms. Fixed now:

| Judgment | The reading takes | Because |
|---|---|---|
| Price of a play on WAR's board | raw EPA | it is what the board uses today |
| Split of a targeted pass | half each | `split.py` and `BACK_TARGET_SHARE` |
| A quarterback's own run | he keeps half; the other half is a stated team share | the season board gives him half today |
| A run by anyone who is not a back or quarterback | the runner, whole | "rushes stay the runner's" (`split.py`) |
| Aborted snap | stated team share | `split.py` already leaves them out for quarterbacks |
| Linemen's plus-minus | stays, labelled a separate estimate | no convention turns a regression into a share |
| Rushers' hits bonus on top of plus-minus | dropped | the same sack is already in the plus-minus; the smallest change that pays it once |
| Replacement for shared credit | charged per share of a touch | what the saved history does |

**I1546 is scored on the 2024 board's `war_season`** (what happened), all positions: of today's top 50, how many move 10 or more places. The claim: mending moves at least 5. Claude's odds, written in `IDEAS.md` before this: 70%, 9 players (80% 2 to 20). `war_forward` and VOE's own ranking are reported beside it and do not change the score.

## The flags
Each flagged player on the 2024 board is put in one bin, by the first step that clears the flag: VOE has no value at his position; mending the breaks; putting both numbers on one definition. A flag that survives is a difference in the evidence about the player.
