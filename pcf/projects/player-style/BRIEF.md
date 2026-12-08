# Brief: Player style (`player-style`)

> Retro 10's pitch A, picked by the CEO on 2026-12-08 ("I think we should go with all three, A, B, and C ... let's start with the player style brief and exploration"). Kicked off the same day. W34: the pitch gave the gap and a method; the hunches come from the CEO, here, before any research.

**Status:** draft (kickoff, 2026-12-08: the usual way, analogies and the data menu; waiting for the CEO's hunches) · **Layer:** expert · **Cadence:** offseason_events, retrospective

## The usual way

Teams and charting services (PFF, Sports Info Solutions, Reception Perception) describe a player by how he's used and how he wins: alignment, route tree, depth, separation, yards after the catch, contested catches. They judge how much of his production is his own mostly by watching film, and by "with and without" comparisons. Fantasy analysts project a player who changes teams by carrying his target share and depth to the new team, then adjusting for its vacated targets, its QB and its pass rate. Analytics groups in other sports use player-and-team models (adjusted plus-minus, mixed models with player and team effects) and stability studies of which numbers repeat.

## Analogies

- **Labor economics: the worker and the firm.** Wages are split into a worker's part and a firm's part using people who change jobs (the AKM design). Whatever moves with the person is his; whatever stays with the firm is the firm's. It suggests looking at movers first, and at what the new team does to every arrival.
- **Wine: the grape and the vineyard.** The same grape planted in different soil keeps its character (its style), but how good a given vintage is depends on the vineyard and the year. It suggests that "what kind of player" and "how good this season" are two different questions, with different owners.

## The data menu (W30)

Plain facts: what we have, its years and level of detail, and when it's known. No ideas.

**Movers.** Players who changed teams between consecutive regular seasons, 2009-2024, with both seasons over a volume bar (QB 150 attempts; RB 50 carries and targets; WR, TE 30 targets):

| Position | Season pairs | Movers | Movers a season |
|---|---|---|---|
| QB | 417 | 62 | 4.1 |
| RB | 822 | 167 | 11.1 |
| WR | 1,218 | 238 | 15.9 |
| TE | 463 | 80 | 5.3 |

**Sources** (all free, all in `DATA_SOURCES.md`):

| Source | Level | Years | Main columns for style | Known |
|---|---|---|---|---|
| Play-by-play (`load_pbp`) | play | 2006 on (receiver on incompletions from 2009) | passer, receiver and rusher ids; air yards; yards after the catch; expected YAC (`xyac`); completion probability and CPOE; pass length and location (location is largely the stadium scorer's, F621); run location and gap; scrambles; QB hits and sacks; EPA; touchdowns | Kickoff + 1 day |
| Participation (`load_participation`) | play | 2016-2024 (2025 is the vault) | every player on the field (ids); formation and personnel; defenders in the box; pass rushers; time to throw; pressure; **the targeted receiver's route only** (one vocabulary for 2016-2022, a different one from 2023); man or zone and coverage type (2018 on) | After the season (retrospective) |
| Next Gen Stats (`load_nextgen_stats`) | player-week, players over NGS's volume bar | 2016 on | Receiving: cushion, separation, intended air yards, share of the team's air yards, YAC over expected. Passing: time to throw, aggressiveness, air yards to the sticks, completion over expected. Rushing: efficiency, share of carries against 8+ in the box, time to the line, rushing yards over expected | The day after the week |
| PFR advanced (`load_pfr_advstats`) | player-week and season | 2018 on | Receiving: yards before and after the catch, broken tackles, drops, depth of target. Rushing: yards before and after contact, broken tackles. Passing: bad throws, on-target rate, pocket time, pressure, play action and RPO attempts, scrambles. Defense: targets and completions allowed, depth of target against, missed tackles, pressures, hurries, blitzes | About a week behind |
| FTN charting (`load_ftn_charting`) | play | 2022 on | play action, screen, RPO, motion, QB out of the pocket, catchable ball, contested ball, created reception, drop, throw-away, number of blitzers | Kickoff + 14 days (history) |
| Snap counts (`load_snap_counts`) | player-game | 2013 on | offense, defense and special teams snaps and shares | Kickoff + 1 day |
| Players and weekly rosters | player; player-week | rosters 2002 on | height, weight, birth date, draft year, round and pick, position; which team each week | Daily |
| Combine (`load_combine`) | player | 2000 on | 40-yard dash, bench, vertical, broad jump, 3-cone, shuttle, height, weight (many players skip drills) | The day after the combine |
| Draft picks, trades, contracts | player; transaction | draft 1980 on; trades 2002 to April 2026 (with dates); contracts by year signed only (OverTheCap) | draft capital; trade dates; contract value and APY | After each event |

**Our own outputs that describe a player** (walk-forward histories, readable through the registry):
- roles-archetypes: usage rates per role (the role table);
- VOE: job values per player-season (F440-F442);
- skill-over-expected: 12 traits, shrunk;
- stabilization: how many chances until each rate is real;
- qb-talent: QB ratings;
- context: expected air yards, pass rate and the like per play;
- schemes-v2: the team's scheme;
- aging: rate curves by age;
- player-opportunity: opportunity forecasts.

**What free data can't see:**
- every receiver's route on every play (only the targeted one's);
- where a receiver lined up (slot or wide) as a column;
- separation by route;
- a receiver's blocking;
- the player-tracking data itself;
- why a coach uses a player the way he does;
- a player playing hurt.

Free agency signings have no exact date (the weekly roster shows the move); trades do.

## CEO hunches

*Waiting for the CEO.*

| # | Hunch | CEO's confidence | Claude expects | What the usual way says | How the exploration will test it |
|---|---|---|---|---|---|
