# referee-crews: what a game's crew changes

> **Status:** parked (2026-12-07; the CEO: "Yes we can park this expert for now"), after the exploration (EXPLORATION.md): H183-H188 closed failed; findings F580-F584. Kicked off 2026-12-07 in the strategy chat (the CEO: "Let's revisit the referee crew expert kickoff"). The usual way, the analogies and the data menu (W30) came first. The CEO's hunches H183-H188 are below, word for word. The odds for H186 and the meaning of "mixed effects" in H187 are still to come. Then the methods and the success tests.

## Why now

- **The data is ready and free.** `load_officials` has every game's crew from 2015 on, and the play-by-play has every flag. Neither has been read by a project yet.
- **It's known before kickoff.** Crews are assigned about two days before the game (`docs/DATA_SOURCES.md`), so a crew input can feed the in-season experts and the betting side (totals).
- **Two ideas wait here:** I414 (a crew owns a game's penalties; homed in `game-simulator`, checked here as the backlog look) and I585 (a crew's flag rate moves receivers' yards; retro 8's long shot).

## The usual way

Analysts (Football Zebras, the betting sites, academic papers) count each referee's flags a game, often by type (holding, pass interference, false start). They compare each referee to the league and check whether the count repeats season to season. Bettors use a crew's lean on totals ("overs with this crew") or on home teams. Careful work shrinks the rates hard, because about 16 games a season is a small sample. The usual finding: a crew's flag count is partly real, but it moves totals only a little.

## Two analogies to think with

1. **Baseball's home-plate umpires.** Each has a strike zone of a known size, and it shows in walks, strikeouts and runs. Baseball measures the zone against pitch tracking, which separates the umpire from the pitchers. We have no tracking, only the flags each crew threw.
2. **Graders marking exams.** A strict grader lowers every score a little. But a grader's effect shows only when the same kind of student meets different graders. Here, the same teams meet different crews.

## The data menu (W30)

**Officials** (`load_officials`, on disk):
- Every game, 2015-2025, regular season and playoffs, 267-285 a season.
- Columns: game id, official name, position (referee, umpire, down judge, line judge, field judge, side judge, back judge, plus replay officials and alternates), jersey number, season, week.
- 17 referees a season, 28 different ones from 2015 to 2024. Seven worked all ten seasons.
- **Crews are stable:** within a season, a referee works with the same umpire 89% of the time.
- Known 2 days before kickoff.
- **A quirk:** some referees carry two ids over the years, so they are joined by name.

**Penalties in the play-by-play** (2015 on, every play):
- Columns: penalty, type, yards, team, player, whether it gave a first down, the drive's penalty yards, replay or challenge and its result.
- About 12.8 flagged plays a game (2024). The most common are false start and offensive holding (about 700 each in 2024), then DPI (315), unnecessary roughness, defensive holding, delay of game and offside.
- About 22 drives a game. Roughing the passer: about 118 calls a season. 376 team-games had 2+ DPIs in 2018-2024.

**Participation** (after the season): time to throw and pressure on dropbacks from 2016; man or zone and the coverage shell from 2018.

**Context we already have:**
- From the schedules: home and away, roof, surface, the spread and total lines, kickoff day and time.
- Each team's own penalty habits.
- Our experts' forecasts on the yardstick boards, Elo, and environment's total.

**What free data can't see (W26):**
- No-calls, and flags picked up (the play text may hold some).
- Which official threw the flag.
- The league's points of emphasis, except through the rates.
- How crews are graded, except through who works the playoffs.

## The CEO's hunches (2026-12-07, word for word)

> "I am 20% confident that playcalling tendencies change after multiple pass interference calls or after other rare fouls are called. I would expect that a defense would play more zone coverage if they have been called for pass interference twice in a game. I am 10% confident that a quarterback will throw faster after a roughing the passer has been called on the defense. I am 30% confident that flags per drive more than what the referees' flags per drive average is more consistent than just the offense's or defense's flags per drive. I think we can also measure the flags over expected for the referees, which will predict flags next game better than the actuals. I am 25% confident that the tendencies for flag calling in different categories like false start, personal foul, roughing the passer, or on certain plays like rushes or plays that last longer will show mixed effects when predicting the next game's totals and yards per play when paired with elo. I am 30% confident that crews that call less personal fouls and aggressive fouls will be correlated to stronger defensive games."

| # | The claim | Kind | Data wall (W26) | The CEO | Claude (the exact claim first) |
|---|---|---|---|---|---|
| H183 | After two DPIs (or other rare fouls), a defense's calls change for the rest of the game, toward zone | Claim, conditional (2+ calls) | Man or zone: participation 2018-2024, after the season. A retrospective claim | 20% | 15%, about +3 points of zone rate (80% −2 to +8) |
| I593 | (H183's plain twin, Claude's idea) each DPI moves the coverage, no threshold | | As H183 | | 20%, about +1.5 points a call (80% −1 to +4) |
| H184 | After roughing the passer on the defense, the QB throws faster | Claim | Time to throw: participation 2016-2024, after the season | 10% | 10%, about −0.03 s (80% −0.12 to +0.06) |
| H185 | A team's flags a drive over its referees' average repeat better than its raw flags a drive | Method | Observable | 30% | 25%, about +0.03 of r (80% −0.02 to +0.08) |
| H186 | Referees' flags over expected (given their teams) predict their next game's flags better than their actual flags | Method | Observable | 30% | 40%, about 2% of the squared error (80% −1% to +6%) |
| H187 | Category tendencies (false start, personal foul, roughing; runs, longer plays) show mixed effects (mixed results: some help, some don't; the CEO, "2a") on next game's total and yards a play, beside Elo | Claim | Observable, and known 2 days before kickoff | 25% | 15% that at least one category clearly adds while others don't; about +0.1% (80% −0.1% to +0.4%) |
| H188 | Crews that call fewer personal and aggressive fouls go with stronger defensive games | Claim | Observable | 30% | 20%, about −0.03 yards a play per sd (80% −0.10 to +0.03) |

**From the backlog (checked here):** I414 (a crew's overall flag rate repeats and moves plays and the total; Claude 75% it repeats at r 0.3+, 20% it pays), which is H187's plain claim. I585 (a crew's flag rate moves receivers' yards; 10%).

## What we expect (W16)

**A crew is like the weather.** It is known before kickoff, it's real, and it nudges both teams the same way by a small amount. Like environment's weather tax, it should feed the totals and `game-simulator` beside Elo, not a team's strength. It overlaps environment's total and the teams' own penalty habits, and it shouldn't redo either: a crew is measured against the teams it had.

The results we expect, in plain units:
- A crew's flag rate repeats season to season at about r 0.3-0.5 (I414), less than a team's own rate does.
- Crew inputs add 0.0% to 0.1% to next game's total or yards a play: mostly ties.
- Reactions within a game (H183, H184, I593) are mostly null. A flag changes the next few snaps, not the defense's plan.

## How to test it: three ways (the CEO picked all three, 2026-12-07: "All three methods please")

1. **Simple: shrunk rates and before-and-after.** Each crew's and team's flags a drive, to date, shrunk toward the league. Consistency comes from split halves and season to season. A within-game reaction is measured as the same defense or QB after the call against before it, minus the same change in its games with no such call (a difference in differences, with score, quarter, down and distance held).
2. **Structured: flags as offense + defense + crew.** One additive model of each drive's flags, fit on earlier games only (W27): the offense's habit, the defense's habit, the crew and home. A crew's "flags over expected" (H186) and a team's "flags over its referees" (H185) are its terms in this model. The crew's category terms (H187) and its personal-foul term (H188) go to the yardstick beside Elo and environment's total (`score_input`, 19 copies), with selection inside the folds.
3. **Exploratory: the crew as a natural experiment.** Teams don't choose their crews, and the league assigns them. So a crew's past rate works like a coin flip that changes how many flags a game gets. Using it as an instrument (two-stage least squares) gives the causal effect of flags on the total and on defensive play, free of "bad teams draw flags and also lose". Within games, placebo events (a defensive holding call in place of a DPI or roughing) check that any reaction is about the call. **It assumes** crew assignment is unrelated to the teams' quality; the league claims this but doesn't publish its method. We check it by testing whether a crew's past rate predicts the teams' Elo (it shouldn't). **It costs** about half a session more than way 2, and the instrument may be weak, since a crew's pull is small.

## Pass rules (committed before any run, 2026-12-07; the CEO took them with the methods)

| # | Holds if | Data |
|---|---|---|
| H183 | Zone rate after a defense's 2nd DPI is above its own rate in matched situations in its other games, 90% interval above zero, and it isn't matched by placebo calls | 2018-2024 |
| I593 | Each DPI moves the later zone rate, 90% interval above zero | 2018-2024 |
| H184 | Time to throw after a roughing call is shorter than before it, beyond the same change in games without one, 90% interval below zero | 2016-2024 |
| H185 | The crew-adjusted team rate's season-to-season r beats the raw rate's, with the difference's 90% interval above zero (offense and defense each) | 2015-2024 |
| H186 | The crew's flags over expected beat its raw rate on its next game's flags (squared error), 90% interval above zero | 2016-2024 |
| H187 | At least one category clearly adds (90% interval above zero) to next game's total or yards a play beside Elo and environment's total, and at least one doesn't | 2016-2024 |
| H188 | The crew's personal-foul rate to date goes with lower yards a play and EPA a play for both offenses, beside the teams' expected, 90% interval clear of zero | 2016-2024 |

The 2025 vault stays closed. A tie goes to the simpler (way 1). The noise ceiling comes first: how much of a game's flags and total a hindsight crew term would remove.

## Open for the CEO

1. **H186's odds:** 30% (the CEO, 2026-12-07). **H187's "mixed effects":** mixed results (the CEO, "2a").
2. **Which ways to test:** all three (the CEO, 2026-12-07). The pass rules stand as drafted. **Extra pass rule for way 3:** the instrument counts only if the crew's past rate doesn't predict the teams' expected total or margin (balance, 90% interval covering zero) and its first stage is strong (F above 10). Otherwise way 3 is reported as uninformative and the verdicts rest on ways 1 and 2.
