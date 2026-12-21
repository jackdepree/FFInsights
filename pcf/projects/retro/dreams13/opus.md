# Retro 13's dreams: Opus 5.5

Written 2026-12-17 by the strategy chat (Opus 5.5) from IDEAS.md, FINDINGS.md and HUNCHES.md, before reading `haiku.md` or `sonnet.md` (the CEO's model test, set at retro 12). Same lenses (a)-(g), same floor (8), same fields as the other two. Ids I900-I919. Tag: `dream, retro 13, opus`.

---

### I900 (a): A quarterback's style splits between him and his play-caller

**The idea.** **When a quarterback stays and his offensive coordinator changes, the traits that belong to the play-caller (throw depth, pass rate over expected, shotgun) lose their season-to-season carry, and the traits that belong to him (sacks per dropback, scrambles) keep it.** From P1 (a unit's habits belong to its play-callers: F385, F391), F844 (pass rate over expected is mostly the coach's), F20 and F21 (sacks and depth as the QB's), and the play-caller exploration's defensive carry (+0.67 kept, +0.17 with a new DC). It takes the pattern from the team level down to each of a quarterback's traits.

**Lens:** (a).

**The test.**
- **Data:** play-by-play 2006-2024 (QB-seasons with 250+ dropbacks, the same main QB in both seasons); the staff table (`oc_open`) for the change.
- **Target:** for each trait, the season-to-season r for "OC kept" against "OC changed" (head coach kept in both groups, so the change is the coordinator's alone).
- **Pass rule (written now):**
  - throw depth's r drops by 0.15 or more with an OC change (interval above zero, QB-seasons resampled);
  - sacks per dropback's r drops by under 0.05.
  - Both must hold.
- **Null:** 19 copies with the OC-change label shuffled among QB-seasons of the same season.
- **W37:** plant a shift of half a standard deviation in throw depth on OC-change seasons, drawn fresh for each QB. The test must find an r drop of about 0.1 or more in 18 of 20 draws, and none on the unplanted copy.

**Data wall:** observable.

**Odds:** 45%. Middle: throw depth's r drop of 0.12 (80% -0.05 to +0.30).

**Home:** N21 (changes: a new QB or a new coach; unrun).

**Not a repeat:** I413 asked this of receivers' target share, and F844 of the team's pass rate with a QB change. No row splits a QB's own traits by a coordinator change (searched "OC change", "coordinator change" with QB).

---

### I901 (b): The offense's personnel follows its tight ends, not its coach

**The idea.** **A team's 12-personnel rate (two tight ends) changes with the tight ends it has, more than with a new play-caller.** I840 (a new play-caller changes the calls) was killed, and the play-caller exploration found mid-season changes move nothing. Flipped, those failures say the calls are tied to the roster. Personnel is where that should show most plainly. From I840, F720, F725, F859 (the defense answers a pass-catching tight end with more DBs) and the play-caller exploration.

**Lens:** (b).

**The test.**
- **Data:** participation's `offense_personnel` 2016-2024 (team-season 12-personnel rate); snap counts for each team's second tight end's snap share; the staff table for head-coach and OC changes.
- **Target:** the change in a team's 12-personnel rate from one season to the next.
- **Pass rule (written now):** the change in the second tight end's snap share (known after the season, a description) explains more of the change in 12-personnel rate than "a new head coach or OC" does. Its partial R² must exceed the coach change's, with the gap's interval above zero (teams resampled).
- **Null:** 19 copies with the TE change shuffled among team-seasons.
- **W37:** plant a +5-point 12-personnel rise on team-seasons with a coach change. The coach term must recover about +5, and the TE term must not move.

**Data wall:** observable (retrospective: participation arrives after the season).

**Odds:** 55%. Middle: the TE share's partial R² 0.15 against the coach change's 0.03 (gap 80% -0.02 to +0.25).

**Home:** D13.

**Not a repeat:** F859 and F860 are the defense's answer to a tight end. No row asks whether the offense's own personnel follows its roster or its coach (searched "12 personnel", "personnel follows").

---

### I902 (c): The receiver's share times the coach's volume

**The idea.** **A receiver's next-season yards are his own target share (F1, the player's) times his team's pass volume from the head coach's card (F721, F844, the coach's), added as one input. It beats his share times the team's last-season pass volume when the head coach changes.** It joins two levels: the player owns the share and the coach owns the volume.

**Lens:** (c).

**The test.**
- **Data:** player stats 2006-2024 (targets, receiving yards); coaching-choices' walk-forward card (`history.parquet`: pass rate over expected for the coach); schedules for the new head coach.
- **Target and yardstick:** the crude forecaster's receiving yards for next season (WR and TE, 40+ targets), on seasons where the head coach changed.
- **Pass rule (written now):** share × coach-card volume against share × team-past volume. The squared-error gain has an interval above zero on coach-change seasons, and doesn't reverse on the earlier seasons.
- **Null:** 19 copies with coaches shuffled among the season's new head coaches.
- **W37:** plant a known pass-volume shift (+40 attempts a season) for new coaches with a high card. It must be recovered as a yards gain of about 40 × catch rate × yards per catch per target share.

**Data wall:** observable.

**Odds:** 25%. F725 says a new coach's own average forecasts worse than the team's past in his first season, and F848 that his pass lean adds nothing to rookies. Middle +0.3% of the squared error on coach-change seasons (80% -1.0% to +1.5%).

**Home:** `player-opportunity`'s next round.

**Not a repeat:** F848 tested rookies' snap share, and F725 the team's own pass-or-run. No row joins a veteran's own share with the new coach's volume on yards.

---

### I903 (d): The new-coach bump is regression to the mean

**The idea.** **The bump a team gets after a mid-season firing is mostly regression to the mean, as in labour economics' "Ashenfelter dip".** Workers who enter training programs had just had a bad spell and would have recovered anyway. Teams fire coaches after bad stretches, so an interim coach looks like an improvement. From the play-caller exploration (mid-season changes move the calls by nothing measurable), F5 and F89 (what moves after changes), and N21's change frames.

**Lens:** (d).

**The test.**
- **Data:** schedules (head coach per game, 1999-2024: about 60 in-season changes); play-by-play EPA per play, offense and defense.
- **Target:** EPA per play over the games after the change, minus the games before, against matched control team-seasons with an equally bad stretch at the same point in the season and no firing (matched on the last 4 games' EPA margin and the record).
- **Pass rule (written now) for "it's regression":** the fired teams' after-minus-before gain is within 0.02 EPA a play of the matched controls' gain, and the controls' own gain is above zero (intervals by resampling the teams).
- **Second outcome (W32):** the same on the closing spread's error after the change. Does the market overrate the bump?
- **Null:** controls drawn from random 4-game stretches instead.
- **W37:** plant a +0.04 EPA-a-play true bump on the fired teams. The test must find about +0.04 beyond the controls.

**Data wall:** observable.

**Odds:** 65% that it's mostly regression. Middle: a true bump of +0.01 EPA a play (80% -0.03 to +0.05).

**Home:** N21.

**Not a repeat:** no row tests regression to the mean around firings (searched "interim", "firing", "Ashenfelter").

---

### I904 (e): F844 attacked through forced quarterback changes

**The idea.** **F844 reads its "new QB" drop (+0.59 with the same QB against +0.35 with a new one) as the quarterback's part of pass rate over expected. But teams change QBs on purpose, often alongside a new plan.** If the drop is the QB's, it should hold when the change was forced: the starter hurt before or early in the season. If the plan did it, the drop shrinks on forced changes.

**Lens:** (e).

**The test.**
- **Data:** injuries (2009 on) and weekly rosters for the starter's absence; play-by-play neutral pass rate over expected; the staff table to drop coach changes.
- **Target:** season-to-season r of pass rate over expected for the same head coach, in three groups: same QB, forced new QB (the starter out 8+ games from injury), chosen new QB.
- **Pass rule for "F844 breaks":** the forced group's r is within 0.10 of the same-QB group's, and below the chosen group's r is not.
- **Null:** the forced label shuffled within new-QB seasons.
- **W37:** plant a QB-owned pass lean (+3 points of pass rate a QB, carried with him). The test must show it in both new-QB groups.

**Data wall:** observable. Forced changes are few (about 40 team-seasons); the report says how wide that leaves the interval.

**Odds:** 30% that it breaks (F844 kept 70%). Middle: the forced group's r +0.48 (80% +0.30 to +0.62).

**Home:** N21.

**Not a repeat:** F844 didn't split new QBs by cause. No row uses forced QB changes (searched "forced").

---

### I905 (f): Coaches about to be fired go for it on fourth down

**The idea.** **In weeks 10-18, head coaches who will be fired at season's end go for it on fourth down more than the situation says. The extra over their own earlier rate forecasts the firing beyond the team's record.** It's the coach's version of the trailing team's Hail Mary, and it would be a coach-level signal free data can see.

**Lens:** (f).

**The test.**
- **Data:** play-by-play fourth downs 2006-2024; coaching-choices' go-rate-over-expected situation model (earlier seasons only); the staff table and schedules for the firing (head coach not back next season, retirements dropped where the table notes them).
- **Target:**
  1. go rate over expected, weeks 10-18 minus weeks 1-9, fired against kept;
  2. a firing logit with record and point margin, with and without that change.
- **Pass rule (written now):**
  - the fired coaches' late rise is +4 points of go rate or more above the kept coaches', interval above zero;
  - **and** it adds to the record's firing logit (log loss gain interval above zero).
- **Null:** the "fired" label shuffled among coaches with the same record band.
- **W37:** plant +5 points of late go rate on fired coaches. The test must recover about +5.

**Data wall:** observable. Retirements and resignations are noisy labels.

**Odds:** 12% that both parts hold. 30% for the rise alone. Middle +2 points (80% -2 to +6).

**Home:** D13.

**Not a repeat:** no row on hot-seat or firing behaviour (searched "hot seat", "fired at season").

---

### I906 (g): College target share beside the draft-slot prior

**The idea.** **A rookie receiver's or back's last-college-season share of his team's receiving yards (a "dominator" share) adds to draft-slot's prior for his first-season target share.** College Football Data is a free source with a key already in `.env`, and nothing has read it. From F700-F704 (draft-slot's prior and what adds beside the pick) and F1 (target share is the player's: perhaps already in college).

**Lens:** (g).

**The test.**
- **Data:** College Football Data's player season stats (receiving yards by player and team) 2010-2023; draft picks and the id map to join; player stats for the rookie season.
- **Target and yardstick:** the rookie's season target share (WR, TE, RB drafted), the crude forecaster's receiving yards beside it.
- **Pass rule (written now):** draft-slot's prior plus the college share against the prior alone, walk-forward 2014-2024. The squared-error gain has an interval above zero, and the gain beats 19 copies with the college share shuffled within draft rounds.
- **W37:** plant a college-share effect (+2 points of target share per 10 points of college share). The test must recover it at about that size.

**Data wall:** observable, but **it is a new data source and needs the CEO's yes before it runs.** The join from college names to `gsis_id` is the main risk.

**Odds:** 40%. Middle +2% of the squared error on rookies' target share (80% -1% to +6%).

**Home:** D13 (waiting on the CEO's data-source yes).

**Not a repeat:** no row reads college data (searched "college", "CFBD").

---

### I907 (a): How many seasons a coach trait needs

**The idea.** **F751 found that skill in EPA shows only in sums, with the plays needed following Spearman-Brown. The same law should set how many seasons each coach trait needs before it carries.** That would let the coach card shrink each trait by its own reliability rather than one rule. From F751, F721, F722 (fourth-down value repeats weakly) and F847.

**Lens:** (a).

**The test.**
- **Data:** play-by-play 2006-2024; coaching-choices' situation models (earlier seasons only); coach careers from schedules.
- **Target:**
  - for each trait (pass rate over expected, readability, go rate over expected, fourth-down decision value), the split-half reliability within a season;
  - Spearman-Brown's forecast of the season-to-season carry from k seasons pooled (k = 1, 2, 3);
  - the carry actually seen.
- **Pass rule (written now):** for 3 of the 4 traits, Spearman-Brown's forecast is within 0.10 of the carry seen at k = 1 and k = 2.
- **Null:** the same on fake coaches (seasons shuffled among coaches), where the forecast and the carry should both be near zero.
- **W37:** plant a trait of known reliability (a coach effect with 30% of the season-level spread). The law must forecast its carry within 0.05.

**Data wall:** observable.

**Odds:** 60%. Middle: the forecast within 0.06 of the seen carry, on average (80% 0.02 to 0.15).

**Home:** D13.

**Not a repeat:** F751 is players' EPA. No row asks the law of coach traits (searched "Spearman").

---

### I908 (c): A tight end's targets drop when his opponent answers with more DBs

**The idea.** **The opponent's habit of adding a defensive back against pass-catching tight ends (F859, a team-level answer) lowers a tight end's next-game target share (F1, the player's).** It is added to his own forecast as the opponent's last-season response rate.

**Lens:** (c).

**The test.**
- **Data:** participation 2016-2024 (defense personnel by the offense's tight end count); player stats.
- **Target and yardstick:** a tight end's next-game target share, then receiving yards on the crude forecaster.
- **Pass rule (written now):** adding the opponent's last-season extra-DB response cuts the squared error, interval above zero, and beats 19 copies with opponents shuffled within the week.
- **W37:** plant a -2-point share effect per standard deviation of response. The test must recover about -2.

**Data wall:** observable. It uses the opponent's previous season, so it is known before kickoff.

**Odds:** 20%. F860 says the answer removes few mismatches. Middle +0.2% (80% -0.4% to +0.8%).

**Home:** `player-opportunity`'s next round.

**Not a repeat:** F859 and F860 describe the answer. No row puts it in a player's forecast.

---

## Summary

| Id | Lens | Dream | Odds | Middle (80% range) | Home |
|---|---|---|---|---|---|
| I900 | (a) | A QB's style splits between him and his play-caller | 45% | r drop 0.12 (-0.05 to +0.30) | N21 |
| I901 | (b) | Personnel follows the tight ends, not the coach | 55% | partial R² gap 0.12 (-0.02 to +0.25) | D13 |
| I902 | (c) | Receiver's share × the new coach's volume | 25% | +0.3% (-1.0% to +1.5%) | player-opportunity |
| I903 | (d) | The new-coach bump is regression to the mean | 65% | true bump +0.01 EPA (-0.03 to +0.05) | N21 |
| I904 | (e) | F844 attacked: forced QB changes | 30% it breaks | forced r +0.48 (+0.30 to +0.62) | N21 |
| I905 | (f) | Coaches about to be fired go for it more | 12% | +2 pts go rate (-2 to +6) | D13 |
| I906 | (g) | College share beside draft-slot's prior | 40% | +2% (-1% to +6%) | D13 (needs the CEO's yes) |
| I907 | (a) | Spearman-Brown for coach traits | 60% | within 0.06 (0.02 to 0.15) | D13 |
| I908 | (c) | A tight end's targets against the opponent's DB response | 20% | +0.2% (-0.4% to +0.8%) | player-opportunity |
