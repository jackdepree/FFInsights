# A worse rush and the same secondary (I1671, H413, H414, I1673): the rules

Written 2026-12-28, before any result was opened. Seen so far: column names, row counts, fill rates, how often the rush rating changes inside a comparison group, and how many teams' depth charts name a nickel corner. The questions, the CEO's words and Claude's odds are in [`ROLES_TOGETHER.md`](ROLES_TOGETHER.md), [`HUNCHES.md`](../HUNCHES.md) (H413, H414) and [`IDEAS.md`](../IDEAS.md) (I1671, I1673). 2025 and 2026 are not read. One try each; any second look is labelled.

## Part 1: I1671

**Plays.** Dropbacks (throws, sacks, scrambles), regular season and playoffs, **2017-2024**. 2016 has plays but no rating: VOE's values start in 2016, so there is no "season before" for it. About 168,000 dropbacks; 154,000 of them sit in a group where the rush changes.

**The comparison.** Same game, same defense, **same set of defensive backs on the field**. Only plays inside such a group are compared.

**The rush rating.** The front men on the field are those the season's roster lists as DT, NT, DE, OLB or EDGE. Each gets VOE's pass-rush value (hits and sacks a pass snap above his position group, shrunk) from the season **before**. A man with none gets the 25th percentile of last season's front men (about 12% of front snaps). The play's rating is the mean over its front men. **"Worse rush"** is the rating turned round, in units of **U**: twice the spread of the rating inside comparison groups with everything below held. One U is roughly a good rush to a bad one.

**Held:** down, distance, third and long, field position, score, clock, the play's number in its drive, the offense's personnel, the defense's package (how many DL, LB, DB). Time to throw is **not** held.

**Readings**, each per one U worse:

| Reading | Plays | Role | Planted size |
|---|---|---|---|
| Points a throw (EPA) | throws, no sacks | **deciding** | +0.015 |
| Completion over expected | throws | reported | +1.0 point |
| Depth of throw (air yards) | throws | reported | +0.3 yards |
| Points a dropback, sacks in | dropbacks | reported apart | +0.02 |
| Hit or sack | dropbacks | **first stage** | none |
| Pressure flag, 2023-2024 only (F34) | dropbacks | first stage, reported | none |
| Shotgun | dropbacks | **must read zero** | none |
| Points on the play before, same drive | dropbacks | **must read zero** | none |

**Why those two must read zero.** Both are settled before the snap by someone other than the rush. The down and the offense's personnel were offered for this, but both are held, so they would read zero by construction. Shotgun is the offense's choice; the play before has already happened. A reading past zero there says coaches pick the rush for the spot, or the offense answers to who came on.

**Planted check and false alarms.** 200 copies in which each season's rush values are dealt out at random among the front men, then the rating is rebuilt. This keeps the real plays, the real noise and the habit of a few men carrying a lot of snaps. Nothing planted: how often the 90% range leaves zero (**false alarms**). With the planted size added to the real outcome along the dealt rating: how often the range is above zero (**found**).

**The range.** 90%. Its standard error is the largest of three: grouped by game, grouped by defense-season, and the spread of the 200 dealt copies (F1673).

**Verdict.**
- **Can't see it:** points a throw is found under 60% of the time. The real number stays closed.
- **Held:** its range is above zero, hit-or-sack falls with a worse rush (range past zero), and both must-be-zero readings include zero.
- **Failed:** its range's top is under +0.015.
- **Unclear:** anything else, including a must-be-zero reading past zero.
- A reported reading is opened only if it is found 60% of the time or more.

**Coaches rest linemen in chosen spots.** Third and long, blowouts, long drives and the matchup are held. Fatigue that isn't just the drive's length is not: a worse rush may come with tired defensive backs, which would **make a rush effect look bigger**. Backups also play more when a game plan expects a quick throw, which would shorten throws behind a worse rush. A worse rush also means fewer sacks, so throws behind it include some that would have been sacks behind a better one; the dropback reading is the check on that.

## Part 2: H413, who suffers

**Plays.** Part 1's throws with **five or more defensive backs** on the field (a slot corner is on).

**The stand-in.** Free data doesn't say who covered whom, so the three jobs are read as three places a throw goes:
- **slot corner:** short middle (under 15 yards downfield, middle third);
- **outside corner:** short outside (under 15, left or right third);
- **deep safety:** deep (20 yards or more, any third).
Throws of 15 to 19 yards are left out.

**Checking the stand-in**, in team-weeks whose depth chart names a nickel corner (NCB or NB; 2021-2024). The man credited on a throw is its pass defender, interceptor or tackler. The stand-in tells slot from outside only if **both**: (a) the named nickel's short-middle share of his own credited throws is at least 1.5 times the named outside corners' share (LCB, RCB, or first-string CB); and (b) of credited short-middle throws, the named nickel holds at least 25%. If either fails, H413 is **"can't see it"**, and the three places are reported as places, not players.

**Reading.** As Part 1 (same groups, same controls, same rating), points a throw inside each place; completion over expected beside it. **Deciding:** slot minus outside, and outside minus deep.

**Planted:** +0.03 slot, +0.01 outside, -0.01 deep per U (0.02 apart each), 200 dealt copies. Found means **both** gaps are above zero. Under 60% found: "can't see it", gaps stay closed.

**Verdict.** **Held:** both gaps above zero (and the stand-in passed). **Failed:** either gap's range is wholly below zero. **Unclear:** anything else.

**3.5 seconds and more** against quicker throws, by place: plain mean differences, a description only, since time to throw isn't handed out by chance. It does not move the verdict.

## Part 3: H414 and I1673

**Data.** Play-by-play team-seasons 1999-2024, regular season only. The readings fixed in `ROLES_TOGETHER.md` are unchanged:
- **top 10 in net passing yards allowed a game** (fewest; gross passing yards less sack yards);
- **sack rate top 10** (sacks over sacks plus attempts);
- **at least two of three worse than the league average:** completion percentage, interceptions, passing touchdowns allowed. Interceptions and touchdowns are **per game** (the CEO said "totals"; per game lets 16 and 17 game seasons compare).

**Tell teams** fit all three. **Others** are the rest of that season's top 10 in yards.

**Slip:** next season's net passing yards allowed a game, less the league's, minus this season's, less the league's. Seasons 1999-2023 (next season up to 2024).

| Reading | What | Planted |
|---|---|---|
| A, deciding | slip of tell teams minus slip of others | +8 yards a game |
| B, deciding | among tell teams, slip where the sack rate (against the league) fell, minus where it didn't; minus the same gap for others. On **gross** yards, because fewer sacks raise net yards by arithmetic | +8 |

Beside them: A with this season's yards held (a second column, not deciding); net-yard version of B.

**Planted check:** 500 copies with slips shuffled among that season's top 10, nothing added (false alarms) and 8 yards added to tell teams (A) or to tell teams whose sack rate fell (B). **Range:** 90%, resampling franchises and, apart, seasons; the wider is used, or the shuffled copies' spread if wider still.

**Verdict.** **Can't see it:** A found under 60%. **Held:** A and B both above zero. **Failed:** A's top under +8. **Unclear:** anything else (A above zero without B says these teams slip more, not that it was the rush). B found under 60% means "it was the rush" can't be seen, and the verdict can't be Held.

**The CEO's four teams** (2021 Bears, 2021 49ers, 2024 Giants, 2018 Cardinals) are reported apart and left in neither group, whatever they fit. The Giants' next season is 2025, which is closed.

**I1673, throws faced against sacks.** For tell teams, the yards below the league's net average split into: throws faced (attempts below average, at the league's yards a throw), yards a throw (at their attempts), and sack yards above average. **Held:** throws faced is bigger than sacks (90% range of the difference above zero). **Failed:** the other way round. Also reported: the share of their plays on defense with their team behind.
