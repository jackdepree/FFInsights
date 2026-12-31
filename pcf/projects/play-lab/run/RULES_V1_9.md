# Running plays, version 1.9: rules (committed before any v1.9 code or run)

2026-12-30. Asked for by the strategy session: nobody free is ahead of a back at 10 yards. Its count on 1.8
(seed 31337, 1,500 plays): no free man ahead in 157 of 185. **Checked in the code and confirmed:** once the back is
past the line, safeties and corners run flat out at the meeting point (`intercept`, `stop=False`), and so do
linebackers. Everything in `RULES.md` to `RULES_V1_8.md` holds unless changed here. 1.8's 10-yard rule
(`LAST_LINE`) is **off**; come off the block (`COME_OFF`) stays. Tackle chances and top speeds are not touched.

## Changes, each with its own switch
| # | Rule | Values | Mark |
|---|---|---|---|
| 1 | **The last man** (`LAST_MAN`). From the handoff, the deepest free defender who is ahead of the back doesn't attack. He stays on the back's line, and keeps a cushion: coming forward or giving ground at no more than a part of his top speed. He attacks, as before, when the back is within reach or another free defender is close to the back. While the back is behind the line he comes no nearer the line than a floor. He stays the last man until held, recovering from a miss, passed, or another free man is well deeper. So with two safeties one attacks | cushion **5 yd**; controlled speed **0.7** of top; attacks within **3 yd**, or with help within **2.5 yd** of the back; floor **8 yd**; "well deeper" **2 yd** | **guess**: the CEO has not answered |
| 2 | **Far corner cuts him off** (`FAR_CUT`). Once the back is past the line, the corner farther from him across the field runs flat out at a point downfield of the back, not at the meeting point, until he is close. If the back is ahead of him he keeps running to that point. If he is the last man, rule 1 comes first | point **12 yd** ahead of the back, **1 s** of the back's sideways movement; meets him within **3 yd** | **guess** |

## Before the gate
Count free defenders ahead of the back when he reaches 5, 10 and 20 yards (seed **31338**, 1,500 plays; 1.8 beside
it on the same plays). If most backs reaching 10 still have nobody ahead, the rules are not doing their job: say so
before the gate.

## Gate: one run, **seed 8210**, no fix
1.8's 17 lines, unchanged. Then each switch off one at a time, both off, and 1.8 as it was, on the same plays.
30+ under 4%: the page is ready to grade. Above 6%: stop and write what is ruled out.

## Page
Six plays, **seed 8310**, none picked, the same buttons.

## Bets
| Bet | Odds | Middle (80% range) |
|---|---|---|
| Lines passed, of 17 | | 12 (10 to 14) |
| 30+ above 6% (the stop) | 30% | |
| I1857: 30+ under 4% | 45% | 4.3% (2% to 8%) |
| I1858: at 10 yd, a free man is ahead on over half of plays | 90% | 80% (62 to 92) |
| I1859: after 10, down within 5 more, passes (43 to 67%) | 40% | 50% (30 to 72) |

## The count, before the gate: the rules fail it
Seed 31338, 1,500 plays ([`count_v19.txt`](count_v19.txt)). Free men ahead at 10 yards: **none on 63%** (1.8 on the
same plays: 92%). Only 216 backs reach 5 yards (1.8: 472). The gate has **not** been run.

Why ([`why_v19.txt`](why_v19.txt)): on every one of those plays where a last man left his post, the first time it was
for "help near the back", not reach: typically 10.5 yd away with the back still at the line. In traffic some free
defender is always within 2.5 yd of the back, so rule 1 as written hardly ever operates. It is my wording that is
wrong. Nothing has been changed since the count.

## Amendment 1 (committed before the code change and before any rerun)
Agreed by the strategy session. I had seen the count (no free man ahead at 10 yd on 63%; 216 of 1,500 reach 5 yd)
and **no gate line**. This is the only change to the rules in 1.9.

| | Rule 1, when he attacks because of help |
|---|---|
| Written | another free defender is within 2.5 yd of the back |
| What it did | fired in line traffic on every failing play, with the last man typically 10.5 yd away |
| Now | the same, **and the last man is within 6 yd of the back** (**guess**; no other value will be tried) |

The count is repeated on seed 31338 and on a fresh seed, **31339**, which decides: the gate runs only if, among
plays where the back reaches 10 yd, more than half have a free man ahead. If not, stop and write it up.

| Bet | Original | After the amendment (middle, 80% range) |
|---|---|---|
| Fresh count passes | | 40% |
| Lines passed, of 17 | 12 (10 to 14) | 12 (10 to 14) |
| 30+ above 6% (the stop) | 30% | 30% |
| I1857: 30+ under 4% | 45%, 4.3% (2 to 8) | 40%, 4.5% (2 to 8) |
| I1858: free man ahead at 10 on over half | 90%, 80% (62 to 92) | 40%, 47% (38 to 65) |
| I1859: after 10, down within 5 more, passes | 40%, 50% (30 to 72) | 35%, 40% (20 to 65) |
