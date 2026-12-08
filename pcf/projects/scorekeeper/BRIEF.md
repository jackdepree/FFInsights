# Brief: Scorekeeper (`scorekeeper`)

> Retro 10's pitch C, picked by the CEO on 2026-12-08 ("I think we should go with all three, A, B, and C"). Kicked off the same day, after player-style's brief (the CEO: "Scorekeeper"). W34: the pitch gave the gap and a method; the hunches come from the CEO, here, before any research.

**Status:** draft (kickoff, 2026-12-08: the usual way, analogies, the data menu; waiting for the CEO's hunches) · **Layer:** expert · **Cadence:** retrospective, then in_season (from the pitch)

## The usual way

Charting services (PFF, Sports Info Solutions, FTN) don't trust the official play-by-play for anything judged by eye, so they re-chart every play with their own staff. That swaps the stadium's stat crew for their own charters and their own review. In other sports, analysts check a recorder by asking whether the same players get different numbers at home and on the road. Baseball's official-scorer studies use this for hits against errors, and basketball studies use it for home-crew assists and blocks. They then fit a model with a stadium (or scorer) effect beside the player and team effects. Survey and psychometrics groups add a reliability figure per measure, the share of its spread that's real, and use it to correct the slopes of models that read the measure (errors in variables).

## Analogies

- **Judges in figure skating and gymnastics.** Each judge has a lean (for their own country, or just harsher on everyone), and the sport separates the skater's score from the judge's using panels where judges and skaters cross. Many-facet models put a skater, a judge and an element in one fit. It suggests treating the stadium crew as the judge and the visiting teams as the skaters who pass through every panel.
- **Weather stations that move.** A thermometer moved across town, or given a new shelter, shows a jump that isn't the climate. Climate records are "homogenized" by comparing each station against its neighbours around the move date. It suggests looking at the seasons when a team changed stadium, or a column's source changed, as the breaks that show the recorder.

## The data menu (W30)

Plain facts: what we have, its years and level of detail, and when it's known. No ideas. Profile: `explore/data_menu.py`, output `explore/data_menu.txt` (seasons ≤2024; the 2025 vault stays sealed).

**Who records what.**
- **Play-by-play's charted columns** come from the NFL's game statistics feed. A stat crew at each stadium enters them, and the league reviews them after the game. Our data has no column naming the crew, so the stadium (and its home team) is the stand-in.
- **Participation's tracking columns** come from Next Gen Stats' chips and the league's charting: time to throw, pressure, coverage and the targeted receiver's route.
- **FTN** is one outside company's charters, watching film.

**Play-by-play** (`load_pbp`; play; known kickoff + 1 day), share of regular-season plays with the column filled:

| Column | Years filled | Fill |
|---|---|---|
| Pass location (left, middle, right) and pass length (short, deep) | 2006 on | 87% in 2006, 93% from 2008 |
| Air yards | 2006 on | 93-94% |
| Yards after the catch, on catches | 2006 on | ~100% |
| Receiver on incompletions | 1999-2002, then 2009 on | ~95% to 2017, falling to 88% by 2024; ~1% in 2003-2008 |
| Run location (left, middle, right) | 1999 on | 95-99% |
| Run gap (end, tackle, guard), on outside runs | 1999 on | ~100% |
| QB hit flag | 1999-2002 and 2006 on (none in 2003-2005) | 5-6% of pass plays to 2002; 11-12% in 2006-2008; 14-15% from 2014 |
| Tackles: solo, assisted, with assist; tackle for loss; passes defensed | 1999 on | ids on each play |
| Stadium id and name; home team; roof; surface; neutral site | 1999 on | every game |

**Stadiums, 1999-2024:**
- 6,692 regular-season games in 62 stadium ids, 30-34 in use a season.
- 59 neutral-site games: London, Mexico City, Germany, and a few moved for weather.
- 6 of 829 team-seasons had home games in two stadiums.
- **Stadium changes** (a new building, or a team moving): Atlanta 2017, Dallas 2009, Indianapolis 2008, Minnesota 2016 (two seasons elsewhere before it), San Francisco 2014, the Rams (St. Louis to Los Angeles 2016, SoFi 2020), the Chargers (San Diego to Los Angeles 2017, SoFi 2020), the Raiders (Oakland to Las Vegas 2020), the Giants and Jets (MetLife 2010).
- **Shared buildings:** the Giants and Jets share MetLife, and the Rams and Chargers share SoFi. Two home teams in one building is the same building with two tenants. The crew may be the same or not; the data doesn't say.

**Participation** (`load_participation`; play; known after the season, retrospective), share of pass plays filled:

| Column | 2016-2017 | 2018-2022 | 2023-2024 |
|---|---|---|---|
| Time to throw | 93-94% | 93-94% | 93% |
| Pressure flag | 93-94% | 93-94% | 100% |
| Targeted receiver's route | 92% | 89-90% | 90% (a new vocabulary) |
| Man or zone; coverage type | none | 92-93% | 100% (new labels) |
| Defenders in the box; number of pass rushers | ~100% | ~100% | 100% |
| NGS air yards | 93-94% | 89-93% | none |
| Formation; personnel | 99-100% | 99-100% | 100% (new labels) |

Earlier findings on these columns (F510, F522): participation's pressure flag shifted in 2021, while PFR's pressures didn't.

**FTN charting** (`load_ftn_charting`; play; known kickoff + 14 days in history), 2022-2024, 137,899 plays. Filled ~100%:
- motion, play action, screen, RPO, QB out of the pocket;
- interception-worthy, throw-away, catchable ball, contested ball, created reception, drop;
- blitzers, pass rushers, defenders in the box.

Starting hash and QB location are 96% filled, and the read thrown 84%.

**Other recorders we can compare against:**
- **PFR advanced** (2018 on, player-week): pressures, hurries, drops, broken tackles, missed tackles, on-target throws. It's charted by Sports Info Solutions.
- **Next Gen Stats** (2016 on, player-week): separation, cushion, time to throw, and the over-expected numbers, all from tracking.
- **Snap counts** (2013 on).
- **Officials** (2015-2024, about 2,744 games, 304 officials, by game and position). This is the on-field crew, not the stat crew.

**Our own outputs that touch this:**
- **referee-crews:** crew effects on penalties.
- **environment:** weather, roof, surface.
- **context:** expected air yards, pass rate.
- **Experts that read a charted column:** line-play, dline-play, schemes-v2, roles-archetypes, player-style's road-only tackle measures.
- **Earlier findings:**
  - F621: pass location is the stadium's;
  - F643: FTN's contested catches don't repeat;
  - player-style's H194: a stadium's assisted share repeats +0.76 against a defense's road games' +0.13.

**What free data can't see:**
- who the stat crew was at each game, or when a crew changed;
- the league's post-game corrections (we see the corrected feed, not the first one);
- any re-charting of the same play by two sources before 2018 (PFR), or before 2022 (FTN, play level);
- the tracking data behind participation's flags;
- why a column's definition changed in a given season.
