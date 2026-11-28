# QB talent: how good a quarterback really is

> **Status:** kickoff, 2026-11-27 (the CEO: "Let's start the qb-talent expert"). The usual way and two analogies are below, with what PCF already knows. The CEO's direction and two hunches (H129, H130) came 2026-11-27, word for word, with a request for the metrics available and more analogies: both are below. The CEO's odds and answers came the same day (H129 70%, H130 45%; the screen's second domain is both EPA per dropback and CPOE; the years are 2016-2024). What we expect and three ways to test are at the end; the CEO chose all three ("I love all three models please test them"). The exploration ran 2026-11-27 (GO): `EXPLORATION.md`, Results and the fourth look (the CEO's controls). The CEO closed H129 (held) and H130 (failed) and set a product rule for interceptions. **The brief is drafted at the end, for the CEO's agreement.**

## Why now

- **It's the last missing piece of the passing game.** Context-live (the play's expectation), stabilization (how much to trust a sample) and skill-over-expected (the trait table) are all done. qb-talent depends only on them.
- **The QB is the one player whose value shows up everywhere.** VOE found a QB's plus-minus repeats (0.40) when nobody else's does. A starting QB change is the one roster change that moves a team's forecast for weeks (F5), and the market prices it (F7, F50).
- **The pieces exist, scattered.** PCF has measured eight or nine QB traits across four projects, one at a time. Nothing yet puts them together into one forecast of how good he is, with a range.

## The usual way

- **Analytics sites rate a QB per dropback, after taking out the situation.**
  - EPA per dropback, often blended with completion over expected (CPOE) as "EPA + CPOE".
  - ESPN's QBR goes further: it splits each play's credit between the QB, his receivers and his line, and discounts garbage time.
  - PFF grades every throw by hand (accuracy, decision, difficulty), so a dropped pass or a lucky interception doesn't count against or for him.
- **Small samples are pulled toward an average** (a prior), more for stats that settle slowly. Sack rate and depth settle in a few hundred dropbacks; interceptions and touchdowns barely settle in a season.
- **The market values a QB in points:** how much the spread moves when the starter is out, usually 3 to 7 points for a good starter against his backup.
- **Fantasy projections use a QB's volume times his efficiency** (attempts × yards an attempt, touchdown rate), plus his rushing.

## Two analogies

- **Baseball pitching: ERA against FIP.** A pitcher's runs allowed (ERA) mix his skill with his fielders and luck. FIP keeps only what he controls (strikeouts, walks, home runs) and ignores balls in play, because those barely repeat. Each stat also settles at its own sample: strikeouts in about 70 batters, balls in play almost never.
  - **For QBs:** which parts of a dropback are his (sacks, depth, accuracy, scrambles), which are his teammates' (drops, yards after the catch, the pressure itself), and which are luck (interceptions off tips, fumbles)?
  - **The lesson:** a talent rating built only from the parts that repeat can forecast better than the full results, even though it ignores real outcomes.
- **Chess engines: accuracy, not results.** An engine rates each move by how much it gives up against the best move (centipawn loss), whatever the game's result. A player who blunders and wins still gets a low accuracy score.
  - **For QBs:** judge the throw, not the catch. A well-placed ball that's dropped is a good play; an interception off a receiver's hands is a bad result, not a bad decision.
  - **The limit:** without tracking data, we don't see the other options he had, so "the best move" is only partly visible (FTN's on-target and catchable flags, from 2022, are the nearest).

## What we already have

**Findings** (`FINDINGS.md`):
- **What's his:**
  - Sacks per dropback, and what happens after a pressure (F20, F33, F40). On the new pressure provider (2023 on), the sack trait sits in the pressure part instead, so use his whole sack rate (F45).
  - Throw depth (F21).
  - A QB's plus-minus in VOE repeats 0.40 (voe), and a starter's absence costs about 0.049 EPA a play (F48).
  - Thrown touchdowns over expected: weak, but his (F65).
- **Partly his, partly the team's:** completion over expected (repeats 0.41, movers keep 35%, F13), EPA per dropback (0.46), and time to throw (F21). His pressure rate is mostly his offense's (F119).
- **What doesn't help:**
  - CPOE doesn't forecast completion rate beyond the plain rate (F16).
  - There is no clutch trait (F3).
  - Last season's over-expected rates don't help the yards forecast (F43), except his raw sack rate on passing yards (+0.66%, F116).
- **QB changes:** after an in-season starter change, teams do worse than forecast for 4 games (F5), and the spread and total already price it (F7, F50).
- **Aging:** star QBs keep their jobs and their efficiency longer than their level says (aging's exploration).
- **Method:** pull each rate toward the position by its own constant (F110, `pcf.validation.stabilize`).

**Data:**
- **Play-by-play** (1999 on): EPA, CPOE, air yards, scrambles, sacks, interceptions, QB hits, the expected pass rate.
- **Next Gen Stats** (2016 on, weekly): time to throw, aggressiveness (tight-window throws), CPOE, air yards against the sticks.
- **PFR advanced stats** (2018 on, weekly): bad throws, on-target throws, drops, pressures.
- **FTN charting** (2022 on, play by play): on-target and catchable throws, play action, blitzes, throwaways.
- **Participation** (2016 on): pressure flags. Their provider changed in 2023 (F45).

**The ideas that fit** (`NIGHT_BATCHES.md` has their homes):
- **I51** (N1): a probable starting QB, not a yes-or-no one.
- **I54, I68, I85** (N4): forecasts miss after a QB change (the offense's rating lags; a new starter's first games run high; the margin's range).
- **I99** (N8): measure each player on the outcome nearest his job (the QB on the after-pressure part).
- **I120** (N3): a QB's season of thrown touchdowns as a mixture.
- **I158** (aging's build): stars keep their jobs beyond their play.

## What it would deliver (a sketch, for the CEO to change)

For every QB, before each game, known at kickoff:
- **his true-talent rates, each with a range:** efficiency (EPA per dropback over expected), accuracy, sack avoidance, turnover avoidance, depth and aggressiveness, and scrambling;
- **his value in points:** how much better or worse his team is with him than with an average or replacement QB, the number the market moves when he's out;
- **how sure we are:** a rookie or a backup with 80 dropbacks gets a wide range; a 10-year starter a narrow one.

It would update between games (in season) and feed:
- team-efficiency and Elo (a team's rating that knows who's playing QB);
- player projections and the yardstick's passing board;
- betting, where a backup starts.

## The CEO's direction and hunches (word for word, before any test)

**The CEO, 2026-11-27:** "I think it all depends on the information we have available. I would love to separate situation and teammate performance between the choices that a quarterback and the throw the quarterback makes. But I do not know how many options we have to differentiate qb play against his surroundings. I would want to measure basically all stats on two domains, first how well does it follow a qb from game to game and from team to team, second how much impact does it have on cpoe. That way we will be able to tell which features to use to build a score or as an input. I think we could find a measure that has a large effect on qb outcomes but does not carry predictive power, like an interception that was actually a drop by the wide receiver. I think a conditional model would be interesting, maybe we can condition future qb outcomes on his past teammate performances to predict future qb outcomes and then measure the difference. I think I need to know more about the metrics and stats available for this expert. I'd would also help to explore more analogies."

**As read** (Claude's reading, for the CEO to confirm or edit):
- **The direction:** split a QB's play into **his choices** (where and when he throws) and **his throw** (how well he delivers it), apart from **the situation** and **his teammates**. How far we can go depends on the data, so the catalogue below comes first.
- **The CEO's method, the two-domain screen:** every stat gets two scores.
  1. **Does it follow the QB?** It repeats game to game and season to season, and it moves with him when he changes teams.
  2. **How much does it move his outcomes?** The CEO named CPOE. (A question below: CPOE alone, or EPA per dropback too?)

  A stat that scores on both is a candidate for a QB score or an input. A stat that scores only on the second belongs to his surroundings or to luck.
- **H129, high impact, no predictive power:** some measures move a QB's results a lot but don't forecast his future, because they belong to his teammates or to luck. The CEO's example is an interception that was really a receiver's drop.
- **H130, the conditional model:** a QB's future results are forecast better when his past results are read against his past teammates' quality (his receivers and his line). The difference between his results and what his teammates explain is his own part.

The odds for H129 and H130 are asked (Claude's are in `HUNCHES.md`).

## What we can measure: the catalogue (2026-11-27)

**The short version:** the choice and the throw can be told apart, but only from 2022 on. Before that, we see the throw's results and part of his surroundings.

| Years | What's there | What it lets us split |
|---|---|---|
| **2022-2024** (FTN charting; 2025 is the vault) | Every dropback hand-charted: which read he threw to, whether the ball was catchable, interception-worthy, dropped or contested, throwaways, out of the pocket, QB-fault sacks, blitzers and rushers | **Choice against throw against teammate**, play by play. Three seasons, so two season-to-season pairs, and few movers |
| **2018 on** (PFR; participation's coverage) | Bad throws, on-target throws, drops, times pressured, hurried and hit; the defense's coverage (man or zone, and which shell) on each pass | **Throw against teammate** (drops, bad throws), and the coverage he faced |
| **2016 on** (Next Gen Stats; participation) | Time to throw, aggressiveness (tight-window throws), depth against the sticks, tracking-based CPOE; on each play, pressure, routes and time to throw; receivers' separation and yards after the catch over expected | **The pressure he faced, his receivers' separation and YAC**, and his depth and timing |
| **1999 on** (play-by-play) | EPA, CPOE (from 2006), air yards and yards after the catch split, scrambles, sacks, interceptions, QB hits, the expected pass rate | **His results after the situation**; air yards against yards after the catch |

**By what each stat measures** (where PCF already knows whose it is, the finding is named):

| | Stats | Source, years | Whose, so far |
|---|---|---|---|
| **His choices** | Which read he threw to (first, second, checkdown, designed, scramble drill) | FTN, 2022+ | Not measured |
| | Throwaways; leaving the pocket | FTN, 2022+ | Not measured |
| | Aggressiveness (tight windows); depth against the sticks; intended depth | NGS 2016+; pbp | Depth is his (F21) |
| | Scrambles; time to throw | pbp; NGS and participation 2016+ | Time to throw partly his (F21) |
| | Sacks, and sacks he caused (QB-fault) | pbp; FTN 2022+ | Sacks are his (F20, F45) |
| **His throw** | CPOE (two versions: nflverse's from the throw's situation, NGS's from tracking) | pbp 2006+; NGS 2016+ | Partly his (F13), and it doesn't forecast completions (F16) |
| | Bad throws and on-target throws | PFR, 2018+ | Not measured |
| | Catchable balls; interception-worthy throws | FTN, 2022+ | Not measured |
| **His teammates** | Drops (two counts) | PFR 2018+; FTN 2022+ | Not measured |
| | Receivers' separation and cushion; yards after the catch over expected; contested balls; created receptions | NGS 2016+; FTN 2022+ | Separation and YAC: not measured for QBs |
| | Pressure, hurries and hits; the line's pressure over expected | participation 2016+; PFR 2018+ | Pressure is half his and half the team's (F33); the line's is the line's (F10) |
| **The defense and the scheme** | Coverage (man or zone, the shell); box count; rushers and blitzers | participation 2018+; FTN 2022+ | Not measured |
| | Play action, RPO, screens, motion, no-huddle, shotgun; formation and personnel | FTN 2022+; pbp; participation | The offense's shotgun and no-huddle are the team's (F125) |
| **The situation** | Down, distance, field position, score, win chance, the expected pass rate | pbp 1999+ | Context-live's expectation takes it out |
| **His results** | EPA per dropback; completions, yards, touchdowns, interceptions; first downs; success | pbp 1999+ | EPA per dropback partly his (F13); thrown touchdowns over expected weakly his (F65) |

**What PCF has built on top:**
- **context-live and context-retro:** each play's expected EPA and completion from the situation (and, after the season, the pressure and the box);
- **skill-over-expected's trait table:** a QB's sacks per dropback and per pressure, depth, time to throw and CPOE, each pulled by stabilization's k;
- **VOE:** a QB's plus-minus from the 22 on the field.

**The limits:**
- **The richest split has 3 seasons** (2022-2024), so "follows him from team to team" will rest on a few dozen movers. 2016-2021 can check the parts that exist there.
- **The other options he had aren't visible.** "Which read he threw to" is the nearest thing to his decision; we don't see whether a better read was open.
- **Hand-charted flags are judgment calls.** "Interception-worthy" and "catchable" are a charter's opinion, and charters may differ across seasons.

## More analogies (the CEO asked for more)

- **Golf's strokes gained** (for H129). A round is split into off the tee, approach, around the green and putting, each against what a tour player averages from the same spot. Putting swings a week's score the most, but it barely repeats from year to year. Ball striking repeats and forecasts next season. **High impact, little prediction:** the shape of H129. The QB version: interceptions and yards after the catch may be his putting, and depth and sacks his ball striking.
- **Fund managers: alpha against the market** (for H130). A fund's return is split into what its exposures earned (the market, small companies, value stocks) and what's left, its alpha. Most of a good year is exposure, and most alpha doesn't repeat. **The CEO's conditional model is a factor model:** his teammates are his exposures, and what's left after them is his own part. The finance lesson is that what's left often repeats less than the raw returns.
- **Adoption studies** (for the screen's first domain). Twin and adoption studies tell nature from nurture by asking whether a trait follows the biological parents or the adoptive home. **A QB who moves is the adoptee:** a stat that stays with him is his; one that takes his new team's level is the team's. It's the "movers keep" test PCF already runs (F13, F20), and it's why we need movers.
- **Hockey goalies: goals saved above expected.** Save rate is judged against each shot's quality (distance, angle, rebound), so a goalie behind a bad defense isn't blamed for its chances. Even so, goalie talent is notoriously hard to read in a season: most of the spread is the shots. **For QBs:** the conditional model can only work if teammates' quality is measured well. If it isn't, his part is just noise with a new name.

## What the CEO is asked (before the methods)

1. **Do H129 and H130 read right as worded?** Edit freely.
2. **Your odds for each** (a percentage, and a size if you have one).
3. **The screen's second domain: CPOE alone, or EPA per dropback too?** CPOE is partly the receivers' (separation and drops move it, F13), so a stat that moves CPOE may still be a teammate's. EPA per dropback is closer to what wins games and what the yardstick and the market read.
4. **Which years:** the 2022-2024 charting (the full split, few seasons), 2016-2024 (more seasons, a partial split), or both, with the charting as a check?

## The CEO's answers (2026-11-27)

The CEO: "H129; 70%. H130; 45%. Both hunches are good as written. The screens second domain should be both epa per dropback and cpoe. We should use 2016-2024 as the years"

1. **H129 and H130 stand as worded** (and as read above).
2. **The odds:** H129 70% (Claude 85%), H130 45% (Claude 35%). No sizes given. Both are in `HUNCHES.md`.
3. **The screen's second domain is both:** how much a stat moves his EPA per dropback, and how much it moves his CPOE, scored apart.
4. **The years are 2016-2024** (2025 stays the vault). **Read as** (a technical call, for veto): the window is 2016-2024, and a stat that starts later is screened on the years it has: PFR's bad throws and drops and participation's coverage from 2018, FTN's charting 2022-2024. Each stat's row says its years and its sample, so a charting stat's wider range is visible beside the rest.

**What the data gives in that window** (counted 2026-11-27, regular season):
- **About 20,000 dropbacks a season.** CPOE exists on 84-90% of them (not on sacks or throwaways), pressure and time to throw on 88-100%, and coverage on 89-100% from 2018.
- **About 535-575 QB games a season in Next Gen Stats, and 640-706 in PFR.** Receivers' separation covers about 1,300-1,470 receiver games a season.
- **317 QB seasons with 200+ dropbacks, 204 back-to-back pairs, and 33 movers** (a different main team the next season; 2 to 6 a season). **Team to team rests on 33 QBs.** A 100-dropback floor adds more movers, but noisier ones; the screen reports both floors.

## What we expect

**The frame: FIP for quarterbacks.** The screen should sort his stats the way baseball sorted a pitcher's: a short list he owns and a longer list that belongs to his fielders and to luck.
- **What it feeds:** team-efficiency and Elo (a rating that knows who's at QB), player projections and the yardstick's passing board, and betting when a backup starts.
- **What it overlaps:** skill-over-expected's trait table (sacks, depth, time to throw, CPOE, pulled) and VOE's plus-minus.
- **What it shouldn't redo:** it reads those traits as inputs instead of re-estimating them. What it adds is the stats nobody has screened (bad throws, drops, YAC, the read, interception-worthy throws, coverage faced) and one score that puts them together.

**The results we expect, in plain units:**
- **Follows him:** sacks per dropback, depth and scrambles repeat best (0.5+ season to season) and movers keep most of it. CPOE and EPA per dropback sit in the middle (about 0.4, movers keep a third to a half). Interceptions, YAC and drops repeat least (under 0.2).
- **Moves his outcomes:** interceptions, sacks and YAC move his game EPA per dropback the most. Bad throws, catchable balls and the receivers' separation move CPOE the most.
- **The corners:** YAC and interceptions land in "matters but not his", H129's corner. Sacks and depth land in "his and matters". The read he threw to lands in "his but small" (three seasons, few throws a game).
- **The score:** a score from the stats that pass both domains forecasts his next season's EPA per dropback better than his own pulled EPA per dropback, by about +3% of the squared error (80% 0 to +7%).
- **The room** (the noise ceiling): a season of EPA per dropback repeats about 0.45, so about 20% of its spread is forecastable from last season at best. Any gain will be small against that room.

## Ways to test (for the CEO's pick)

**The noise ceiling comes first, whichever methods run:**
- **Split halves:** odd games against even games of his season, for EPA per dropback and CPOE.
- **The hindsight oracle:** his true next-season rate, read through that reliability.
- **The fitting noise:** seeds and row order.

**The target for the forecast tests** (a technical call, for veto): his next season's EPA per dropback over context-live's expectation, among QBs with 200+ dropbacks, walk-forward (fit through season s, forecast s+1, for 2018-2024). **The baseline** is his own pulled EPA per dropback. **The obvious-input check:** every gain is also read beside his pulled CPOE and sack rate, the two traits most likely to carry it already.

### Method 1: the two-domain screen (the CEO's method)

**What it does:** every stat (about 30 QB-level rates from pbp, NGS, PFR, participation and FTN, each over its expectation where context-live has one) gets two scores.
- **Domain 1, does it follow him:**
  - split-half reliability within a season;
  - the season-to-season repeat for stayers;
  - movers' repeat over stayers' (the share kept);
  - stabilization's k (how many dropbacks it takes to settle).
- **Domain 2, does it move his outcomes:** its share of the spread of his game EPA per dropback, and apart, of his game CPOE. Each is read alone and beside the other stats, out of fold by season.

**What it gives:** a map with four corners: his and matters (the score's inputs), his but small (traits kept, per `CONSISTENCY.md`), matters but not his (H129's corner), and neither (noise).

**H129's test:** a stat in H129's corner, at its rule (5%+ of the spread of game EPA per dropback, repeat under 0.15, movers keep under 25%). Then the pay test: his EPA per dropback with those plays taken out ("cleaned") against the raw rate, on the target.

**Assumes:** that a stat's repeat and its impact are enough to judge it. Linear shares of the spread can miss a stat that matters only in some situations.

**Costs:** under a session.

### Method 2: the factor model (H130, fund alpha)

**What it does:** splits his season into what his teammates explain and what's left.
- **His teammates' quality is measured without him,** or it would be him again:
  - his receivers' separation and YAC over expected (tracking, NGS);
  - his receivers' drops and catch rate over expected on other QBs' throws, where they have them;
  - his line's pressure over expected (context-retro), and the run game's EPA a carry.
- **His part:** his EPA per dropback (and CPOE) regressed on those, by season. The residual is his alpha.

**H130's test:** next season's forecast from his pulled alpha plus his new teammates' quality (last season's numbers, known by kickoff), against his pulled raw rate. All QBs, and movers apart.

**A one-step version beside it:** a play-level ridge with crossed terms for the QB, the targeted receiver, the line (team-season) and the defense, over context-live's expectation. It fits his part and his teammates' at once, the way QBR splits credit and VOE's plus-minus does, but on the targeted receiver rather than all 22.

**Assumes:** that teammates' quality can be measured without the QB. Separation and YAC are partly the QB's (timing, placement), so some of his talent may be taken out as "teammates" (the goalie warning).

**Costs:** about a session.

### Method 3, the exploratory one: a latent ability model (psychometrics' item response theory)

**What it does:** treats every dropback as a test question.
- **Each flag is a scored answer:** sacked or not, scrambled, threw past the sticks, on-target, a bad throw, completed, an interception, and from 2022 the read and interception-worthy.
- **Each question's difficulty** is set by the situation, the pressure and the coverage.
- **The model finds a few hidden abilities for each QB** (two or three dimensions) that best explain his answers, the way a school test finds reading and maths ability from many questions. The CEO's choice and throw would show up as two dimensions, if the data has them: one loading on depth, sacks and throwaways, one on on-target, bad throws and CPOE.

**What it adds over methods 1 and 2:**
- it doesn't decide in advance which stat is a "choice" and which a "throw": the data sorts them;
- each ability has its own uncertainty, so a QB with 80 dropbacks gets a wide range by construction.

**Its test:** do the abilities repeat better than the stats they're built from, and does the forecast from them beat method 1's score on the target?

**Assumes:** that the answers on a dropback are independent given his abilities and the difficulty (they aren't fully: a sack and a scramble exclude each other), and that abilities are steady within a season.

**Costs:** a session or more. A fit over about 180,000 dropbacks takes minutes per number of dimensions, and choosing that number needs several fits.

**Rule k's simpler side:** method 1's score (a lasso of the screened stats) is the simpler model. Methods 2 and 3 must beat it clearly, or it ships.

## After the exploration: the CEO's questions and readings (2026-11-27)

**The CEO:** "Did you include defensive strength, pace, and rushing efficiency when you tested h129 and h130? Yes cpoe and yac should stay with the team because those are strongly associated with receiver performance."

- **The CEO's reading (a football call):** CPOE and yards after the catch belong to the team, because they follow the receivers. The screen agrees: CPOE keeps 13% for movers at the 200 floor (I198 checks the 100 floor's 77%), YAC over expected keeps none, and receivers' separation keeps 37%.
- **What the tests controlled for:**

  | | Defensive strength | Pace | Rushing efficiency (the team's run game) |
  |---|---|---|---|
  | **H129** (method 1) | no: the outcome is EPA over the situation's cell (down, distance, field, score) only. The screen had what defenses did (man coverage, blitzes, the box), not how good they were | no | no (only his own scrambles) |
  | **H130** (method 2's factor model) | yes, on his past season (opponents' EPA per dropback allowed to other teams); **left out of the forecast for the new season**, though the schedule is known by kickoff | no | yes: designed-run EPA a carry, the strongest factor (r 0.40) |
  | **H130** (the one-step ridge) | yes: a term for each defense (team-season) on every play | no | no |

- **Proposed re-test, odds asked:**
  - **H129 with the controls:** each stat's share of game EPA per dropback read after the opponent's pass defense, the game's pace (plays and seconds a play) and his team's designed-run EPA; and each stat's repeat read on opponent-adjusted rates. Claude: 20% that a stat then meets H129's rule (interceptions' 0.19 repeat for stayers is the blocker, and schedule strength barely repeats); about 0 change to the pay test (80% -2% to +2%).
  - **H130 with the controls:** the forecast adds next season's schedule strength (opponents' last-season pass defense), his new team's pace and its run game. The ridge adds the run game and pace as play-level terms. Claude: 30% that one of them then beats his pulled EPA clearly; about +1% (80% -1% to +3%).

## The CEO's closings and product rule (2026-11-27)

**The CEO:** "H129 held. H130 failed. You can draft the brief now. Yes interceptions stay in his rate but aren't his skill as a product rule."

- **H129 held** (by its rule with the CEO's controls), and **H130 failed** (a tie). Both are closed in `HUNCHES.md`.
- **The product rule:** interceptions stay in a QB's rate (taking them out made every forecast worse), but they are **not shown as his skill.** On his card they appear as luck, beside the stats that are his.

## The CEO's answers on the draft (2026-11-28)

**The CEO:** "1; yes I approve. 2; yes the brief should add value in points to his team. 3; agree as is. 4; qb talent build will run when I give the go."

- **The target is approved:** next season's EPA per dropback, with the rest of this season's as the second target.
- **His value in points to his team is added** as an output, checked against the market (below, and I199).
- **The brief is agreed as drafted,** with only that addition.
- **The build runs on the CEO's go,** not before.

## The fifth look's changes (2026-11-28, agreed)

**The CEO, 2026-11-28:** "1; agree all five. Yes we can treat separate runs and passes as a hunch with 60% confidence. 3; the build should retest on 2006 onward. Yes it can trigger after aging tonight." All five are written into the brief below. Separating runs and passes is now the CEO's hunch H136 (60%, given after the fifth look's result, scored apart), and the build re-tests designed-run efficiency on 2006 onward.


The CEO, 2026-11-28: "I would love to try those four methods, why not try them now in the exploration? No odds these will be your ideas. Yes I think we will need to include designed runs. We should separate runs and passes for quarterbacks. Yes we can add the next game as a target." The results are in `EXPLORATION.md` ("The fifth look's results"). The brief below changed in five places:
1. **The next game is a target** (the CEO's call): the in-season update is scored on the next game's EPA per dropback (QB games with 15+ dropbacks, weighted by dropbacks) and on the rest of the season.
2. **The in-season update becomes the play-by-play rating with the opponent (I224):** +2.7% on the next game over the brief's update, and +0.7% (clear) over its simpler side, the pooled rate (I221, δ 0.5) plus the opponent's allowed rate. The build re-fits its drifts walk-forward from 2006.
3. **The next-season ladder adds the rating at season end** as a rung beside the credit split (a tie here, +3.3%), re-tested on 2006+.
4. **Designed runs, apart from passes (the CEO's call):** his card shows his passing rate, and his designed runs a game (his and his scheme's) with the league's QB-run premium. His designed-run efficiency is shown at the league's level, since no QB spread shows in it.
5. **His value in points adds a running part:** (his designed runs a game less a replacement QB's) times the QB-run premium (about +0.09 EPA a carry), beside the passing part.

Closed (Claude's ideas): the clean/pressured split (I222), capped plays (I223) and separate run and pass pulls (I225).

## The brief (agreed 2026-11-28, with the fifth look's changes)

The build starts from this section, `EXPLORATION.md` (its Results, the fourth look and the technical calls), decision 0055 and the registry, and nothing else. It runs at night in the build session.

### The question

For every QB, before each game and before each season:
- **how good is he, per dropback,** with a range that knows how much we've seen of him?
- **what will his EPA per dropback be next season,** given his new teammates, schedule and offense?
- **which parts of his play are his** (he carries them to a new team), and which belong to his teammates, his opponents or luck?
- **what is he worth in points to his team,** against a replacement QB, a game and a season?
- **what will he do in the next game,** given the defense he faces?
- **what does he add as a runner,** apart from his passing (designed runs)?

### Why it matters

- **The QB is the one player whose value shows up everywhere.** VOE's QB plus-minus repeats when nobody else's does, a starter change is the roster change that moves a team's forecast (F5), and the market prices it (F7, F50).
- **Downstream experts need a QB that's measured once:** team-efficiency and Elo (a rating that knows who's at QB), the yardstick's passing board and player projections, and betting when a backup starts.
- **The map answers questions the forecast can't.** A user asking "is his CPOE his?" or "will his sacks follow him?" gets an answer with a number behind it.

### Terms

- **EPA over the situation:** a dropback's EPA less the season's league mean in its cell (down, distance in four bands, field in four zones, score in three states). Context-live has no EPA edition, so this stands in.
- **Pulled EPA per dropback:** his rate pulled toward the league by stabilization's shrink (n / (n + k)), then by the second pull's slope fit on earlier seasons (`pcf.validation.stabilize`).
- **Opponent-adjusted:** a rate less the average, over his games, of how far each opponent's allowed rate (to other teams) sits from the league.
- **A mover:** a QB whose main team (most dropbacks) changes between seasons.
- **The map:** each QB stat's two scores, "does it follow him" (split halves, stayers' and movers' repeat, the share movers keep) and "does it move his outcomes" (its share of game EPA per dropback and of game CPOE). These place it in one of four corners.
- **The style ability:** the one latent ability item response theory found from eight answers on each dropback. It runs from a scrambler (scrambles, deep throws) to a pocket distributor (quick throws, and the sacks of a QB who holds the ball in the pocket).
- **The credit split:** a play-level ridge with terms for the QB, the targeted receiver, his offense (team-season) and the defense (team-season), heavily shrunk. His term is his part.
- **Replacement level:** the average pulled EPA per dropback (as known before kickoff) of QBs in their backup starts, from earlier seasons only. A backup start is a game whose QB (most dropbacks) isn't his team's usual starter (most dropbacks in its earlier games that season; for week 1, last season's).
- **Value in points:** (his pulled EPA per dropback less replacement level) times his team's expected dropbacks a game (last season's dropbacks a game, then this season's so far, shrunk toward last season's). It is in points a game, and times 17 for a season. EPA is already in points, so no conversion is needed.
- **The play-by-play rating (I224):** an Elo-like rating with Kalman's variance (like Glicko). Each QB game's EPA per dropback over the situation is his talent plus the defense's allowed level plus noise. Both drift as random walks, a little between games and more between seasons, and both are updated after each game from the miss, by their shares of the variance.
- **A QB designed run:** a run play (not a dropback, not a kneel) whose rusher has 50+ dropbacks that season. Its EPA is taken over the season's mean for all runs in its situation cell.
- **The QB-run premium:** the league's average designed-run EPA a carry for QBs over all runs in the same cells (about +0.09, 2016-2024).
- **The next-season context:** his new team's receivers (their last-season catch over expected and YAC, by last-season targets), its line (quick pressure) and run game, its pace, and his schedule's strength (next season's opponents at their last-season EPA per dropback allowed).

### Builds on

- **The exploration** (`EXPLORATION.md`, the four looks):
  - the baseline removes 18% of next season's spread;
  - the map, and the style ability;
  - nothing combined beats his pulled EPA (the lasso -9% to -15%);
  - the leads: the credit split +2.6% to +3.3%, and the next-season context beside his EPA +4.4% (-1.1% to +9.2%), both ties;
  - H129: interceptions don't repeat once the schedule is out, and taking them out costs 2.0%.
  - the fifth look: for the next game the rating with the opponent gains +2.7% over the plain update, and +0.7% over the pooled rate plus the opponent's allowed rate; for next season the rating ties (+3.3%); designed runs a game repeat 0.93 and their efficiency shows no QB spread.
- **Stabilization:** k, the shrink, the second pull and the posterior range (`pcf.validation.stabilize`, decision 0052).
- **Skill-over-expected:** the QB trait table (sacks per dropback, depth, time to throw, CPOE), read as inputs, not refit.
- **Context-retro:** the after-pressure part of sacks (F40, F45). From 2023, a QB's whole sack rate stands in.
- **VOE:** the QB plus-minus (repeats 0.40), read beside the credit split, not merged.
- **Code:** `explore/data.py` (the dropback table, QB games and seasons), `common.py` (pairs, the pull, the walk, the gain) and the four looks. The logic moves into the package (`pcf.experts.qb_talent`); the scripts stay as exploration.
- **Already tried, not to redo:**
  - a lasso of the screened stats, or of all stats;
  - one stat at a time beside his EPA;
  - cleaning interceptions or YAC out of his rate;
  - alpha from a factor model alone;
  - latent abilities as a forecast;
  - play-level pace in the credit split;
  - pace as seconds a snap (0.1% of game EPA);
  - his clean-pocket and pressured rates mixed by his line's pressure share (I222, worse);
  - capped plays (I223, a tie);
  - pooling seasons for next season, with the weight chosen walk-forward (I221, a tie on 2016-2024; the rating carries pooling in the build).

### Assumptions

- **Next season's EPA per dropback is the right target** (the CEO, 2026-11-27: "next epa per dropback is a great target"). The in-season update is scored on the next game (the CEO, 2026-11-28: "Yes we can add the next game as a target") and on rest of season.
- **The situation's cell is enough for the expectation.** An offense that sets up easy situations isn't adjusted beyond it (a stated limit).
- **More seasons help the richer rungs.** Fits start in 2006 (play-by-play has targeted receivers and CPOE from then), so the credit split and the context get about three times the training pairs the exploration had.
- **Who starts is known by kickoff,** so a value for the game's actual starter is fair to use against the closing spread (the close is set with the starter known).
- **The schedule and his new team are known by kickoff.** A trade or a signing after the season's first week is a stated limit, and who is on his team is read from his team in the season's first game, not from the season's targets (the exploration's small leak). A receiver who joins later in the season isn't counted.

### Goals and the ladder (rule k: a tie goes to the simpler rung)

**Next season's EPA per dropback** (QBs with 200+ dropbacks the season before; 100+ as a second reading):
1. **The baseline (the simpler side of every tie):** his pulled EPA per dropback, with stabilization's posterior range.
2. **The next-season context:** rung 1 plus his new team's receivers, line, run game, pace and his schedule, each with one weight fit walk-forward.
3. **The credit split (I196):** his ridge term, pulled by the second pull, with the penalty from an inner walk on a grid that reaches past where its gain flattens.
4. **Rungs 2 and 3 together.**
5. **The rating at season end (I224):** a rung beside the credit split, re-tested on 2006+ (a tie in the fifth look, +3.3%, and -10.5% for movers, since it carries his old team's offense). It is kept only if it beats rung 1 clearly.
6. **Trees are not planned:** with about 30 pairs a season there's nothing for them to find that a weight can't. They run only if rung 4 beats rung 1 clearly, as a check.

**The in-season update (the next game and the rest of the season):**
1. **The simpler side:** the brief's first update (the shipped rung's season-start value, then this season's dropbacks through the same shrink).
2. **The pooled rate plus the opponent (I221):** this season's earlier dropbacks and the two seasons before, weighted 1, 0.5 and 0.25 (δ chosen walk-forward), shrunk by k, beside the opponent's pooled allowed rate. It is the simpler side of rung 3's tie.
3. **The play-by-play rating with the opponent (I224):** his pre-game rating plus the defense's, its drifts re-fit walk-forward from 2006 (the fifth look chose them on 2016-2017). It ships if it beats rung 2 clearly.
- **Scored on:** the next game's EPA per dropback (QB games with 15+ dropbacks, the squared error weighted by dropbacks) and his EPA per dropback over the rest of the season. The rating's range comes from its variance.

**His value in points (an output, checked against the market; the CEO, 2026-11-28):**
- per QB before each game and each season, with a range from his true-talent range;
- **the market check (I199):** across 2006-2024's regular seasons, every team's closing spread is fit on home field, team-season and opponent-season terms, plus the difference between the starting QB's value and the usual starter's (and the same for the opponent). The team-season terms take out the team, so the QB term is read from starter changes within a season. Its slope is the market's points per point of our value: **1 means our points are the market's.** The same fit on the actual margin is a second reading;
- **a running part** (the CEO, 2026-11-28): (his designed runs a game less a replacement QB's) times the QB-run premium, beside the passing part. If the build finds a QB spread in designed-run efficiency on 2006+ (H136), his pulled run rate replaces the premium;
- it is an output, not a rung: it uses the shipped rung's rate, and its check doesn't decide what ships.

**The map and the style ability (outputs, not forecasts):**
- every stat's two scores and its corner, refreshed after each season, with intervals and both floors;
- the style ability per QB season, with its range;
- **designed runs, apart from passes (the CEO's call):** his designed runs a game (his and his scheme's: stayers 0.93, movers keep 41%), and his designed-run efficiency at the league's QB-run premium unless H136's re-test finds a spread.

### Tests (walk-forward; fits from 2006; test seasons 2016-2024; the earlier-seasons check on 2010-2015, W14; the 2025 vault once, at the end)

- **The expert's bar:**
  - the shipped rung beats a shuffled null (QBs' t-1 values shuffled among QBs the same season, 19 copies) and the league average, with QBs resampled;
  - each rung above 1 is kept only where it beats the rung below clearly (a 90% interval clear of 0);
  - movers are reported apart.
- **The no-noise target (approved by the CEO, 2026-11-28: "1; yes I approve"):** next season's EPA per dropback (over the situation), the squared error weighted by dropbacks, 2016-2024. The rest of the season's EPA per dropback and the next game's (the CEO, 2026-11-28) are the in-season update's targets.
- **Gains per season** (W13): every rung's gain for each test season.
- **Ranges:** his true-talent range's 80% coverage of next season's rate within 75-85%, for starters and for QBs with under 300 dropbacks.
- **Downstream:** the shipped rating as an input to the yardstick's QB passing yards (next season and next game), against 19 copies. Team-efficiency's offense rating beside the QB rating, on the margin after a starter change (I54's lag, I68's first games).
- **The map's checks:** **I198** (do CPOE and EPA follow a mover, with 2006-2015's movers added) settles the two unsettled corners. H129's interceptions are re-read on 2006-2024.
- **Football sanity:** the top and bottom 10 QBs each season, and the style ability's scramblers and pocket passers, read against reputation.
- **Ideas tested in the build** (W17; odds in `IDEAS.md`):
  - **I196:** the credit split, with the next-season context;
  - **I197:** the style ability as a feature for next season's sack rate, QB rushing yards and his team's pass rate over expected;
  - **I198:** do CPOE and EPA follow a mover;
  - **I199:** his value in points against the market's spread (the slope's 90% interval, from team-seasons resampled; test seasons and the earlier seasons reported apart);
  - **I221 and I224:** the pooled rate and the rating, on the next game and as the rating's next-season rung, from 2006;
  - **H136 (the CEO's, 60%):** designed runs apart from passes, re-tested on 2006 onward (the CEO: "the build should retest on 2006 onward"): designed-run EPA a carry's split half and repeat at 20+ and 10+ carries, his pulled run rate against the league's premium, and separate against together on next season's EPA per play.
- **Fitting ideas not run:** I51 (a probable starter, N1) and I54, I68 and I85 (after a QB change, N4) stay in their batches. They need the rating this build ships, and the build's report lists them with that reason.
- **Leakage:** every model's checks run (rule c). The next-season context uses only what's known by the season's first kickoff.

### Inputs and outputs

- **Cadence: in season** (rule m), plus a season-start value. It updates after each game.
- **Inputs:**
  - play-by-play (dropbacks and designed runs, EPA, CPOE, air yards, YAC and its expectation, the targeted receiver), 2006 on;
  - participation (pressure, time to throw, coverage), 2016 on, for the map only;
  - NGS, PFR and FTN, each from its first season, for the map only;
  - `team_game.pace` (pace, no-huddle) and the schedule;
  - stabilization's k and second pull;
  - skill-over-expected's trait table.
- **Outputs, saved as walk-forward history in the standard schema:**
  - **per QB, before each game and each season:** his true-talent EPA per dropback (q10, q50, q90), his next-season forecast (the shipped rung) and, if it ships, his credit-split term;
  - **per QB, before each game and each season:** his value in points against a replacement (a game and a season, q10, q50, q90; passing and running parts), and the replacement level used;
  - **per QB game:** his pre-game rating and the opponent's, with ranges (the in-season update);
  - **per QB season:** his designed runs a game and the run part of his value;
  - **per QB season:** the map's stats with their corners, and the style ability with its range;
  - **interceptions shown as luck:** his interception rate sits in the luck corner of his card, not among his skills (the CEO's product rule).

### How it will be used

- **Team-efficiency and Elo:** a QB-aware offense rating when a starter changes (I54, I68).
- **The yardstick and player projections:** passing yards and touchdowns, through his rate and his style.
- **Betting:** backup starts (his value in points against the market's move), and season-long QB props (passing yards, interceptions as luck).
- **Reports:** his card, which shows what's his and what isn't.

### Plan

- **The data and the map** (the exploration's code into the package, fits from 2006).
- **Rungs 1 to 5, then the in-season update (its three rungs, on the next game and the rest of the season) and the ranges.**
- **Designed runs (H136's re-test on 2006+).**
- **His value in points, and the market check (I199).**
- **The ideas:** I196 is rungs 3 and 4, I224 rung 5 and the in-season update, I221 its simpler side; then I197 and I198.
- **Downstream, the vault, the results one-pager.**
- **About one night, perhaps a little more** with the rating's walk-forward fits from 2006. The trees' check and the 100 floor run only if time allows.
