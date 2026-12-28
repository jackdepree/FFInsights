# Data sources

> Every source PCF uses, how far back it goes, when it updates, and **when its data counts as "known"** (rule c).
> **nflverse (`nflreadpy`) is the backbone, the Bible.** Everything else adds to it.
> Facts here were verified on **2026-10-30** against the nflverse release listing and live loads, and corrected the same day by the [package-scaffold profile](../projects/package-scaffold/EXPLORATION.md). Re-verify a source before relying on a detail that may have changed.

## Rules for using sources

### Trust tiers
| Tier | What | Rule |
|---|---|---|
| **1: Structured and maintained** | nflverse | The backbone. Use it freely. |
| **2: Unofficial or public APIs** | ESPN, Sleeper, Fantasy Football Calculator | Always save the raw response. Expect breakage and have a fallback. Use for extra signal, case studies and benchmarks. |
| **3: Free tiers with limits** | The Odds API, College Football Data, Open-Meteo | Budget guards. Keys live in `pcf/.env` and in Actions secrets. |
| **4: Unstructured text** | RSS feeds, Reddit | Save the text plus timestamps. A compiler turns it into structured signals (e.g. sentiment). Nothing becomes a feature without an exploration first. |

### Known-at rules
`known_at` is **the earliest moment PCF could have had this data, in this form, for a live prediction.** Every row in the data layer carries one.
- When a source publishes a timestamp (`dt`, `trade_date`, `scrape_date`), use it, **after checking it records first availability and not a later re-pull** (FTN's `date_pulled` doesn't; see its row).
- When it doesn't, use the conservative rule in that source's table below.
- If unsure, pick the later time. Being a little late costs a little accuracy. Being early is leakage.

### Revisions and snapshots
Some sources get corrected after the fact: stat corrections, roster moves, updated depth charts. Loading them today can show information that wasn't true at the time.
- **Sources that change** (rosters, depth charts, injuries, rankings, ADP, lines): keep **dated snapshots** of what we pulled and when. For nflverse these are stored as **change logs** (a full copy, then only the rows added or removed), recorded daily into `pcf-data` by the `snapshot-nflverse` Actions job (`data-layer`).
- **Stable history** (past seasons' play-by-play, combine, draft): keep the latest version only. nflverse re-uploads past seasons; each replacement gets a **revision report** that flags changes to watched columns (`data-layer#F2`).

### Manual downloads
**Never recurring.** A one-time download for a research case study is fine (e.g. Big Data Bowl). Anything needed weekly or monthly must be automated.

## How ids join

| Id | Meaning | Where it comes from |
|---|---|---|
| `gsis_id` | **The player id.** Everything joins on it. | nflverse (`players`, rosters, stats) |
| `game_id` | **The game id**, e.g. `2026_08_CAR_GB` | nflverse (`schedules`, play-by-play) |
| `game_id` + `play_id` | **The play id** | nflverse play-by-play. FTN maps to it via `nflverse_game_id` and `nflverse_play_id`. |
| ESPN, PFR, Sleeper, Yahoo ids, … | Other player ids | Mapped to `gsis_id` by `load_ff_playerids` (ESPN prop athletes matched 99.7–99.9% for 2024+) |
| PFR id (`pfr_player_id`, snap counts) | Pro Football Reference's player id | Mapped to `gsis_id` through nflverse's `players` file (99.93% of snap-count rows), not `load_ff_playerids` (82%, fantasy players only): cleaning-port#F17 |
| ESPN event id | ESPN's game id | Mapped to `game_id` through the `espn` column of `load_schedules` (100% matched) |
| The Odds API event id | The Odds API's game id | Matched to `game_id` by home team, away team and kickoff date |

## Tier 1: nflverse (`nflreadpy`)

"Updates" is in-season timing as observed. For example, Thursday night's game was in play-by-play by 11:37 UTC the next morning.

### Plays and games
| Source (loader) | Level of detail | Years | Updates | Known-at rule | Feeds |
|---|---|---|---|---|---|
| Play-by-play (`load_pbp`) | play | 1999→ | Morning after each game | Kickoff + 1 day | Context, VOE, team efficiency, tags, nearly everything |
| Schedules (`load_schedules`) | game | 1999→ | Several times a week | Three columns (`timeline`). Game facts (date, roof, surface, rest): at schedule release; PCF uses the start of week 1, since release dates aren't recorded. Playoff games: the start of their own week, when the matchup is set (grain-tables#F14). **Lines:** spreads and totals 1999→, moneylines 2006→. They sit *near* the closing line (they match ESPN's close in 45–84% of games), so treat them as known at kickoff. Scores: kickoff + 1 day. **Head coaches** are in the pregame part (known at kickoff), except each team's coach for its first regular-season game, which is also in `team_game.opening_coach`, known at the start of week 1, since hires are announced in the offseason (decision 0025). | Environment, Elo, baselines, closing-line fallback |
| FTN charting (`load_ftn_charting`) | play | 2022→ | About 1–2 weeks behind (week 7 on Oct 30) | **History:** kickoff + 14 days. **Live:** our own fetch time. Not `date_pulled`: whole seasons were re-pulled later (2022–23 all show 2024-09-06), so it isn't first availability ([exploration](../projects/package-scaffold/EXPLORATION.md)). | Context, roles, schemes, line play |
| Officials (`load_officials`) | game | 2015→ | Preseason assignments, then weekly | Kickoff − 2 days | Referee crews (parked) |

### Players and usage
| Source (loader) | Level of detail | Years | Updates | Known-at rule | Feeds |
|---|---|---|---|---|---|
| Player stats (`load_player_stats`) | player-week | 1999→ | Morning after | Kickoff + 1 day | Baselines, every player expert |
| Team stats (`load_team_stats`) | team-week | 1999→ | Morning after | Kickoff + 1 day | Team experts |
| Snap counts (`load_snap_counts`) | player-game | 2013→ | Morning after | Kickoff + 1 day | Participation, fatigue, vacated opportunity |
| ⚠️ **Participation** (`load_participation`) | play (who was on the field, routes, coverage, pressure, time to throw) | 2016–**2025** | **After the season only** (last update Feb 2026; no 2026 data) | The day after the Super Bowl | **Training only.** See the callout below. |
| Next Gen Stats (`load_nextgen_stats`) | player-week | 2016→ | Morning after | The day after the week ends. Week 0 (season totals): the day after the regular season. NGS numbers the Super Bowl one past the schedule (timeline#F11). | Context, QB talent, separation, time to throw (weekly). **Receiving (`stat_type="receiving"`: separation, cushion) signed off by the CEO for modeling, 2026-12-10** (retro 11: "As long as it's free and as long as we can access it consistently, we can totally use it") |
| PFR advanced stats (`load_pfr_advstats`) | player-week | 2018→ | About a week behind (week 7 on Oct 30) | The Tuesday after the following week (conservative) | Pressure, drops, broken tackles |
| Expected fantasy points (`load_ff_opportunity`) | player-week | 2006→ | Morning after | Kickoff + 1 day | Opportunity quality (benchmark) |
| ESPN QBR (nflverse-data release `espn_data/qbr_week_level.parquet`; nflreadpy 0.1.5 has no loader) | player-week (QB), qualified passers only; regular season and playoffs | 2006→ | Weekly, from ESPN via nflverse | The Tuesday after the week (conservative; ESPN posts the day after): a week's or season's QBR is never known before its games are played. **ESPN may re-state past values** (its opponent adjustment and model change), and nflverse keeps only the current ones | Signed off by the CEO, 2026-12-07 (retro 9: "We can totally use the QBR from ESPN"); first read by I607 (D9). Joins by `player_id` = ESPN id → `gsis_id` (id map; 97% of rows, all from 2018); `week_num` matches nflverse's week (99.3%, 2016-2024). `qbr_total` is opponent-adjusted, `qbr_raw` isn't |
| Depth charts (`load_depth_charts`) | player-snapshot | 2001→ | **Daily** from 2025: snapshot rows with `dt` and **no `season` or `week`**. Daily snapshots keep listing players on injured reserve, the practice squad or cut (16% of rows); PCF drops them by roster status (grain-tables#F15). Weekly rows through 2024. | `dt`. Older weekly-format years: the start of that week. | Participation, roles, vacated opportunity |
| Weekly rosters (`load_rosters_weekly`) | player-week | 2002→ | Daily during the season | Membership: the start of that week. **`status`** (from 2019 it marks the game-day inactives, `INA`): **1 hour before the team's kickoff** (`status_known_at`, grain-tables#F4). Before 2016 `status` is the player's last of the season, not that week's: don't use it as weekly (grain-tables#F11). | Joining, team membership, the `player_game` spine |
| Rosters, players (`load_rosters`, `load_players`) | player | 1920→ | Daily | Snapshot date | Bio, age, position |
| Id map (`load_ff_playerids`) | player | — | Regularly | — | Joining all non-nflverse sources |

### Health, people and the offseason
| Source (loader) | Level of detail | Years | Updates | Known-at rule | Feeds |
|---|---|---|---|---|---|
| Injuries (`load_injuries`) | player-week (game status plus Wed–Fri practice status) | 2009→ | During each game week | **`date_modified`** (when the report was last changed). Without it (2009, 2025→, whose files have no such column): **when the final report reaches nflverse's file**: noon ET the day before a Saturday, Sunday or Monday game, noon ET on the day of any other, or an hour before an earlier kickoff. Too early for 0.85% of 2021–2024 reports (prediction-ledger#F9). The file updates once a day, 9–12 ET (#F8). Earlier rules: noon the day before every game was too early for 6–7% (timeline#F4), and kickoff − 12 hours hid every report from the Saturday run (#F1). | Injury & fatigue, vacated opportunity |
| Combine (`load_combine`) | player | 2000→ | After the combine (March) | The day after that year's combine ends; without its dates, the first day of the draft (offseason dates file) | Prospects |
| Draft picks (`load_draft_picks`) | player | 1980→ | After the draft (late April) | The day after the draft ends (leans late) | Prospects, aging, dynasty |
| Contracts (`load_contracts`, OverTheCap) | player-contract | Signing years through 2026. Only the year signed, no exact date. | Regularly | Use our snapshot date, because the year signed alone is too coarse for point-in-time. Exception: the `contract` table dates a row like that year's draft, for offseason models only (decision 0096) | Contract & motivation (parked) |
| Trades (`load_trades`) | transaction | 2002→ | When trades happen (the file stopped in April 2026: timeline#F7) | The end of `trade_date` | Timeline, vacated opportunity |
| FantasyPros ECR (`load_ff_rankings`) | player-ranking | `type="all"`: archived history, Dec 2019→. `"draft"` and `"week"`: the current snapshot only. | Weekly in season | The end of `scrape_date` | Crowd expert, ECR benchmark. The weekly positional ranks are `player_game.ecr`, only for games after the snapshot (one Friday snapshot a week from 2021, weeks 2–17: baselines#F1, #F2) |

> ⚠️ **Participation is post-season only. This is why Context and VOE each come as two experts** (`context-live` / `context-retro`, `voe-live` / `voe-retro`; rule m).
> **Before 2023, `was_pressure` is empty on every sack** (context-v2's fourth look, 2026-11-21): 1,321 of 1,321 in 2018, and about 4% of other dropbacks; from 2023 it is set on 99.9% of sacks. Count a sack as a pressure, or "sacks per pressure" loses its sacks from the denominator.
>
> **Two traps found in context-v2's first look (2026-11-20):** `route` is one route per play, the **targeted receiver's** (empty when there's no target), not every receiver's; and `time_to_throw` is missing on 98% of sacks, so a model given time to throw learns the sack from the gap.
>
> Play-level fields like routes run, coverage type, pressure and time to throw arrive only after the season ends. The old Context and VOE models were built on them. A model *trained* on these fields can't be *fed* them for live, mid-season predictions. That mismatch (train/serve skew) silently breaks a model in production.
> So every expert declares a `cadence` in the registry:
> - **in_season:** uses only fields available live: play-by-play, FTN charting (with its lag), daily depth charts, weekly snap counts, Next Gen Stats and PFR advanced stats.
> - **retrospective:** updated between seasons, and may use participation. Useful for player value, archetypes and next-season priors.
>
> Where an idea needs both, it becomes two experts.
>
> **Season summaries of participation live in `team_season.charted`** (decision 0026): each team's charted traits for a season, known the day after its Super Bowl, with `prior_for` (the season + 1) marking the first season an in-season model may use them, as a prior.

## Tier 2 to 4: other free sources

| Source | Tier | What | Status | Known-at rule | Feeds |
|---|---|---|---|---|---|
| **ESPN odds and props** | 2 | Game lines (open/close, with prices) and player props (open/current lines, no prices) | ✅ **Collecting.** History 2022→ (deep from 2024). See [the exploration](../projects/odds-collection/EXPLORATION.md). | History: open and close only, never "the line at time t". Live: our fetch time. The opener as a table part (`team_game.openers`, td-expert I118): the start of the game's week + 2 days (rule `espn_openers`) | Market, props board, closing line value |
| **ESPN news, injury notes and transactions** | 2 | Headlines and summaries (league and 32 teams), one written note per listed player, every signing, cut, reserve-list move and trade | ✅ **Collecting** from 2026-12-22, twice a day (`collect-news.yml`, into pcf-data; signed off by the CEO, 2026-12-22). Past transactions: one-time download, back to at least 2010 (the CEO: "I give the go-ahead"), in `raw/espn_transactions/` | Live: `first_seen_utc`, our fetch time. Past transactions: the day only, so known from the next day | Prices, news & off-field |
| **The Odds API** | 3 | Game lines and props **with prices**, incl. FanDuel and anytime TD | ✅ **Collecting** since 2026-10-28 (free tier, ~410 of 500 credits/month) | Our fetch time | Props board, TD props, market |
| **Open-Meteo** | 3 | Weather forecasts and history, no key | ✅ **In the tables** (environment's build, 2026-11-27, decision 0057: `game.weather` and `game.weather_observed`, built by `pcf.data.tables.weather.build_weather` from `pcf.data.sources.open_meteo`). The CEO signed it off for environment, 2026-11-27: "We should definitely use open meteo as our source or another source that can give us forecasts of weather before hand"); history fetched for environment's exploration (1999-2024 observed, 2022-2024 forecasts); live forecasts collected into `pcf-data` from 2026-11-27 (`raw/open_meteo_live/`, decision 0054) | Forecast: issue time. History: kickoff. In the tables: `game.weather` is known at kickoff (the archived forecast from 2022, the observed archive as a stand-in before, `wx_source` says which; domes calm, dry and 70°F); `game.weather_observed` is known the day after the game (an after part, outdoor games only) | Environment; the wind bet's paper bet (today's forecast, read at each scheduled ledger run: `open_meteo.forecast_now`, known at its fetch time) |
| **Wikipedia team-season pages** (coaching staff) | 4 | Each team's head coach, offensive and defensive coordinators by season (2006-2024): the season infobox (a row can list a mid-season change, with a note such as "fired October 31" or "interim") and the final staff box (`{{NFL final staff}}`, the staff at the season's end) | ✅ **Fetched** 2026-12-01 (the CEO's sign-off, 2026-12-01: "if we can get the data for the coordinators each year, then we should get it. If it's free and if you can get it"; night batch N7's I251, decision 0068). `pcf.data.sources.wikipedia_staff`: one plain `/wiki/<Season>_<Team>_season` article page per team-season (robots.txt disallows `/w/` and `/api/` for automated clients, so the API isn't used), one request at a time with a 1.5 s pause, gzip, a generic client name. Only the infobox and the staff lines are kept, under `raw/wikipedia_staff/`; the table is `interim/coordinators/coordinators.parquet`. Text is CC BY-SA 4.0 (attribute Wikipedia when a page shows it). **Coverage:** all 608 team-seasons 2006-2024 fetched, none failed. **The fill** (the CEO, 2026-12-01: "yes fill in the missing pieces from Wikipedia"): every coach linked from a season page's head coach or coordinator rows (528 people) has his own page's infobox read (`raw/wikipedia_staff/coaches/`), and his NFL coordinator stints ("Tennessee Titans (2008–2010), Offensive coordinator") fill the team-seasons whose page names none; `oc_src`/`dc_src` say which ("season page" or "coach pages"). Where both name someone they agree 99% of the time (OC 329 of 332, DC 371 of 376). The DC is now named for 565 of 608 (93%) and the OC for 563; by season (OC/DC): 2006 30/32, 2007 30/31, 2008 28/30, 2009 26/26, 2010 27/24, 2011 26/25, 2012 31/30, 2013 32/32, 2014 31/32, 2015 32/31, 2016 30/32, 2017 30/31, 2018 30/31, 2019 29/31, 2020 28/28, 2021 30/31, 2022 30/29, 2023 32/29, 2024 31/30. A missing name can also mean a team had no one with that title (a head coach calling his own defense). Mid-season changes are flagged, but a page sometimes names only the first holder (2006 Baltimore's OC); a coordinator never linked from any season page isn't found | **Retrospective.** The pages are written after the season. A season's opening coordinators are hired in the offseason, so `oc_open` and `dc_open` are known by week 1 (in-season models may read them as known at the season's start, or last season's row as a prior). A mid-season change is flagged (`*_changed`) but its date is only in the note's prose, so an in-season model must not read the season's later holder before the week it happened | Coaches and schemes (I251's coordinator read), `game-script`, `team-strength` |
| **Sleeper API** | 2 | Trending adds and drops, players | ○ To explore | Fetch time (snapshots) | Crowd expert, case studies |
| **Fantasy Football Calculator** | 2 | ADP by format | ○ To explore | Fetch time (snapshots) | Crowd expert, ADP benchmark |
| **College Football Data** | 3 | College stats, recruiting, draft | ○ Key in `.env`; approved for use by the CEO, 2026-12-18 (retro 13: "Yes I accept usage of the college football data"); first reader I940 (D13) | Game date (college stats). Draft data at the draft. | Prospects |
| **RotoGuru** | 3 | Past DFS salaries (DraftKings, FanDuel), 2014-2021 | ✅ One-time research download, 2026-12-22, complete: every regular-season week, 55,441 DraftKings and 58,835 FanDuel rows; a salary of 0 or blank means missing (547 and 2,799 rows) (the CEO: "Yes, use Roto Guru as a one-time download"). Copyrighted: stays in `data/`, never published | Salaries are set early in the game week; the pages carry no timestamp | Salary model for the stacking tool, H286, H287 |
| **RSS feeds** (team sites, ESPN, NFL.com, Google News) | 4 | News articles | ○ To build | Publish time | News & off-field |
| **Reddit** (free app registration) | 4 | Posts and comments | ○ CEO to register the app | Post time | News & sentiment |

Collected data (lines, snapshots) can't be re-downloaded, so it lives in the private `jackdepree/pcf-data` repo (rule g). Everything else is cached locally in `pcf/data/` and can be rebuilt.

### Research-only exception: Big Data Bowl
The NFL's free full-tracking samples: every player's position 10 times a second, for a few weeks of a season. **A one-time manual download from Kaggle, for case studies only** (e.g. exploring context, roles, separation). Never a dependency of the weekly pipeline. **Terms read 2026-12-26: non-commercial use only, no passing the data on;** the plan, editions and handling are in [`../projects/truth-data/PLAN.md`](../projects/truth-data/PLAN.md). The CEO wants it for experiments only (2026-12-26).

### Looked for: charting before 2016 (2026-12-23)
The CEO asked for a one-time download of participation, play calls or routes before 2016. **None found free.** Searched and opened pages only; nothing downloaded.

| Source | What it is | Use |
|---|---|---|
| **StatsBomb (now Hudl) Tom Brady data**, `github.com/hudl/amf-open-data` | Brady's games, 2016-2022: about 16 to 20 a season. Dictionaries list ball placement at the catch, timed pressure events with the rusher's name, formation, personnel, blitz, play action, throwaways, and tracking. Not before 2016 | **Not used: the CEO skipped it, 2026-12-23.** Could have seen two things the pass map calls unseen: ball placement (H318) and when pressure came (H317). One main QB, so no player-to-player claims. **Terms:** research; no commercial use of the data *or analysis derived from it*, so nothing from it may enter a betting product; no passing it on; credit with their logo; they ask users to register a name and email. Whether every column is filled, and for both offenses, is unchecked |
| Kaggle, `toddsteussie/nfl-play-statistics-dataset-2004-to-present` (public domain) | Plays 2004-2019. Its "participation" is snap counts per game, not who was on each play. Read again 2026-12-28: that table starts at game number 56170, the 2014 season, so it reaches no further back than ours (2012) | No: we have it |
| nflsavant.com | Plays 2013 on, taken from nflverse | No: the same data |
| Armchair Analysis | Site refused access | Unknown |
| Football Outsiders charting (2005-2015) | No public download found | Unknown |

What we do have before 2016: shotgun, no-huddle, throw depth and side, run gap, QB hits, scrambles (play-by-play, 2006 on) and snap counts per game (2012 on).

## Deliberately not used

| Source | Why not |
|---|---|
| PFF exports | Paid, and redistributing them breaks their terms. Reopened by the CEO for experiments only, 2026-12-26; Claude advises against: their terms (read that day) bar giving the data to generative AI tools and building a competing product |
| Scraping Pro Football Reference | Blocks scrapers and limits request rates. nflverse already serves much of PFR's advanced data. |
| X / Twitter | The API is paid |
| Sportsbooks' internal endpoints | The most terms-of-service-sensitive option. ESPN and The Odds API cover what we need. |
| Any recurring manual download | Can't be automated. See *Manual downloads*. |

## Known gaps

| Gap | What it limits | Workaround |
|---|---|---|
| Film grades | Player grading | Statistical grades: VOE (value over expected) |
| Full player tracking | Separation, coverage and route detail | Weekly Next Gen Stats aggregates. Big Data Bowl for research. |
| **Live play-level participation** | Context, VOE, roles and coverage, in-season | See the callout above: live-only fields, or retrospective experts |
| Detailed practice reports (beyond the injury report) | Injury & fatigue | Practice status from `load_injuries`, and news |
| Prop lines, 2025 weeks 14–22 | Prop backtests for those weeks | None free. Exclude those weeks. |
| Prop **prices** before 2026-10-28 | Prop edge sizes in backtests | Assume −110 for over/under. Real prices from The Odds API going forward. |
| Touchdown-scorer odds before 2026-10-28 | TD-prop backtests | The Odds API from now on |
| Weather forecasts | A before-the-game weather tag | Game-time readings only (`temp`, `wind`, known after the game); 2022 has them for 54% of outdoor games, 2023 for 79% (tag-tables#F15) |
| Kickoff times in 1999 | Primetime and other time-of-day splits for 1999 | None: 1999 games get a 1 PM stand-in. 2000–2005 night games, written "09:00", are moved to 9 PM by `standard.schedules` (tag-tables#F13) |
| Exact line timing in ESPN history | "Line at time t" features | Use opening and closing lines only |
| **Targets in the player stats table, 2003-2008** (3 to 67 a season, against about 17,500); its receiving EPA leaves out incompletions in those years. Play-by-play names an incompletion's receiver by jersey, with no id | Every target share, target rate and EPA a target before 2009 | Rebuild targets from play-by-play, filling a missing receiver id from the game's roster by team and jersey (95.5-98.8% of pass attempts found). In the package since aging's build: `pcf.experts.aging.data` (with `pass_targets`). **The assembled `player_game` table carries the stats table's `targets`**, which wins a join that also brings a rebuilt one: drop it first (aging's build found 2003-2008 a third short that way; decision 0056, call 1) (aging's exploration and build) |
| **Camp bodies on the 2016 week-1 rosters**: about 780 players listed for week 1 only, with no snap on their side (other snap seasons have far fewer) | Any count of rostered players in 2016, and anything read as "still in the league" in 2017 (it looked 18 points low) | Drop a player-season whose only roster game is week 1 with no snap on his side, in snap seasons (2013 on) (aging's build, decision 0056, call 3) |
| Injury notes in play-by-play before 2005 | A per-play injury label for 1999-2004 | Free text before 2005 ("Eaton injured on play"); the fixed form "TEAM-##-Name was injured during the play" from 2005 |
