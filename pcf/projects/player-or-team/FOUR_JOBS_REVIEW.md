# The four VOE and WAR jobs, reviewed (the strategy chat, 2026-12-26)

The work is on `claude/voe-war-four-9debcf` (1c1d8808), not merged; its report is `FOUR_JOBS.md` there. Checks: [`four_jobs_review.py`](four_jobs_review.py), [`stuff_matching_review.py`](stuff_matching_review.py), both run from that branch.

| Job | Verdict | What I checked |
|---|---|---|
| 1. VOE version 3 | **Sound, as a candidate** | Run defense repeats 0.27 (0.20 to 0.34) against 0.55, 679 pairs, from single seasons that don't overlap. Only run-defense values differ from the old table (8,623 of 59,677 rows). No snap count was missed in the shipped code. The +4.63% defense test was read, not rebuilt |
| 2. I1251, I1252 | **Closed, agreed** | Read only; the session rebuilt both. I1252 could have seen only about 7 points a game, so it says little |
| 3. The team's part on the board | **Sound** | Every old column is unchanged, and the headline shares match F753, F1142 and F1143 |
| 4. Stuffed-run rules | **One more round** | See below |

**Job 4's fault is mostly in one step.** The rules pair as many blockers and defenders as they can, so a spare lineman is credited with a man he isn't blocking and the unblocked defender is missed. With each blocker tied to his nearest man:

| Planted (beaten, unblocked, hole) | Read before | Read after |
|---|---|---|
| 45, 35, 20 | 51, 17, 25 | **57, 45, 17** |
| 35, 45, 20 | 44, 22, 27 | **50, 53, 17** |
| 45 (half lost long ago), 35, 20 | 33, 37, 27 | 39, 63, 18 |

- Both orders now read right, so **H370 needn't be narrowed.** The shares themselves still run high.
- **What one frame can't fix:** a block lost long ago looks like no block. That works against the CEO's order, so "held" can be trusted, and "unblocked comes first" has to read as unclear.
- Sent back to the session with a second set of made-up plays to confirm it. No data opened.

**The session also caught a slip of mine.** The "what a unit loses" test (`defense_part.py`) dropped the Raiders of 2016-2019 and the Chargers of 2016, because two files name those teams differently. Rerun with the codes fixed: no conclusion changes. Pass-rushing linemen's gap is 1.88 points (0.45 to 3.31), where it was 1.84.

**Not checked by anyone yet:** WAR rebuilt on version 3, and which older findings lean on the faulty run defense.
