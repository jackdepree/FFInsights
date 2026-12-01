# Game script: how likely each team is to be leading or trailing through a game, and what that does to its play mix

> **Status:** kickoff, 2026-11-30 (the CEO: "Game script please"). The usual way and two analogies are below, with what PCF already has. The CEO saw three versions on 2026-12-01 (below, word for word), with Claude's reading of each; next, the CEO picks the direction and gives hunches with confidence.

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

## The CEO's hunches

*(to come, word for word, each with its odds; the CEO gives confidence only, no size)*

Some prompts, if they help (no view from Claude yet):
- **What script is:** the final margin, the average margin over the game, time spent ahead by two scores, or the chance of being ahead at each point?
- **Does the spread carry it all?** Or do some matchups script beyond their spread (fast starters, slow starters, a defense that collapses late)?
- **The cone's width:** are some games more volatile than their spread says (turnover-prone QBs, aggressive coaches, weather)?
- **Reactions:** do coaches react to script differently (some keep passing with a lead, some run early when behind)? Is it the coach's, the QB's, or the roster's?
- **Who it moves:** backs and tight ends (F4), receivers, QBs' rushing, kickers, defenses?
- **The halves:** is the first half a different game from the second?
- **What it should feed:** player-opportunity's team volume, the simulator, props, fantasy?
- **Anything the usual way gets wrong,** from watching football.
