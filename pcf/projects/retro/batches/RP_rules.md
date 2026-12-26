# The run page's tests: rules (committed before any scored run)

Written 2026-12-26 on branch `claude/run-page-tests-b4f07f` (from `main` 7ed5912d), batch "The run page's tests" of
`pcf/retro-15`'s `NIGHT_BATCHES.md`. The rows are the CEO's H328-H332 and H337-H339; their quotes and confidences are in
`HUNCHES.md` and are not changed here. Seasons 2016-2024. 2025 and later are never read. Every fitted expectation is fit on
earlier seasons only.

## What had already been seen
- The "Seen" notes in the rows, and the run exam's answers ([`EXAM_RESULT.md`](../../maps/run/EXAM_RESULT.md) on
  `pcf/retro-15`): backs +0.35 yards a carry (0.07 to 0.63) beside a running QB; no change in yards before contact with two or
  more linemen out (+0.01, -0.17 to +0.18); no change in stuffs with a guard or center out.
- H332, over all backs' runs (`CREDIT_DEEPER_RULES.md`, results A, yards capped at 10): blockers 48%, back 31%, QB 11%, caller
  9%; a cruder rebuild put the back first.
- H339, the same place: 2.2 more QB runs a game went with +0.05 yards (0.00 to +0.10) and +0.005 points (-0.001 to +0.011) a
  back's carry.
- Findings: F11, F12, F22, F118, F183, F317, F414, F446, F521, F928; H150 and H170 (the weak-link idea failed for run defense).
- `main` lacks two fixes that are only on `pcf/retro-15` (VOE's run defense on runs only; WAR's QB runs). **No VOE or WAR
  output is read here:** everything is built from play-by-play, participation, PFR, snaps, contracts and rosters.

## Shared pieces
- **A run:** regular season, `play_type` run, a ball carrier; no kneels, spikes, two-point tries, fumbled snaps or scrambles.
  **A back's run:** the carrier's roster position is RB, FB or HB. A **stuff** is 0 yards or fewer.
- **Expected:** the average outcome in the same down, distance to go, field position and shotgun, pulled toward the coarser cell
  when thin, fit on earlier seasons (2006 on). Where the box is held (H328, H337), the cell also has men in the box, fit on
  earlier seasons of participation (2016 on), so those tests run 2017-2024. "Over expected" is actual minus this.
- **Intervals** are 90%, resampling the cluster named for each test. **Clearly** means the 90% interval excludes zero.
- **Verdicts:** *held*, *failed*, or *couldn't see it*. A test that isn't held is *couldn't see it*, not failed, when its planted
  effect of a plausible size is found under 80% of the time. A tie goes to the simpler reading (the usual way).
- **Real and pays** are reported apart. Claude's size is a middle and an 80% range; odds already in a row are kept.

## H328: a stuffed run is mostly the line's fault
**The quote:** "If the runner is touched before the line of scrimmage then it was most likely a fault by the oline."
**What it predicts:** of the people on offense, the offensive line makes the most lasting difference to whether a run is stuffed.
- **Data wall:** where he was first touched isn't known on a play, so a stuff stands in.
- **Target:** stuff (0/1) over expected, box held, backs' runs, 2017-2024.
- **Method:** as in `CREDIT_DEEPER_RULES.md` A: back, the offensive linemen on the field, the QB and the play caller fitted
  together as random effects, each judged by what happens when he changes and the others stay. The defense each season (the
  front) is held, and so are tight ends and fullbacks on the field (their own effect, outside "the line"). Each of the four's
  share of the lasting difference among the four, with draws.
- **Held:** the line's share is above each of the back's, the QB's and the caller's in 90% of draws. **Failed:** one of those
  three is above the line's in 90% of draws. **Couldn't see it:** neither.
- **Planted:** made-up stuffs on the real lineups, total lasting spread as fitted, shares line 50, back 20, QB 15, caller 15
  (must come out held), and equal shares (must not). Power is the share of 20 made-up seasons-sets called held.
- **Reading only:** movers (the same back behind a new line; the same team's line with a new lead back).
- **Pays:** not tested (a split of credit, not a forecast).
- **Claude:** the row's 50% that stuffs follow the line more than the back. Added: held by this rule 20%; line share minus
  back share, middle +0.15 (80% -0.15 to +0.50).

## H332: a run of 8+ is the line's, the runner's and the play caller's in equal parts
**The quote:** "when a run gains 8 yards it seems like the line, runner, and play caller all have equal responsibility in the
success, I am 20% confident."
- **Target:** gained 8 or more (0/1) over expected, backs' runs, 2016-2024.
- **Method:** as H328. Shares are among the line, the back and the caller (the QB is fitted and held, since the claim doesn't
  name him; his share is reported).
- **Held:** each of the three middle shares is between 25% and 45%, and each share's 90% range lies within 15% to 55%.
  **Failed:** some share's 90% range lies wholly below 25% or wholly above 45%. **Couldn't see it:** neither.
- **Planted:** equal thirds (must come out held; power is how often) and line 55, back 35, caller 10 (must come out failed).
  Not held with equal-thirds power under 80% can still be *failed*, if the range rule fails it and the planted-equal runs are
  called failed under 20% of the time.
- **Pays:** not tested.
- **Claude:** the row's 10%. Added: middles line 45%, back 40%, caller 15% (80%: line 25-65, back 25-60, caller 3-30).

## H337: one lineman losing ruins the run
**The quote:** "A single linemen losing their gap or coverage can ruin a run play for the offense."
**What it predicts:** with the average man the same, a line with a weaker weakest man gets more runs stuffed. (A backup playing
also lowers the average, so backup games are a reading, not part of the rule.)
- **Data wall:** nobody charts who lost his block. A man's **quality** is the average of three standardized things known before
  the game: the share of the cap on his contract in force, his draft slot (undrafted = pick 270), and the log of his offensive
  snaps in earlier seasons. Fixed equal weights; nothing fitted.
- **Unit:** a team-game; the five linemen with the most snaps. **Shortfall** is their average quality minus the worst man's.
- **Target:** the team's back-run stuff rate over expected (box held), 2017-2024.
- **Method:** weighted by runs, on average quality and shortfall, with the season and the opposing defense's season held.
  Resampling team-seasons.
- **Held:** the shortfall's slope is clearly above 0 and beats 95% of shuffles (shortfall shuffled among team-games of the same
  season and fifth of average quality). **Failed:** not held, power at least 80%, and the positive control works: average quality
  clearly lowers stuffs or clearly raises yards before contact (otherwise the stand-in can't see linemen at all).
  **Couldn't see it:** otherwise.
- **Planted:** +0.5 points of stuff rate per standard step of shortfall.
- **Readings:** yards before contact (PFR, 2018-2024); games where only the worst man is a backup; "the weakest man says more
  than the average man" (the two slopes).
- **Pays:** the shortfall added to a walk-forward forecast of next game's stuff rate (average quality, the team's and the
  defense's earlier rates).
- **Claude:** the row's 20% (that the weakest says more than the average). Added: held by this rule 20%; slope middle +0.15
  points of stuffs per standard step (80% -0.2 to +0.6).

## H329 and H331: add a good run blocker first; it takes two
**The quotes:** "The first thing I would change about a bad running team is add a good run blocker to the offensive line."
"Because the second thing I would change is to add another run blocker."
- **Bad running team:** bottom 11 in backs' yards before contact a carry (PFR), season t, 2018-2023.
- **Added a proven starter:** a lineman on the team's week-1 roster in t+1, not on the team in t, who played half or more of the
  offense in 8+ games for another team in t or t-1. **Good:** at least two of: cap share at or above the median of proven
  starters that year; a first-round pick; his old team's yards before contact in the top half.
- **Outcome:** change in the team's yards before contact a carry, t to t+1.
- **H329:** bad teams that added one or more good ones against bad teams that added none, the starting level and the season
  held (bad teams bounce back by themselves). **H331:** bad teams that added two or more good ones against exactly one.
- **First, the smallest change it could see,** from the spread of changes about the level-and-season line and the group sizes,
  with no group gap read: 2.49 standard errors (80% power, 5% one side). **If that is above 0.20 yards a carry, stop:**
  *couldn't see it*, and no gap is read. (0.20 a carry is about 5 yards a game, three times what losing a starter costs in
  rushing yards, F928, and more than half the spread between teams: more than one man plausibly gives.)
- **If it can see it:** held if the gap is clearly above 0 and beats 95% of shuffled "added" labels within season; failed if
  not and a planted +0.20 is found 80%+; couldn't see it otherwise.
- "First thing" (better than adding a back or a new caller) is a reading, shown only if the test runs. "One isn't enough" is
  not tested as an absence: it can't be shown.
- **Pays:** not tested (a few team-seasons).
- **Claude:** the rows' 30% and 25%. Added: H329 gap middle +0.03 yards (80% -0.08 to +0.15); H331 middle +0.03 (-0.12 to
  +0.20); 95% that neither can be seen.

## H330: a tight end who blocks and catches leaves the defense guessing
**The quote:** "It can also help to have a versatile tight end that can both catch and block, this will create ambiguous
situations for the defender."
**What it predicts:** it helps the offense, here the run game. Box count and play action are how, or elsewhere: readings.
- **Two-way, from the season before:** a tight end with 150+ offensive snaps who was on the field for half or more of his team's
  designed runs and half or more of its dropbacks (his games), and was targeted per dropback on the field at or above the median
  of such tight ends. Every other tight end with 150+ snaps is **one-way**. (Nobody charts his blocks; playing on run downs
  stands in.)
- **Target:** yards over expected (capped at 20) on backs' runs with exactly one tight end on the field, 2017-2024.
- **Method:** two-way against one-way **within the same team-season**, resampling team-seasons.
- **Held:** clearly above 0 and beats 95% of shuffles of the label among tight ends within season. **Failed:** not held and a
  planted +0.2 yards is found 80%+. **Couldn't see it:** otherwise.
- **Readings:** across teams; points added on all plays; men in the box; play-action gain (FTN, 2022-2024); games he misses.
- **Pays:** not tested.
- **Claude:** the row's 25% that runs gain clearly more. Added: middle +0.05 yards (80% -0.10 to +0.25); 40% fewer in the box.

## H338: a great back is vision and balance
**The quote:** "The two main skills are vision and balance, the bonus is pass blocking to protect the qb on deep passes. Vision
is the runners ability to choose the path of least resistance and when they inevitably make contact with a defender they must
maintain their balance and force a missed tackle; that is what makes a great back."
**What it predicts:** the two skills tell great backs apart, and each adds to the other. The pass-blocking bonus **can't be
tested** on free data.
- **Vision:** his yards before contact a carry minus that of the other backs on his team that season (they need 30+ carries).
- **Balance:** the average of standardized broken tackles a carry and yards after contact a carry (within season).
- Both frozen here, before any name is read. PFR, 2018-2024, backs with 80+ carries in both seasons of a pair.
- **Target:** next season's yards over expected a carry.
- **Method:** walk-forward (fit on earlier pairs, forecast target seasons 2020-2024), weighted by carries: the average alone,
  vision alone, balance alone, both. Resampling players.
- **Held:** both together clearly beat vision alone **and** balance alone (and the average). **Failed:** not held, and planted
  skills (each correlating 0.25 with the target) are called held 80%+. **Couldn't see it:** otherwise.
- **Readings:** does each follow him to a new team; speed, weight and carries beside them; then the CEO's two names (Taylor,
  vision; Walker, balance), read once, after the numbers above.
- **Pays:** vision and balance added to his past yards over expected, the same walk.
- **Claude:** the row's 30%. Added: both against the better single one, middle +0.5% of squared error (80% -2% to +3%).

## H339: a running QB opens room for his back
**The quote:** "Yes a running qb will distract the defense for the runner."
**What it predicts:** the same back gains more a carry beside a more running quarterback, and not only because other runs are
called.
- **The QB's running:** designed runs a game by the game's main passer, from his **other** starts (that season; if fewer than
  three, all his other starts 2016-2024).
- **Target:** yards over expected (capped at 20) on backs' runs, 2016-2024.
- **Method:** the same back on the same team in the same season (a fixed effect), with the defense's season and **the call**
  (run side and gap, shotgun) held. Slope per 2.2 more QB runs a game. Resampling team-seasons.
- **Held:** clearly above 0 and beats 95% of shuffles of the QB's number among the team-season's games. **Failed:** not held and
  a planted +0.2 yards is found 80%+. **Couldn't see it:** otherwise.
- **Readings:** the call not held; stuffs; yards before contact; men in the box; points; between seasons.
- **Pays:** the QB's number added to a walk-forward forecast of next game's backs' yards a carry.
- **Claude:** the row's 60%, +0.2 (80% 0 to +0.4). With the call held: held by this rule 35%, middle +0.12 (80% -0.05 to +0.30).

## Consistency
Vision, balance, the two-way label's inputs and the line shortfall get `pcf.validation.consistency` rows in `CONSISTENCY.md`.
