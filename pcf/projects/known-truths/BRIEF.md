# Known truths: can our methods find what we already know?

> **Status: first look done 2026-12-15** ([EXPLORATION.md](EXPLORATION.md), GO). **Kickoff 2026-12-15** (the CEO: "Let's do the known-truths kickoff"). The CEO's own idea (2026-12-12), made a project at retro 12 (2026-12-13): "I think this would be its own project as an experiment where we can have a set goal, but then along the way we can create hunches and ideas along the way." It's scored beside retro pitches as "the CEO's". Next: the CEO's hunches, then the draft brief and its tests. New numbers start at **H255, I834, F747** (W36; the highest on any branch were H254, I833, F746).

## The question, as the CEO put it

Can a system rediscover something we know to be true when the data that shows the cause directly is removed and nearby data is put in its place? PCF keeps writing causal designs and shuffled nulls. This project checks those tools where the answer is already known, so a later "nothing there" or "it's real" can be trusted.

## The usual way

Causal-inference researchers check a method on cases where the answer is known before they trust it on cases where it isn't. There are three standard forms:
- **Positive controls:** a known effect the method must find.
- **Negative controls:** a link known to be zero, which the method must not find (Lipsitch and others, 2010, in epidemiology).
- **Benchmarks against an experiment:** LaLonde (1986) ran the usual observational estimators on a job-training program whose randomized answer was known, and most of them missed it badly. It's the classic warning.

Today this is done mostly by simulation: a known effect is planted in real or realistic data, and the share of it the method recovers is measured. Sports analytics does the same with natural experiments, such as rule changes, 2020's empty stadiums, or an injured starter, used as answers the models should reproduce.

## Two analogies

- **Spike-and-recovery (analytical chemistry), or injection-recovery (astronomy):** a chemist adds a known amount of a substance to a real sample and checks that the instrument reads it back. Kepler's planet hunters planted fake planets in real starlight and counted how many the pipeline found, by size. That gave a completeness map: what the pipeline can see, and what it's blind to below some size.
- **Radiocarbon dating calibrated on tree rings:** carbon dating was trusted only after it was run on wood whose age was known exactly from counting rings. Where the two disagreed, the method was corrected, not the trees. The known-age samples are the method's positive controls; the dates nobody can check come after.

## The data menu (plain facts; no ideas yet)

Everything below is free and already downloaded. The 2025 vault stays sealed: seasons 1999-2024 only.

| Source | Level | Years | Main columns | Known when |
|---|---|---|---|---|
| Play-by-play | play | 1999-2024 | EPA, win probability and its change; play type; down, distance, field position; kicks (extra point, field goal, kick distance, two-point tries and their results, kickoffs and touchbacks, punts); penalties (type, yards, team, player); the passer, rusher, receiver, kicker; the expected extra-point and two-point rates | The day after the game |
| Schedules | game | 1999-2024 (6,991 games) | home and away teams, scores, result; rest days; spread, total and moneyline; roof (outdoors 5,140, dome 1,144, closed 579, open 128), surface, temperature and wind (wind on 72% of games); the referee (all games); each team's starting QB (all games); head coaches; stadium | Before kickoff (the result after) |
| Open-Meteo weather | game, hourly | Observed for every game 1999 on; the forecast archive 2022 on | temperature, precipitation, rain, snowfall, wind speed, wind gusts | Observed: after; forecast: before kickoff |
| Officials | game | the crews by game | each official and position | Before kickoff |
| Injuries and inactives | player-week | Reports 2009 on; inactives 2019 on | game status, practice status, the injury | The report's time; inactives an hour before kickoff |
| Rosters, depth charts, trades | player-week, transaction | 2002 on, 2001 on, 2002 on | team, position, depth order, who moved | The start of the week |
| Snap counts | player-game | 2012 on | offense, defense and special-teams snaps and shares | The day after |
| Participation | play | 2016-2024 | all 22 players on the field, formation, personnel, coverage, pressure | After the season only |
| FTN charting | play | 2022 on | play action, motion, blitz, catchable ball | About two weeks after |
| Coaching staffs (Wikipedia) | team-season | 2006 on | coordinators and position coaches | The start of the season |
| Contracts, draft picks, combine | player | through 2026; 1980 on; 2000 on | value, cap share; pick and round; measurables | Signing; after the draft and combine |
| Closing and opening odds | game | nflverse closing lines 1999 on; ESPN odds 2022 on | spread, total, moneyline | Before kickoff |
| **Our own experts** (walk-forward histories) | player, unit, team, game | each history's span | Elo, VOE job values, qb-talent's points, line-play and dline-play ratings, the environment expert's weather tax, the coach card, gate WAR | As each history declares |
| **Our tools for nulls** | | | `pcf.validation.consistency`, the yardstick's `score_input` with shuffled copies, war's `planted()` (W37), I798's fake league on real lineups | |

**League events inside our years whose date and rule are on record** (what changed, not how much; the sizes are for the exploration):
- **2011:** kickoffs moved from the 30 to the 35.
- **2015:** the extra-point snap moved from the 2 to the 15; the defense may return a failed try for two points.
- **2016:** a kickoff touchback came out to the 25 instead of the 20.
- **2017:** regular-season overtime cut from 15 to 10 minutes.
- **2018:** the kickoff formation rules changed, and the catch rule was rewritten.
- **2020:** most games had no fans or limited fans.
- **2021:** the season grew from 16 to 17 games.
- **2023:** a fair catch on a kickoff came out to the 25.
- **2024:** the "dynamic" kickoff, with touchbacks to the 30.
- **Every season:** starting QBs miss games, coaches and coordinators change, and games move indoors or outdoors with the roof.

**What free data can't see:**
- crowd size and crowd noise (nflverse has no attendance)
- travel distance and time zones as their own columns (they'd have to be computed from the stadium list)
- tracking data
- why a player sat (rest, injury severity, benching)
- the play call as the coach meant it
- which ball, which turf condition, and the referees' instructions each year

## Claude's ideas, written before the hunches (2026-12-15)

The CEO asked for them first (2026-12-15: "Can you share your ideas for this project? I am having a hard time creating hunches. One of my favorite ways to make hunches is to read your ideas as inspiration."). They're Claude's, in `IDEAS.md` as **I834-I844** with odds, all homed to this exploration. A hunch the CEO writes from one of them, edited significantly, is the CEO's; an idea taken as is stays Claude's.

- **Positive controls, the cause hidden:** I834 (the extra-point move off the kicks: the instrument check), I835 (the same move from two-point tries alone), I836 (2020's home edge at the margin and on EPA), I837 (2020 from the away false starts), I838 (wind on long kicks from Open-Meteo's gusts), I839 (the backup QB against the market's move), I840 (a new play-caller changes the calls).
- **Planted effects:** I841 (the completeness map: the smallest effect each of our 4 designs can see), I842 (our kills re-read: how many were blind to their own size).
- **Negative controls:** I843 (three known zeros through our designs).
- **A long shot:** I844 (the hidden-date contest: 9 league breaks from 30 weekly rates, no dates).
- **The tempting bad one (not logged):** run the whole stack on the 2015 extra point and call it validated. A 5-point effect proves nothing about a 0.3-point one; a control has to be the size of what we test.

## The CEO's hunches (2026-12-15, word for word)

> "I am 35% confident that we can track pass rate and pass rate changes to predict true score differential. I am 10% confident that we can predict the yards to go to get to first down by using depth of target as the input. I am 15% confident that play-calling can predict the down, yards to go, and score differential. I am 20% confident that we can correctly classify which players have changed teams within season and or between seasons based on their epa per play and usage rate. I am 30% confident that if we randomize age, then we will not be able to predict regression or decreased usage in the future. Is there a way we can reverse-engineer a neural net that knows the outcome to then attribute player skill on the play? Does that make sense? What data can we leave out of a neural net to then show the effect of roles and the rest of what we leave in?"

| Hunch | The claim | The CEO | Claude, as worded | What's hidden, and what stands in |
|---|---|---|---|---|
| H255 | Pass rate and its changes give away the score | 35% | 80% | The score hidden; the team's pass rate and its change, plus the clock |
| H256 | Depth of target gives away the yards to go | 10% | 55% | The distance hidden; air yards plus the down |
| H257 | Play-calling gives away the down, the distance and the score | 15% | 60% (all three) | The situation hidden; the calls only |
| H258 | A team change shows in EPA a play and usage | 20% | 35% | The team hidden; a player's EPA a play and usage share |
| H259 | Shuffle age and decline can't be forecast | 30% | 20% | Age shuffled; everything else left in |

Each pass rule is in `HUNCHES.md`. None is conditional, so none needs a plain twin. All five are observable in free data. The two method questions are Claude's ideas I845 and I846, credited to the CEO.
