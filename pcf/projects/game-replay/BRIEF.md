# Game replay: what each team earned and what bounced its way (was: game script)

> **Status:** kickoff, 2026-11-30 (the CEO: "Game script please"). The usual way and two analogies are below, with what PCF already has. The CEO saw three versions on 2026-12-01 (below, word for word), with Claude's reading of each; the CEO chose version 1 and gave five hunches (H158-H162) on 2026-12-01. Methods, the frame and pass rules are drafted below. Named **Game replay** (`game-replay`, was `game-script`) by the CEO the same day ("So A, option A"); the exploration started the same day ("yes, please start the exploration with those methods") and ran 2026-12-01 (`EXPLORATION.md`: GO by the rule, but H158, the expert's own claim, proposed failed). The CEO chose the direction the same day: the game simulator's engine, the pre-game replay with its cone calibrated (below, word for word). The build was agreed the same day and runs tonight after the other builds. The CEO's hunches H163-H165 (the risk of a call by the score) are recorded below; they're tested in night batch N7. The branch keeps its name, `pcf/game-script`.

## Why now

- **Everything it reads is built:** Elo, team-efficiency and pace are done. Environment, qb-talent and the closing lines (spread and total) are there too.
- **Experts above it are waiting:**
  - player-opportunity's team volume reads the spread and the total (its H144 chain);
  - the game simulator needs the score's path, not only the final margin;
  - props and fantasy lean on it for running backs (more carries when leading) and receivers (more targets when trailing).
- **A few pieces exist without a home:**
  - pace found pass rate follows the pre-game win chance (H20);
  - running backs and tight ends have script tendencies that repeat (F4);
  - but script added nothing to snap share once participation had a player's history (F164).

## The usual way

- **Game script as a number:** Chase Stuart's definition (Football Perspective) is a team's average point margin over every second of a game. "Positive script" means a team spent the game ahead.
- **Before kickoff:**
  - the point spread and total give the expected final margin and points;
  - analysts read script straight from them: favorites run more late, underdogs pass more;
  - fantasy rankings bump backs on big favorites and receivers on big underdogs.
- **During the game:** win-probability models (nflverse's, ESPN's) turn score, time, field position and timeouts into a team's chance to win. The pass rate a team "should" have at each state is the expected pass rate (`xpass`).
- **Neutral situations** (win chance 20-80%, quarters 1-3) are where analysts read a team's own pass tendency, so script doesn't contaminate it.
- **Sportsbooks and quants simulate drives** thousands of times, so the distribution of score paths (and every prop's correlation with them) comes out of one engine.
- **Garbage time** (one side's win is all but settled) is cut or down-weighted; where the line falls is a choice (tag-tables: by score and clock, not win chance).

## Two analogies

- **Path-dependent options** (finance).
  - A plain option pays on where a stock ends. An Asian option pays on its average along the way.
  - **For us:** the final margin is the European option; game script is the Asian one. Two 7-point wins can be very different games: up 21 at the half and holding on, or down 10 until a late rally.
  - The play mix follows the path, not the end.
  - **The open questions:**
    - How much of the path does the spread already price?
    - What, beyond the two teams' strength, makes a path?
- **Ensemble weather forecasts** (meteorology).
  - A hurricane forecast isn't one track: it's a cone of many runs, each from a slightly different start.
  - **For us:** a game's script is a cone of score paths. A forecast says how wide it is, not only its centre: a big favorite with a narrow cone against one where both teams are volatile.
  - **The open questions:**
    - Do some teams make wider cones (boom-or-bust offenses, turnover-prone QBs, aggressive coaches)?
    - Does the width matter to the play mix as much as the centre?

## What we already have

**Data** (`docs/DATA_SOURCES.md` for the known-at rules):
- **Play-by-play (at once):** the score, clock and every play's pass or run, from 1999.
  - nflverse's win probability and expected pass rate are in-sample before 2020 (tag-tables F4: fit on seasons through 2019), so they can leak there. A script built from them needs our own fit or the 2020+ seasons only.
- **The closing spread and total** (game and team-game pregame tables): known before kickoff.
- **Weather** (environment): the archived forecast from 2022, observed before.

**Experts and findings:**
- **Elo:** each team's pre-game win chance and rating.
- **team-efficiency:** each offense's and defense's EPA ratings.
- **pace:**
  - pass rate over expected, and seconds a play, as team traits;
  - **H20 held:** pass rate falls about 1 point per 10 points of pre-game win chance;
  - **H19 unclear:** a team's pass rate over expected is mostly the same trait across score, win chance and quarters, but not across downs.
- **Environment:** the play-mix tax for weather and schedule (F153): pass rate over expected +0.96% beyond the previous-8 means and the lines.
- **participation and its night batch:**
  - **F4:** backs' and tight ends' snap share moves with the final margin, and that tendency repeats (r 0.25 and 0.29); receivers' doesn't;
  - **F164:** script adds nothing to next game's snap share once participation has his history.
- **team-efficiency's F131:** no team is better or worse than its rating when leading or trailing at the half.
- **snap-leverage's F2:** leading teams run on only 3.9% of high-stakes plays; leading, trailing and tied offenses all run on about 23% of theirs.
- **player-opportunity** (exploring, not merged): the team-first chain (spread and total → the team's plays → each offense's pass rate) counted on carries, +1.2%.
- **qb-talent:** the QB's value, and the starting QB's change as a signal.

**Rule m:** the spread, total, Elo and the lines are known before kickoff; play-by-play is live. Game script is an in-season expert. A retrospective twin (fit on completed seasons) could serve as its prior.

## The CEO's first thoughts (2026-12-01, word for word)

> I think with game scripts, I'm not really sure how or like what direction I want to go in. I don't know the path that game script should really take. This expert could be a lot of different things. It's kind of like an ambiguous idea because I see it almost in two or three different ways. Like number one, I see it as like maybe we do a retroactive analysis, like an ad hoc analysis of all the games prior. And it's kind of like a little bit of a deep dive into team performance. And it's kind of like replicating ELO, but maybe like on a play-by-play level. So this first version is just basically how I just described it. But to what I mean is this first version is like kind of looking at what you said, like maybe it's the average margin throughout the game. Maybe it's how many, how many yards you've been getting in the first quarter. Did it predict the second quarter? Like, did you overperform? Was it unlucky? Was it actually lucky? Like, should you have won this game? I feel like with GameScript, we could go down the path of like a noise cancellation. Like, what would the final score be if we played it? If we replayed this game 1,000? What would be the average final score? Yeah, I think that's a fair thought process for GameScript. And I still see 2 more ideas that we could explore. So the second idea could be, well, what if we wanted to look at it's almost like the context model. What if we wanted to look at the situation for each game? What if we wanted to look at how a given play within the game is going to be decided, or how like the coach treats each play based on the situation of the game. You know, it would almost be like we're applying the roles and the archetypes idea, and it would be like, okay, we have all these dimensions. We have where are you on the field? You know, what down is it? How many yards do you need to go? How many points do you need to tie it? How many points do you need to win? If you get a touchdown, do you still need more points? If you get a touchdown, do you need to go for 2? You know, the game script could almost be like trying to figure out the context of the given play at hand, and at the same time, it could try and estimate, like, okay, well, is the team motivated right now? Where's the momentum? Like, there's a lot of people talk about, like, oh, that was a huge interception that completely changed the momentum of the game. Like, the defense was having a really hard time, and then they got that interception, and then they started playing really well. You know, that's we could go down that path. That's the second version. The third version that I'm thinking of is maybe we're looking at how the coaches decide what to do and whether those decisions are good or not. What I mean by the third option is that, well, maybe a coach decides to throw it on first down and it fails. And we say, well, actually, that was a good decision. Even though it failed, it was a good decision to do. Or maybe we say, well, they attempted to throw deep 2 times in a row, and that's actually a poor decision. And we can say that these were designed plays. Like the quarterback was supposed to throw deep. It wasn't just a random mishap or whatever. Or maybe we could say, they after halftime, they really adjusted their game plan, their game script, and they performed a lot better in the second half because they adjusted. They used the first half, essentially, to learn what the defense and the opposing offense is doing, and then they adjusted both their offense and their defense. So I think there's 3 options. I don't know which is the best way and what is the most robust way. I don't even know if we have data to support any of them. I think this expert is probably going to be a weak expert. It doesn't seem like a super strong. We can build a very strong case. I think it's really interesting.

## Claude's reading: three versions (assumptions first)

**The data supports all three.** Play-by-play from 1999 has every play's score, clock, EPA, win probability, expected pass rate, completion probability, air yards, fumbles and who recovered, kicks and their distances, drives and their results (checked 2026-12-01). FTN's charting (2022 on) adds what the QB read, the play-action and the designed throws. nflverse's win probability and expected pass rate are in-sample before 2020 (tag-tables F4), so any version that leans on them refits its own or tests on 2020 on.

**Version 1: replay the game (what the score should have been).**
- **What it is:** each game's outcome split into what the teams earned and what bounced their way: fumble recoveries (close to a coin flip), kicks against their distance, the opponent's kicks, return touchdowns, fourth downs and red-zone trips against their expected rates, and the order the plays came in. Replaying the game's drives many times gives a "deserved" margin and total, with a spread. The football analysts' name for the result is post-game win expectancy.
- **What it would feed:** Elo and team-efficiency (rate teams on the deserved margin, not the actual one); the market (a team that won lucky may be overrated by the spread, which is the mission's first test, beating the line); the forward script (the same replay engine, run before kickoff, gives the cone of score paths the kickoff brief described).
- **Assumes:** luck in a game is separable and doesn't repeat. That's the claim to test: does the deserved margin forecast next game's margin better than the actual margin, beside Elo and the spread?
- **Overlaps:** team-efficiency already rates on EPA per play, which is partly "deserved." What's new is the luck EPA doesn't remove (recoveries, kicks, sequencing), and the game-level replay.
- **The risk:** the closing spread may already price luck. Then it pays as a description, and on the market only if the market misses it.

**Version 2: the situation of each play, and momentum.**
- **What it is:** the score-state dimensions (points to tie, points to lead, one score or two, whether a touchdown would still leave them behind, the two-point question) added to the play's situation; and momentum (does a big turnover change how both teams play after it?).
- **Assumes:** these dimensions shift the calls beyond what context's expectations already hold.
- **Overlaps:** context-live, context-retro and context-v2 already give each play's situation and expectation (down, distance, field, score, clock, win chance), and roles-archetypes' idea of dimensions. Momentum is the parked `hot-hand` expert's question; the research mostly finds little beyond the score and the situation.
- **The risk:** most of it is context again. The new part is momentum, which is one testable claim, not an expert.

**Version 3: the coaches' decisions, and whether they were good.**
- **What it is:** judge each call on its expected value at the moment, not its result (a first-down pass that fails can be the right call); designed deep shots in a row; and halftime adjustments (does a team play better in the second half than the first, beyond the score and the opponent, and is that the coach's?).
- **Assumes:** decisions can be told from outcomes (expected values for each choice), and coaches differ in ways that repeat.
- **Overlaps:** the parked `play-caller` expert (aggressiveness tied to the coach), night batch N7 (coaches and calls: I71, I88, I93), pace's pass rate over expected, and the public fourth-down models. FTN's designed reads exist only from 2022.
- **The risk:** coaches' traits repeat but rarely pay (H78, I86: about 1 in 4), and the decision values need a model of every alternative.

**The tempting bad option:** all three in one expert. It would redo context, overlap the coach experts, and have no single target to pass or fail, so nothing would decide whether it ships.

**Football claims inside the CEO's words** (each could be a hunch, with the CEO's confidence):
- the final score is partly luck, and a replayed ("deserved") score forecasts the next game better than the real one;
- a team's first quarter tells you about its second (within-game persistence beyond its rating);
- momentum: a big turnover changes how the teams play after it, beyond the score and the situation;
- halftime adjustments: some teams play better in the second half than the first, and it repeats (the coach's);
- decision quality: some coaches' calls are better than their results show, and it repeats.

## The CEO's direction and hunches (2026-12-01, word for word)

> I think we should definitely go with version 1. I think that makes a lot of sense. And my confidence that the final score is partly luck, and that a replayed score forecasts the next game better than the real one. I would say I'm 75% confident. My confidence that a team's first order tells you about its second beyond its rating, I'm 60% confident that the first order has some sort of association with the second order. A big turnover changes how teams play. Afterwards, I am 65% confident, partly because a big play kind of shows that you are better in a sense, so it's a little bit of survivorship bias, but I do think momentum is real, and I think we could measure it. Some teams play better in the second half than first. Is it repeats with the same coach? I would be about 60% confident that some teams play better in the second half and that it repeats with coaches, because I do know there are some seasons where teams consistently play much better in the second half. I know a lot of people look into that kind of thing. Some coaches' calls are better than the results show and are decision quality. I'm 70% sure that it's real, but I'm only like 35% certain we have enough data in order to measure that. I'm not really sure how we would measure that. I'm sure you can figure it out, and if you need my input, I'm more than happy to brainstorm if you have questions. So yeah. And also, if we go with version 1 for GameScript, can you come up with a better name than GameScript? Maybe you think GameScript is still a really good name, but can you come up with a better name for the expert?

**The direction:** version 1, replaying the game: what each team earned and what bounced its way. "First order" is read as "first quarter" (the voice transcript; the CEO's claim is about the first quarter and the second).

| # | The claim | The CEO | Claude (the claim as worded) | Claude's size (middle, 80% range) |
|---|---|---|---|---|
| H158 | The final score is partly luck, and a replayed score forecasts the next game better than the real one | 75% | 65% | Next game's margin: the replayed margin removes about 1.5% more of the squared error than the real margin (−0.5% to +4%). Side: it adds beside Elo, 45% (+0.5%, −0.3% to +1.5%); beside the closing spread, 20% |
| H159 | A team's first quarter is associated with its second, beyond its rating | 60% | 70% | Partial r about 0.08 between the two quarters' EPA a play margins, beyond both teams' ratings and the spread (0.02 to 0.15) |
| H160 | A big turnover changes how the teams play afterwards (momentum), beyond the survivorship of being the better team | 65% | 25% | The gaining side's next three drives beat their expectation (ratings, the game's form so far, the score) by about +0.02 EPA a play (−0.03 to +0.06) |
| H161 | Some teams play better in the second half than the first, and it repeats with the same coach | 60% | 20% | A team's second-half edge repeats season to season under the same head coach at r about 0.05 (−0.08 to +0.15) |
| H162 | Some coaches' calls are better than their results show (decision quality) | 70% real; 35% that we can measure it | 55% real; 50% measurable | On fourth downs: the coach's value given up against the best choice repeats season to season at r about 0.3 (0.1 to 0.5); the best and worst quarters of coaches differ by about 0.5 points of win chance a game (0.1 to 1.5) |

### Claude's reading

- **H158** is the expert's own claim. The test that matters most for the mission is beside the closing spread: if the market already prices a lucky win, the replayed score is a description, not an edge.
- **H159:** the two quarters share more than the teams' ratings (the weather, who's injured, the matchup on the day), so some association is likely. That's the claim as worded; it's not a pre-game forecast (live in-game prediction is a non-goal), so it pays only if the replay uses it.
- **H160:** the CEO's survivorship point is the trap. A team that forces a turnover may simply be the better team that day. The test takes out each side's form in the game so far, and runs the same test at random breaks in the game as a placebo.
- **H161:** half splits are noisy (about 30 plays a half). Repeating with a coach needs the same coach in both seasons, and a coach change as the contrast.
- **H162:** fourth downs are where the choices are clear (go, punt or kick), so the decision can be valued against its alternatives with a win-chance model. Other calls (a first-down pass, two deep shots) need a value for every alternative, which free data gives only roughly (FTN's designed reads, 2022 on). The exploration tests fourth downs; the rest is homed with the parked `play-caller` expert.

## Methods (one exploratory)

All seasons 2006-2024 for the replay (2025 stays closed). nflverse's win chance and expected points are in-sample before 2020 (tag-tables F4), so anything that leans on them is refit on earlier seasons or tested on 2020 on.

**The targets:** next game's margin and total (points), and next game's result against the closing spread.

1. **Luck accounting (simple; H158).** Each game's points, minus what bounced:
   - fumbles lost, swapped for the league's recovery rate;
   - field goals and extra points (both teams), swapped for the league's make rate at their distance;
   - return touchdowns, swapped for their expected rate;
   - fourth-down and two-point tries, swapped for the league's rate at their distance.

   Each swap is valued in points (expected points before and after). The result is the "earned margin".
2. **The EPA margin (the simple cousin; H158).** Each team's offensive minus defensive EPA a play × plays: what team-efficiency already rates. The earned margin must beat it to be new.
3. **The replay (exploratory; H158).** A drive-level simulation of each game, run 1,000 times:
   - each team's play outcomes are drawn from its own plays in that game, by situation (down, distance, field), as a Markov chain;
   - the luck items are drawn at league rates;
   - the result is the replayed margin's mean and spread (the cone).
   - **It assumes** plays are independent given the situation (no momentum: that's H160, tested apart).
   - **It costs** about an hour of compute.
   - **What it adds:** the spread of what could have happened, not only its centre, and the engine the game simulator can reuse.
4. **The quarters (H159).** First-quarter EPA a play margin against the second's, beyond both teams' pre-game ratings (team-efficiency, Elo) and the spread: a partial correlation over team-games.
5. **Momentum (H160).** After a big turnover (an interception or lost fumble worth 10+ points of win chance), the next three drives of both teams against their expectation (ratings, the game's form so far, the score). The placebo is the same test at random drive breaks.
6. **Halftime (H161).** Second-half minus first-half EPA a play, garbage time out, the score state taken out. It's repeated season to season by team, with the same head coach and after a coach change.
7. **Fourth downs (H162).** An empirical win-chance value of going, punting and kicking at each situation, fit on other seasons. Each coach's value given up against the best choice is repeated season to season.
   - **Measurable** means the model's verdicts agree when it's fit on two separate halves of the seasons.

**Rule m:** every input is known by the end of the game it describes, so the earned margin is ready for the next game (in season). The replay can run between games.

## What we expect (the frame)

**Expected goals, for football.** In soccer a 1-0 win on 0.3 expected goals against 2.5 is read as a lucky win. The earned margin is football's expected goals: what the chances were worth, with the bounces taken out.
- **How it sits with the other experts:**
  - **Elo and team-efficiency** read it (rate teams on what they earned);
  - **the market** compares it with the spread;
  - **context** gives it each play's expectation;
  - **the game simulator** reuses the replay engine to play the next game forward (the cone of score paths).
- **It shouldn't redo** team-efficiency's EPA ratings: what's new is the luck EPA doesn't remove (recoveries, kicks, conversions, the order of plays) and the replay's spread.

**The few results we expect, in plain units:**
- The luck items swing a game's margin by about 4-6 points (sd).
- The earned margin forecasts next game's margin a little better than the real one (about +1.5% of its squared error), and adds little beside Elo; the spread already holds most of it.
- The first quarter and the second share a little beyond the ratings (partial r about 0.08).
- Momentum and halftime adjustments are near zero once form and the score are out.
- Coaches' fourth-down choices repeat (aggressiveness is a known trait); the value they give up repeats less.

## Pass rules (written before any test)

Gains are percent of the base's squared error, leave-one-season-out, with 90% intervals from resampled team-seasons. "Above zero" means the interval's low end is above zero.

| # | Held if | Pays if |
|---|---|---|
| H158 | The earned margin (or the replay's) beats the real margin on next game's margin, each over the team's last 8, above zero | It adds beside Elo's forecast, above zero (beside the closing spread reported too) |
| H159 | The partial r of first- and second-quarter EPA margins, beyond ratings and the spread, is above zero | Not a pre-game forecast: not tested unless the replay uses it |
| H160 | After big turnovers, the gaining side's next three drives beat expectation, above zero, and the placebo breaks don't | Not a pre-game forecast: not tested unless the replay uses it |
| H161 | A team's second-half edge repeats season to season with the same head coach, r above zero, and more than after a coach change | The coach's edge adds to next game's margin beside Elo, above zero |
| H162 | Real: a coach's fourth-down value given up repeats season to season, r above zero. Measurable: the model's verdicts agree across two halves of the seasons on 80%+ of decisions | The coach's value adds to next game's margin beside Elo, above zero |

**First, the noise ceiling:**
- how much of next game's margin a hindsight oracle (the team's season rate) would remove;
- the split-half repeat of the earned and the real margin;
- the replay's own noise (seeds).

**The obvious-input check:** the earned margin sits beside the team's real margin and Elo, the inputs most likely to carry it already.

## The exploration's verdicts (closed by the CEO, 2026-12-01: "And yes, you can close all those as you propose them")

| # | The claim | Verdict | Real? | Pays? |
|---|---|---|---|---|
| H158 | A replayed score forecasts the next game better than the real one | Failed | Partly (the score is partly luck) | No |
| H159 | The first quarter is associated with the second, beyond the ratings | Held, small (a tie on 2016-2024) | Yes, small | Not tested |
| H160 | A big turnover changes how the teams play afterwards | Failed | No | Not tested |
| H161 | Halftime adjustments repeat with the same coach | Failed | No | No |
| H162 | Some coaches' calls are better than their results show | Held: real and measurable (fourth downs) | Yes | No |

## The CEO's direction after the exploration (2026-12-01, word for word)

> I think the game replay should be the game simulator's engine with the calibrated version. I would still kind of be interested. I don't know if that's part of the simulation and the cone calibration, but I'd be interested if we summed up every play and the corresponding expected points on that play, and then we compared both teams and does that predict future game scores or future margins better than the real margin of the current game? That's kind of like looking at every single play and saying, well, how many expected points did they even expect to get? And then also, I think you mentioned what if we shuffled plays around to see randomly to see if we would get different results within the game, and that would also be interesting. I don't know if this is part of the simulation or not. And then for my gut feeling, I think that 0.84 points per game makes sense. I think a lot of times teams do kick instead of go for it on 4th down. I think some teams might go for it a little bit too often, especially when they're winning, because when you're winning, you want to play safe and you don't want to give your opponent the opportunity to take back the lead. But when you're losing, obviously you want to play risky and you want to increase the variance because you want to increase the chance that you can take back the lead. So I think it can flip-flop between persons, or between coaches, I mean. But yeah, I do see that a lot of times coaches will play it safe when they are actually giving up points, or at least expected points.

**The direction:** the game simulator's engine: the pre-game replay with its cone calibrated (the exploration's option 1, I263).

### Claude's reading

- **Summing each play's expected points:** read as each play's expected points added (EPA), summed for each team and differenced. That's the exploration's EPA margin, already tested. Over the last 8 it forecasts next game's margin a hair worse than the real margin (−0.18%, 90% −0.32% to −0.03%), and ties beside Elo (−0.06%) and the spread (+0.01%).
  - **A second reading is new: the chances margin.** It's the expected points each drive offered at its start (what the field position gave), summed, team minus opponent. It separates the chances a team got from what it did with them. The build tests it as an input (B7).
- **Shuffling the plays:** the exploration's replay is that shuffle, inside situation buckets: a team's plays redrawn by down, distance and field zone. Within a game the results differ a lot: the margin's sd across replays is 12.5 points. The plain shuffle (plays drawn with no buckets) is the simpler version, so it becomes a rung, and a tie goes to it (rule k).
- **Fourth downs:**
  - The CEO's gut agrees with the 0.84 points a game.
  - The score-state point (safe when leading, risky when trailing, and it differs by coach) is a football claim. Expected points don't see the score; win chance does. It waits for the CEO's call on logging it as a hunch with a confidence.

## The build (agreed 2026-12-01: "So I agreed to the build draft")

**The question:** before kickoff, what's the spread of ways the next game could go? The answer is each game's replayed scores, run 1,000 times from both teams' recent plays. It gives the margin and the total as a mean and a range (q10, q50, q90), plus the draws themselves for the game simulator.

**The terms:**
- **The pre-game replay:** the exploration's drive replay, run forward.
  - A team's snaps are drawn half from its offense's last 8 games and half from what the opponent's defense allowed in its last 8 (the matchup). They use the exploration's situation buckets, mixed with the league's snaps at n/(n+5).
  - The number of drives a team gets is its last-8 mean. Each drive starts at a field position drawn from its last-8 drive starts.
  - Fourth downs follow the league's choices, and kicks are made at the league's rate for their distance.
- **The cone:** the replayed margin's and total's quantiles. Its width is scaled once, by a factor fit on earlier seasons (walk-forward). A replay of a team's own plays can run too wide or too narrow: the exploration's post-game cone held 97.6% of games inside its 80% band.
- **The plain shuffle:** the same replay with no situation buckets, so any of the team's snaps can be drawn on any down.
- **The chances margin:** each drive's expected points at its start, summed, team minus opponent. The expected points come from a table by field position, fit on other seasons.

**Timing (rule m):** in season. Every input comes from completed games before kickoff, and the replay runs between games. A post-game mode (the exploration's replay of a finished game, with its luck items) is kept for reports, not forecasts.

**The ladder** (rule k; the tie goes to the simpler rung, named first):
0. **The simple cone:** the margin centred on Elo's forecast and the total on both teams' last-8 points, with a normal width fit on earlier seasons. Elo's own q10-q90 are reported beside it.
1. **The plain shuffle** (the CEO's method): the pre-game replay with no situation buckets, the width scaled.
2. **The situation replay:** rung 1 with the exploration's buckets (down group, distance, red zone).
3. **Recentred:** the cone's shape from the better of rungs 1 and 2, moved to Elo's mean margin. The replay supplies the spread of outcomes; the rating supplies the centre.
4. **The coaches' own fourth-down choices** in place of the league's: each head coach's go rate over the cell's expected, pulled (H162's measure).
- **No trees:** the replay has no fitted model for trees to replace.
- **The chances margin (B7)** is tested apart from the ladder (it's cheap): as an input on next game's margin, beside the real margin and Elo.

**Targets:** next game's home margin and total points, in regular seasons. The test seasons are 2016-2024, where Elo's history exists; the walk starts in 2008.

**The tests:**
- **Calibration:** 80% bands cover 75-85% of games on the test seasons, for both margin and total. The PIT histogram is flat within its noise.
- **The range score** (pinball loss over q10, q50 and q90), against rung 0 and against Elo's own quantiles. The tie goes to the simpler rung.
- **The expert's bar:** beats 19 shuffled copies (team pools swapped among teams in the same week) and adds no noise.
- **The market, reported:** the closing spread and total with a normal width, as a cone of their own.
- **Gains per season (W13)** for every rung. **The earlier-seasons check (W14)** runs on 2008-2015; a reversal blocks shipping.
- **Leakage:** the stacked checks. The pools hold only completed games before kickoff.
- **The vault (2025) stays closed.**

**Outputs,** per game, as a walk-forward history in the standard schema (rule e):
- home and away points, margin and total, each with mean, q10, q50 and q90;
- 200 saved draws a game, for the game simulator.

**It feeds:** the game simulator (the engine), outcome distributions, the market's spread and total ranges, and reports (through the post-game mode).

**The backlog in this build:** I263 is the whole build. I265 (a coach's fourth-down habit and the total) is in night batch N7b (N7's second night, retro 7), though rung 4 reads the same measure. **Two open ideas on main are this build's too:** they're homed in `game-script`'s build, and this project is that registry entry, renamed `game-replay` on this branch (the merge keeps one id). **I400** (play-calling tendencies measured within down bins, the CEO's, 2026-12-01: "yes fourth down aggressiveness and other play calling tendencies should be measured when down is binned.") goes with rung 4: the coaches' fourth-down choices are measured within distance bins first, then pooled, and its row's odds stand. **I385** (a new defensive coordinator resets a defense's faced pass rate) fits only if the build forecasts a team's pass rate; if it doesn't, the report lists it unrun with that reason. No other open idea fits.

**When:** tonight, in the build chat, after the other agreed builds (the CEO, 2026-12-01: "I'll give you the go for tonight, and it can go after the other builds or whatever"). Order: line-play, player-opportunity, dline-play, then game-replay.

## The build's odds (Claude, 2026-12-01, before any build result)

Sizes are a middle and an 80% range. Methods on the same data get a low end below zero.

| # | Bet | Odds | Size |
|---|---|---|---|
| B1 | The replay's scaled 80% band covers 75-85% of games on the margin | 55% | coverage about 79% (80% 74% to 84%) |
| B2 | The best replay rung (1 or 2) beats rung 0 on the margin's range score | 20% | −0.5% (80% −2.0% to +0.8%) |
| B3 | Rung 3 (the replay's shape on Elo's centre) beats rung 0 on the margin | 35% | +0.3% (80% −0.5% to +1.2%) |
| B4 | The best replay rung beats rung 0 on the total's range score | 40% | +0.5% (80% −1.0% to +2.0%) |
| B5 | The plain shuffle ties the situation replay (so it ships) | 55% | |
| B6 | Rung 4 (coaches' own fourth-down choices) clears rung 3 | 15% | +0.05% (80% −0.2% to +0.3%) |
| B7 | The chances margin beats the real margin on next game's margin (last 8) | 25% | −0.3% (80% −1.5% to +0.8%); beside Elo, it adds: 15% |
| B8 | The best rung beats its 19 shuffled copies | 75% | |
| B9 | The replay's cone beats the closing spread's own cone | 5% | |
| B10 | A rung reverses on 2008-2015 (W14's block) | 10% | |

## The CEO's agreement and three new hunches (2026-12-01, word for word)

> So I agreed to the build draft. I'll give you the go for tonight, and it can go after the other builds or whatever. But so for the fourth down point, I think it could almost be like two kinds of hunches. I think it would be interesting to see if we can measure plays by like how much variance does like an offensive call or a defensive call, like maybe a blitz has higher variance, like it gives up, sometimes it gives up really big plays, but also you can get a sack and you can get a lot of good points for the defense based on that, like or you can decrease the points for the offense. So some plays have more variability, obviously, like play calls, and it would be interesting to see if we could measure, like, okay, do teams play riskier when they are losing? First of all, I would say 90% confident that teams play riskier when they're losing, and that they play safer when they are winning. They like they'll take a knee, like that's one example, like super safe, like there's basically zero variance in taking a knee, but you basically guarantee that you win. Or maybe you run the ball when you're trying to run out the clock or whatever, and instead of throwing. So, and then number two would be, if you do play safe, does that increase your chances of winning if you're already winning? And the same, like the reverse, the inverse would be, if you're losing and you play risky, does that increase the chance of winning? And then it would also be interesting, and I would say there's probably 50%, I would say 60%, actually not 50, I would say 60% chance that is the case, that you progressively get more and more likely, to win as you play safe, when you're winning. And then I guess those are my two hunches. So, I guess my third hunch could be like, well, does it follow head coaches? Like, could this be applied to schemes? Does it follow head coaches? Does it follow coordinators, like play calling and like what you're trying to do within a game and within a situation?

**The build:** agreed, for tonight, after the other builds (above).

| # | The claim | The CEO | Claude (the claim as worded) | Claude's size (middle, 80% range) |
|---|---|---|---|---|
| H163 | Teams call riskier plays when losing and safer ones when winning | 90% | 92% | In the second half, teams up 9+ pick calls with about 20% less spread than teams down 9+ (10% to 35%) |
| H164 | Playing safe when winning raises the chance of winning, more the safer; risky when losing raises it too | 60% | 30% (the inverse 45%) | Leading in the second half, the safest third win about 1 point of win chance more than expected against the riskiest third (−3 to +4) |
| H165 | How much a team's risk changes with the score follows its head coach (or coordinators), season to season and team to team | 80% | 45% (the same head coach alone, 55%) | The tilt repeats with the same head coach at r about 0.2 (0.0 to 0.4); for movers about 0.15 (−0.1 to +0.4) |

### Claude's reading

- **The measure (all three):** a call's risk is the league's spread of outcomes (sd of EPA) for that call in that situation, fit on other seasons. Offense: run or pass, the pass's depth, shotgun. Defense: the blitz (participation, 2016 on); FTN's coverage from 2022. A kneel has almost no spread; a deep shot a lot. The mean (expected points) and the spread are kept apart, so "safe" doesn't just mean "bad".
- **H163** is close to certain as worded (kneels and the four-minute offense are the plain cases). The interesting part is its size, and whether it shows before the fourth quarter.
- **H164 is a causal claim, and the hard one.** The trap: a team that can afford to play safe may be the team with the better defense or the bigger lead. The test compares teams in the same score, clock and field state, after both teams' strength, and checks whether the safer ones win more than expected. Win chance is refit out of sample (nflverse's is in-sample before 2020).
- **H165:** nflverse has head coaches, not coordinators or play-callers, so the head coach is tested first. Coordinators would need a one-time list (allowed as a research case study, rule b), which is the CEO's call.
- **Why it matters for this build:** the replay draws plays without the score, so a team protecting a lead plays the same as one chasing. If H163 holds, a score-aware replay (calls drawn by score state) is the obvious next rung for the simulator.

**H165's confidence and the home** (the CEO, 2026-12-01, word for word): "I am 80% confident that it will follow a head coach or a coordinator from team to team and from season to season. And where we should test them, I think we should test them in the 9th batch N7. Pretty please." ("9th batch N7" read as night batch N7, Coaches and calls.) H163-H165 are tested there, not in this build. Coordinators: the CEO signed off a one-time coordinators list on 2026-12-01 ("B"), so the batch tests H165 for head coaches and for coordinators. **Retro 7 (2026-12-01):** N7 ran that morning, before H163-H165 were homed in it, so they go to **N7b**, N7's second night, first in the batch order. The coordinator list already exists on main: N7's follow-up built it from Wikipedia's team-season pages and filled it from coaches' own pages (`pcf.data.sources.wikipedia_staff`, decision 0068; the DC named for 565 of 608 team-seasons). That source is the one signed off, and this branch's separate `DATA_SOURCES.md` row is dropped.
