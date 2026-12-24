# Natural experiments, stage 1: the strategy chat's review

2026-12-24. Reviewed: branch `claude/natural-experiments-176c01` at 9c64d680 (not merged). Its report is `EXPLORATION.md` there.

## Verdict
**No-go by the rule written before the run, and it stands.** No kind of change passed; three were needed. All three known answers came back.

**What I checked:** the method was committed before any count or outcome (7a729223, then 1232029e, then results in 351e9e6b); every load stops at 2024; the known-answer and grade files match the report; the estimator was read line by line; the noise was recomputed separately.

## What the review adds: the yardstick is noisier than it needs to be
Stage 1 compares a team's games after a change with its 4 games before. Four games are mostly noise, and that noise is subtracted at full weight. It also treats a slump as the team's true level.

A forecast from the 4 recent games and the 16 before them gives the recent games a weight of about 0.35 on offense and 0.15 on defense. On all team-games of 2016-2024 (weights fit on earlier seasons, no real change singled out), two games after:

| Outcome | Spread per change, stage 1's way | Against a forecast | Changes needed to see 0.02 |
|---|---|---|---|
| Offense, points a play | 0.178 | 0.140 | 489, down to 303 |
| Defense, points a play | 0.187 | 0.143 | 542, down to 316 |
| Time to throw, seconds | 0.235 | 0.194 | 856, down to 584 |

Version 2's clean counts are 523 linemen, 475 key defenders and 415 players hurt in the game, so those three might pass. The needed counts assume independent changes, so the true ones are higher. **This is a reason for a second look, not a pass** (I1195, 45%).

**The risk:** it would be the third method tried on the same changes. Its rule must be written first, and stage 1's no-go is reported beside whatever it finds.

## What it means for the star hunches
- **H334 (unnoticed stars) can't be tested on the whole team's points.** There are 229 absences of a player our value rates in the top fifth and the box score doesn't, 135 of them clean in version 2. Against 394 ordinary ones, even the better yardstick sees a gap of about 0.035 points a play at best. A starting QB is worth 0.056. It needs an outcome close to the player's own job.
- **By position it is thinner still:** unnoticed stars, clean in version 2: DB 76, QB 23, LB 14, WR 10, RB 8, DL 2, TE 2.
- **H333 (stars who lean on teammates) reads the player's own numbers**, not the team's, so this no-go doesn't settle it. It needs its own count and noise check first.
- **"Top fifth" is too wide:** backups are in the comparison, so about half of absent backs, receivers and tight ends count as box-score stars. A star should be ranked among starters only.

## To fix if the work goes on
- Zach Wilson, week 12 of 2023, is listed as hurt and was benched. The report found it; other benchings may be mislabeled the same way.
- The coordinator list is built by hand with no second source.

Script: [`review/noise.py`](review/noise.py) (needs the branch's `explore/` folder as its argument).

## The second look (2026-12-24): a no-go, and the last try
Reviewed at 617a8023 on the same branch (`EXPLORATION2.md`, `METHOD2.md`). The method was committed (6ecfc570) before any grade. **0 kinds pass of the 3 needed, and 1 of 3 known answers came back of the 2 needed.** The smaller go fails too. The table stays a lookup.

**The closest row** is players hurt in the game: it sees 0.0207 points a play and needed 0.02. The rule was written first, so it's a miss.

**Why a missing QB costs 0.094 here and 0.052 in stage 1: the two methods disagree about slumps.** The report left this open; the arithmetic closes most of it. Before the QB went out, these teams were 0.066 points a play behind similar teams.
- Stage 1 counts that gap as the team's true level.
- The forecast keeps about a third of it (weight 0.34) and expects the rest to bounce back.
- -0.052 less two thirds of 0.066 is -0.095, against the -0.094 found.

So **0.05 to 0.09 is a range set by an assumption**, not two estimates of one thing. It neither confirms nor overturns F633. Any use of it should say which reading of a slump it takes.

## What this does to H334
The CEO's sign for a lineman is the run and pass mix. The smallest shift seen for *all* linemen out is 1.18 points of pass rate, when 1.0 was needed. Splitting them into good and ordinary (210 and 407 clean) can only see a gap of roughly 2.3 points, about twice that. The quick-pass shift found for any lineman out was 1.25 (F656), so a gap *between* kinds that large isn't likely. For receivers, about 10 clean cases can't show anything.

**H334 can't be tested on the free data we have.** No test was run and no real effect was read. "We can't see it" isn't "it isn't so".
