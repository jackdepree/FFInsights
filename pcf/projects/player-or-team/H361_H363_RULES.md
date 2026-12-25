# H361 to H363 (gravity, clear-outs, blocking), and scrambles in WAR's QB rating

Rules written 2026-12-25, after the CEO's 30%, 15% and 35% and before the tests. Claude: 30%, 20%, 20%; I832 30%.

**All three hunches:** 2017-2024 (roles come from the season before), the receiver on the field against off it, same team and season. Down, distance, field position and personnel are taken out by regression, so no snaps are thrown away (H360's lesson). Ranges are 90%, by team-season.

## H361: a star receiver makes his teammates better
- **The star:** among the team's receivers and tight ends with 150+ pass snaps this season, the one with the most receiving yards a pass snap last season (200+ pass snaps then).
- **The number that decides:** the change in points a target **to his teammates** with him on, the same teammate and the same quarterback. 30+ teammate targets each way.
- **Held:** the range is above zero, and the change is bigger than for the team's next receiver by the same measure. **Failed:** the range is all under +0.03 points a target. **Unclear:** anything else.
- **Beside it:** stars in the league's top third; teammate not held; running plays. The open-target rate is not run: it is charted from 2022 only.

## H362: clear-out routes help the throws underneath
- **The clear-out man:** a wide receiver in the top third of the league for depth of target last season and the bottom half for targets a pass snap (200+ pass snaps then, 150+ now).
- **The number that decides:** the change in points a target on teammates' throws under 15 yards downfield with him on, same teammate and quarterback.
- **Held:** above zero, and bigger than for the other wide receivers. **Failed:** all under +0.03. **Unclear:** anything else.

## H363: a receiver's blocking is a real skill
- **Each wide receiver's gap:** yards a run with him on less with him off, runs outside the guards (off tackle or around the end), scrambles out, 30+ each way in a season.
- **The number that decides:** does that gap repeat next season? Correlation, weighted by plays, resampling players.
- **Held:** above zero. **Failed:** all under +0.10. **Unclear:** anything else.
- **Beside it:** receivers who changed teams; and receivers their coaches use to block: the top third for run snaps against pass snaps **last season**, on against off, in yards and in runs of 10+. Screens are left out: too few with him off.

**Looks, deciding nothing:** Sutton and Doubs (H361, H362); Nacua and Jennings (H363).

**Can the tests see it?** H361 and H362: real targets with their results shuffled, plus a lift of 0, +0.03 and +0.06. H363: shuffled runs with a planted receiver skill (spread 0.25 and 0.5 yards a run).

## I832: scrambles in WAR's quarterback rating
- **The hole:** WAR rates a quarterback on dropbacks where he is named the passer. On a scramble he is named the runner, so about 1,100 plays a season (+0.37 points each in 2023) are missing.
- **The number that decides:** the changed projection's partial link with offense's next game, beside the last value, season to date, VOE and WAR as shipped, 2017-2024. Range above zero: held.
- **Beside it:** weekly error with the new rating swapped in; designed quarterback runs added too.
