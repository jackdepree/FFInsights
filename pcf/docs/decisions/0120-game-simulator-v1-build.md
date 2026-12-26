# 0120: game-simulator v1, the technical calls (2026-12-26)

The build of the [brief](../../projects/game-simulator/BRIEF.md); results in
[`RESULTS.md`](../../projects/game-simulator/RESULTS.md). Any of these can be vetoed before the merge.

1. **The keep rule is applied as round two's, on the mean over five seeds:** fewer clear misses by
   0.5 or more (or level and average miss down 0.10), and no check worse (clear misses up 0.5, or
   average up 0.25). It rejects I1137, which cuts clear misses 7.6 to 6.8 and average miss 2.21 to
   1.70 and closes the halftime number, because the late game and big plays get worse. **The biggest
   call to veto.**
2. **One setting for I1136 was added after seeing its result** (`latestrip=0`), written and committed
   before its run. It was rejected too.
3. **The frozen engine is round two's** (`late=10,decay=0.4,rate=shared:1`).
4. **"No more than round two's 12" is read on the 40 numbers round two counted** (11.4: pass). On all
   41 it is 12.4.
5. **Round one's comparator** is both of its versions; they tie at 22 on 2006-2011.
6. **Before 2016,** Elo's margin is refit on earlier seasons (2012-2015 from 2006, as round two); the
   points-value table of a season up to 2011 is fit on the six before it.
7. **2006-2011 rules:** 2011 kickoffs are drawn from 30-yard kickoffs (no earlier season kicked from
   the 35); overtime before 2012 is sudden death.
8. **2000-2005 play-by-play passed the clock check** (1999 did not, and is in no pool), so the fresh
   window starts at 2006.
9. **Data:** the build copied the tables it needed into the worktree's own data folder (no season
   after 2024) instead of reading the main folder.
10. **Code layout:** `composites/game_simulator/`, its own commands (`python -m`), outputs under
    `data/outputs/game-simulator`; `store.py` is the one module that touches files. No champion model
    is registered and no walk-forward history is saved: nothing reads its outputs yet.
11. **The fake-game text** prints a touchdown play as covering the whole way; the events keep the
    copied yards (I1300).
