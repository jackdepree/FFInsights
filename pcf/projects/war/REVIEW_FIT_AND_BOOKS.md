# Review: quarterback fit and the points check (2026-12-28)

The strategy chat's review of two Sonnet sessions. Branches, merged into local main 2026-12-28: `claude/qb-fit-hunches-e374c0` (656008c8) and `claude/voe-war-books-434a11` (63e4900a).

## Quarterback fit: accepted
- **H398, proposed held, in points of share.** Rebuilt a third time from raw plays with my own quarterback-run rule: the spread between offenses is 3.43 points inside the 20 against 1.86 elsewhere (the session: 3.30 and 1.83). In proportion to how often each zone sees such a run, the gap is not wider near the goal line.
- **It belongs to the quarterback:** +0.49 with the same quarterback and a new caller, -0.06 with the same caller and a new quarterback.
- **H396 and H397, proposed can't see it.** The planted checks stopped both; the real answers weren't opened.
- **Disclosed leak:** a first planted check for H397 let part of the real data through, leaning positive. Not evidence; anyone retesting H397 must say it was seen.

## The points check: the map is accepted, its top fault in WAR is not
- **The pass rushers' "hits bonus" isn't shown to be a double payment.** In forward value its weight is fitted together with plus-minus (`sizing.py`, `multipliers`), so each is paid for what it adds beside the other. Drop it and the linemen's plus-minus weight rises from 0.97 to 1.17: the fit was already sharing the credit. On the season board there is some overlap, because plus-minus is added there at full weight. The fix would be to use the fitted weights, not to drop the hits. Dropping them sends Myles Garrett from 44th to 461st.
- **So I1546 should not close as held.** It passes only through that mend (8 of the top 50; 0 with the hits kept). **At merge: "not shown", with this reason.** The rule was fixed beforehand and passed as written; this is the reviewer overruling its reading, after seeing the result.
- **VOE paying passer and receiver in full** is a choice for the CEO, not a plain fault. It suits VOE's question (each man's own job) while players are compared inside a position. It is wrong when points are added across positions.
- **Real faults:** in forward value, receivers' passes are paid twice and a quarterback's own runs pay nobody; receivers' runs pay nobody anywhere in WAR; the disagreement flags are computed on a column the board no longer shows; VOE's board column uses two replacement rules.
- **Don't expect a better forecast from them.** Paying a quarterback's runs was tested: +0.17% weekly, not shown (F1139). The gain is a board that can be trusted and compared.
- **Not rechecked by me:** the counts by play type. The session's second script, sharing no code, agrees with them.
