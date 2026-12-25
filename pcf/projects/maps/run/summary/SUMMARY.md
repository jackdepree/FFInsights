# What the lists know about the run game

"Repeat" is the season-to-season correlation (r): 0 is noise, 1 is fixed. "Kept" is how much of it survives a change of team. "Adds" means the percent of forecast squared error removed beyond what a model already had. Brackets are intervals. "Suggestive" and "discovery" rows are weaker than settled ones.

## Start here: how noisy a run is

Situation, side, gap and box explain only 2.2% of a run's yards and 5.0% of its success (F414). Runs against 6 defenders in the box gained 4.73 yards, against 7, 4.26, and against 8, 3.74 (same row). Stuffs (stopped at or behind the line) were 16.7% with 6 or fewer and 23.8% with 8 or more (H63). Beside the situation, box count added only 0.2 points to the share of rushing-yards error explained, so H63 is unclear. Free data doesn't chart blitzes on runs.

So a single play proves little, and a claim of a big pre-snap effect on yards should be doubted.

## The running back

**Workload is mostly the backfield's.** Carry share repeats 0.68 for backs who stay and 0.24 for movers; goal-line share, 0.51 and 0.28 (F2, discovery, 78 movers). A mover's new share is better predicted by who is left there than by habit: 6.8% less error (+1.3 to +12.0) (F23). How good those players are didn't show. The lead back's share of carries repeats when he stays (r 0.28 with the same coach, 0.30 with a new one) but not when he changes under one coach (0.04, −0.07 to +0.15) (F130).

**Efficiency barely travels.** Six rushing stats over situation (yards, stuffed, 10+ gains, success, first downs, touchdowns) repeat only −0.07 to 0.17 for movers (F981, 138 moves). Credited rushing value repeats 0.47 but movers keep −9%: it reads as the team's (F442). Yards a carry is barely forecastable: a back's own past removes 4.7% of the league average's error next season and 1.4% next game (F15).

**What is more his:**
- Yards after contact repeat 0.37 (kept 78%); yards before contact 0.23 (kept 54%). The difference, +0.14 (−0.03 to +0.30), held in direction only (F11).
- Broken tackles repeat 0.22 (F22). A mover's rate follows him (r +0.26, 73 movers), but his new team's other backs (+0.17) and blocking (+0.24) explain about as much; the gap is a tie (F511, suggestive).
- Targets per pass snap keep 60% (F657).

**Does the starter matter?** The lead back beat his top backup in rushing yards over expected in only 56% of 259 team-seasons (51% to 60%), by 0.18 yards a carry (+0.09 to +0.26). So starters are somewhat better on average, but backups often beat them. The claim of a rare exception failed (H243).

Contact, broken-tackle and ball-carrier numbers add little or nothing to forecasts of rushing yards (F118, F523, F536, F562). Judge "great back" claims accordingly: a real trait can be too small or noisy to matter on the field.

## Blocking

- A line's run blocking (yards before contact plus last season's rating) repeats 0.41 season to season. It adds +2.67% (+0.91 to +4.31) to next-game run forecasts, +16.0% over the rest of season and +21.5% (+12.5 to +29.8) next season (F306, 2019–2024).
- It barely moves a player's rushing-yards forecast: +0.05% next game, +0.16% rest of season (F309).
- Individual linemen can't be separated well. Run credit by gap repeats 0.23 to 0.31, but movers keep −5% to 15%, with wide intervals (F446). Crediting by side of line failed: r +0.02 (−0.05 to +0.08), 541 pairs (H253). No free source names the blocker who lost (F507).
- A missing starting lineman costs about 1.6 rushing yards per lineman out, unclear (−3.5 to +0.45) (F928). In team-strength units, one out moved the team's rushing −0.014 EPA a play against its rating (−0.030 to +0.000), two or more −0.040; the hunch failed by its rule, though passing fell clearly (H170).
- Net of its ball carriers' histories, an offense has almost no repeatable stuff tendency of its own (F521, suggestive). That doesn't split credit, since a back's history includes his line.

## Fronts and run defense

- Stuffing is a defense's clearest run trait. Its stuff effect adds +3.88% (+2.52 to +5.25) beside the offense's, and repeats 0.39 season to season (F317, 2008–2024). Stuff rate is steadier within a season (0.65) than success (0.51), yards a carry (0.38) or 20-yard runs (0.26) (F413).
- Yards before contact allowed repeats only 0.02 across seasons (F321).
- Run-defense value follows players better than rushing does: repeat 0.55, movers keep 77% (F441).
- Found nothing: the front's weakest link (H150, failed; stuff −2.6%, −6.2% to +0.6%, 90% interval); outside linebackers' rush share (F922); front counts beside efficiency and participation (F322); adding run-stopper bodies (I714). Any run-defense input made one team-strength margin model worse (F418).
- More run specialists on the field went with *more* offensive success, probably because offenses choose when to run (I435). Don't read it as cause.

## Play callers, run/pass choice, quarterbacks

- Teams run more against weak run defenses: +0.53 points of run share per standard deviation (+0.27 to +0.78), 2016–2024 (F991).
- A head coach's pass lean is his: pass rate over expected repeats 0.57 for staying coaches versus 0.38 with a change, though that drop was a tie (F385). Outside-run share stays with the team (r 0.59), possibly partly stadium charting (schemes-v2, consistency list).
- A backup quarterback start lowers pass rate over expected by 1.73 points (−2.28 to −1.20) (F390).
- A leading team runs more: in second halves up 9+, runs are 55% of calls versus 25% trailing (F408).
- A quarterback's designed-run volume is his (stayers 0.92, movers keep 42%), but efficiency per carry shows no spread among passers (F183). Scrambling travels (kept about 102%) (F186, F650). Designed quarterback runs averaged +0.111 EPA a carry above the league in heavy-use seasons (F183).

## Situations and absences

- A carry inside the 2 is the most valuable kind of carry (3.2 points) but adds nothing to forecasts beyond counting carries (F38).
- A garbage-time rushing yard is worth 0.24 (0.06 to 0.42) of a normal one for predicting next game (F51).
- When a team's top player is likely out, league-wide rates for who picks up the work cut carry-share error by 24.3% (19.1 to 30.3) against assuming no change (F100). Between seasons, role similarity doesn't say who inherits a departed player's work (F108).
- Volume is forecastable where efficiency isn't: a carry forecast beats last-8 counts by 10.46% (F340).
- Quarterback rushing yards are unusually readable: a crude forecast removes 34.5% of the error around the average next game (F54).

## Did not hold, or untested

Splitting a front's run rates by down and seven other cuts didn't repeat or help (F417). A short-yardage back role is the team's, not the player's (H204). The claim that runs toward run-defense specialists succeed less failed: the main measure had the wrong sign (+0.41 points of success, +0.05 to +0.75); a second, by labels, leaned the claimed way (−0.29, −0.54 to −0.04) but added nothing (H174). Interaction claims (run line against front, role pairings, two blocking tight ends) have found nothing (I433, F674, H211).

Untested hunches only, not evidence: stuffs are on the line (H328); add a good run blocker first (H329); it takes two good blockers (H331); one lineman losing ruins the play (H337); a running quarterback opens room for his back (H339).

## Judging a new claim

Ask: whose trait is it (back, line, team or coach)? Does it survive a move? How big is it against the noise? Is it cause, or choice? The lists mostly show small, team-shared run effects, and "not shown" is often not "false". For size, know what the tests can see: a carry correlation of 0.10 is found 80% of the time on 500 pairs, and a forecast gain beats shuffled copies only at about +1.54% on 962 rows (F750). On the rushing forecast board, each useless input costs about 0.08% (F91), so read tiny gains beside shuffled copies.
