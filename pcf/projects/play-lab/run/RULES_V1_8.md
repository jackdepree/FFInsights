# Running plays, version 1.8: rules (committed before any v1.8 gate code or run)

2026-12-30. Asked for by the strategy session: the open field. Everything in `RULES.md` and `RULES_V1_1.md` to
`RULES_V1_7.md` holds unless it is changed here. The trace behind both changes is [`TRACE_V1_8.md`](TRACE_V1_8.md).
No variant of either rule was tried before this was committed.

## Changes, each with its own switch
| # | Rule | Value | Mark |
|---|---|---|---|
| 1 | The deep safety is the last line (`LAST_LINE`) | while the back is behind the line, a deep safety aims **no shallower than 10 yd** (was 4 for the near one, 8 for the far one). Once the back crosses, he goes to meet him, as now | **guess** |
| 2 | A man comes off his block to the ball (`COME_OFF`) | once the back is past the line and within **5 yd** of a held defender, that defender beats the block at **1.5 a second** for an even block (was 0.09, or 0.35 for a linebacker), and the 0.8 s minimum hold still applies | **guess** |

Rule 1 goes the other way from "safeties fill sooner", which was offered as a candidate: the trace says they arrive
too early, not too late. Pursuit angles (12%) and stopping (1%) are too small to change. Tackle chances are not
touched. The extra man's 0.25 s wait and the shading switch stay as in 1.7.

## Gate: one run, **seed 8209**, no fix
The 15 lines of 1.7, plus:

| Line | Real | Pass |
|---|---|---|
| After reaching 5 yd, down within 5 more | 69% | 59 to 79% |
| After reaching 10 yd, down within 5 more | 55% | 43 to 67% |

17 lines. Aimed at, so passing them is not proof. If 30+ comes under **4%**, the page is offered for grading.

## Then: each switch off, one at a time
Same 3,000 plays, same luck; both off is 1.7. Also reported: who tackles by gain, beside the real table.

## Page
Six plays, **seed 8309**, none picked, the same buttons.

## Bets
| Bet | Odds | Middle (80% range) |
|---|---|---|
| Lines passed, of 17 | | 11 (9 to 13) |
| I1853: 30+ under 4% | 15% | 6.5% (4% to 9%) |
| I1854: after 5, down within 5 more, passes | 65% | 66% (58 to 75) |
| I1855: after 10, down within 5 more, passes | 15% | 24% (10 to 45) |
| I1856: safeties make under 25% of tackles on gains of 1-2 (40% in the trace) | 70% | 15% (7 to 28) |

## Added before the gate
Under rule 1 the safety pulls up on his spot while he waits, rather than running through it at speed.
