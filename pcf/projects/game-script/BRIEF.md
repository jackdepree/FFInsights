# Game script: how likely each team is to be leading or trailing through a game, and what that does to its play mix

> **Status:** kickoff, 2026-11-30 (the CEO: "Game script please"). The usual way and two analogies are below, with what PCF already has. Next: the CEO's hunches, with odds, before any recommendation.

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
