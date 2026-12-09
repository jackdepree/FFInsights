# Brief: Scorekeeper (`scorekeeper`)

> Retro 10's pitch C, picked by the CEO on 2026-12-08 ("I think we should go with all three, A, B, and C"). Kicked off the same day, after player-style's brief (the CEO: "Scorekeeper"). W34: the pitch gave the gap and a method; the hunches come from the CEO, here, before any research.

**Status:** agreed in direction, 2026-12-08 (the CEO, after the second look: "I like the full cleaning expert option"). No-noise target approved by the CEO, 2026-12-08 ("Yes I approve the road-only rate as the scorekeeper no noise target"); ready for the build chat · **Layer:** expert · **Cadence:** retrospective, then in_season (the stadium effects fit on completed seasons are known before kickoff)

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

## CEO hunches (2026-12-08, word for word)

| # | Hunch | CEO | Claude (as worded) | Data wall (W26) |
|---|---|---|---|---|
| H197 | "I am 75% confident that we will only find three or less trends where the stadium is linked to changes in observations." | 75% | 35%; about 5 columns (80% 3 to 8) | The stat crew isn't named. The stand-in is the stadium. |
| H198 | "I am 60% confident that we will find two or more features that show a statistically significant difference over time that can not be explained by anything else other than the observers or stat crews." | 60% | 75%; about 3 columns (80% 1 to 5) | The recorder's changes aren't logged. The stand-in is a break a second recorder or the outcome doesn't show. |

The CEO: "I think this project is pretty simple and I am having a hard time thinking about any more hunches."

**Why my numbers differ.** For H197, four columns already lean on the stadium in our own files or would surprise me if they didn't:
- pass location (F621);
- assisted tackles (H194: a stadium repeats +0.76, a defense's road games +0.13);
- QB hits;
- passes defensed.

All four are counted by eye at the stadium. For H198, one break is already on file: participation's pressure flag in 2021 (F510, F522), which PFR's pressures don't show. So one more break would make it hold.

## The columns in play

Each column is read as a rate on the plays it applies to. Fifteen from play-by-play and participation:

| Column | Recorded by |
|---|---|
| pass location: middle share | stat crew (eye) |
| deep share | stat crew (eye) |
| air yards | stat crew (eye) |
| yards after the catch | stat crew (eye) |
| run location: middle share | stat crew (eye) |
| run gap: end share | stat crew (eye) |
| QB hit rate | stat crew (eye) |
| assisted share of tackles | stat crew (eye) |
| tackles for loss on runs | stat crew (eye) |
| passes defensed on incompletions | stat crew (eye) |
| receiver named on incompletions | stat crew (eye) |
| time to throw | tracking |
| pressure | tracking and charting |
| man share | charting |
| defenders in the box | charting |

FTN's flags (2022-2024) are read the same way, but FTN is one company charting from film, so its stadium effect should be near zero. That makes FTN a control.

## Methods (football claims first; my picks, with the veto list below)

1. **The stadium (H197).** For each column, one fit per season on every regular-season play: the column's rate against an offense team-season effect, a defense team-season effect and a stadium-season effect. Visiting teams pass through every stadium, so the stadium's part is separated from the teams' (the many-facet design from judging). **A column counts as stadium-linked when:**
   - the stadium-season effects repeat from one season to the next in the same building, with r ≥ 0.2 and a 90% interval above 0 (stadiums bootstrapped);
   - their spread is at least half the defense effects' spread.

   A cheaper twin, reported beside it: the home-and-road contrast (F621's design).
2. **Breaks over time (H198).** For each column, the league's season rate, tested for a break, against a second reading of the same thing:
   - PFR (2018 on): pressures, hurries, drops, depth of target;
   - NGS: air yards to 2022, time to throw;
   - FTN (2022 on): drops, play action, screens;
   - the outcome: sacks, yards, EPA.

   **A break counts as the recorder's when:**
   - the column moves by more than its own season-to-season spread;
   - the second reading or the outcome doesn't move with it (its 90% interval for the change includes 0).

   The stadium moves (Dallas 2009, Atlanta 2017, the Rams, the Chargers, the Raiders, and so on) give team-level breaks too: the home games change building, the road games don't.
3. **Exploratory: errors in variables.** Each column's reliability (the share of its spread that isn't the recorder's) and how much it shrinks the slope of a model that reads it. This is reported, not a verdict.

**Technical calls (veto list):**
- seasons 2006-2024 for play-by-play columns, 2016-2024 for participation, 2022-2024 for FTN;
- neutral-site games are dropped from the stadium fit;
- a shared building (MetLife, SoFi) is one stadium;
- a 90% interval by bootstrap over stadiums (H197) or over games (H198);
- the stat crew is never named: the stadium stands in for it.

## What we expect (W16)

**A lab calibrating its instruments before pooling readings.** Most columns read the play. A handful, the ones a person counts by eye at the stadium, carry the stadium's lean, and a few columns jumped when their source changed. Scorekeeper should feed every expert that reads a charted column (line-play, dline-play, schemes-v2, roles-archetypes, player-style's tackle measures) a cleaned column and a reliability. It shouldn't redo referee-crews (penalties) or environment (weather, roof).

The few results we expect:
- about 5 columns stadium-linked (80% 3 to 8), with pass location and assisted tackles the clearest;
- tracking columns (time to throw) and FTN near zero stadium effect;
- about 3 recorder breaks (80% 1 to 5), with participation's 2021 pressure flag among them.

## The second look's pass rules and odds (written before any run, 2026-12-08; the CEO: "Yes please run the second look")

The CEO added a method: "I think we could also weigh road games heavier than home games when calculating schemes." It's tested in part 3 as the CEO's method, beside the plain and cleaned versions. It's a method, not a football claim, so it carries my odds only, and the CEO may add a confidence.

1. **The crew or the home team's scheme.** For each team-season and each column, four season-demeaned rates:
   - its offense at home;
   - its offense on the road;
   - its defense at home;
   - its defense on the road.

   A crew lean shows in both of the team's home-minus-road differences, offense and defense, because the crew counts both sides. A home team's scheme travels to its road games, so it cancels in each difference. **Crew's when** the offense and defense differences correlate across team-seasons, r ≥0.3 with the 90% interval (over teams) above 0. Claude 85% for each of run location, run gap, assisted share and pass location; 55% for each of QB hits, passes defensed and receivers named.
2. **The refit with the stadium effect alone.** The crew effect is the mean of the two differences. It's scored for its repeat into the next season in the same building, and the sack rate is read again. Claude 75% that sacks' repeat is within ±0.1 (the first look's −0.14 was the three-family fit).
3. **Schemes from road games (the CEO's method).** A team's scheme rate for a season is read four ways:
   - plain: all games equal;
   - road-weighted: road games ×3, about 75% of the weight;
   - road only;
   - cleaned: all games, less the stadium's effect fit on earlier seasons (W27).

   Each is scored by its r with the same team's **next-season road-only rate**. That's a target many crews record, so no single crew's lean sits in it. The comparison is the difference in r from plain, with a 90% interval over teams (bootstrap).
   - On the seven linked columns: Claude 80% road-weighted beats plain (interval above 0) on at least 3 of the 4 strong ones; 50% road-only beats road-weighted; 55% cleaned is at least as good as road-weighted.
   - On the unlinked columns (air yards, depth, YAC, tackles for loss): 70% plain ties or wins, since road games halve the sample.
   - Size on the strong columns: road-weighted r about +0.10 over plain (80% +0.03 to +0.20).

## The agreed brief (2026-12-08, after the exploration)

The CEO's direction: **the full cleaning expert** ("I like the full cleaning expert option"). It ships three things:
- a cleaned value on every play for the crew's columns;
- a reliability for each column and season;
- the recorder-break table.

The CEO's road-weighting rule stays beside it, as the simple baseline it must match.

### The question
For each charted column, how much of what the play-by-play says is the stadium's stat crew, and what would the column read with the crew taken out?

### Why it matters
- **The crew's columns are read as football today.** Run location and gap, pass location and assisted tackles feed line-play, dline-play, dline-run, context, schemes-v2 and player-style. Each of them fits part of a stadium today.
- **A model reading the raw columns keeps only 30-56% of its slope** on the strong four.
- **The break table stops season shifts from being read as football:** pressure in 2018, man coverage in 2023, assisted tackles in 2021.

### Terms (new)
- **Crew effect:** a stadium's lean on a column in a season. It's the mean of its home team's home-minus-road differences on offense and on defense (the second look's design), so the home team's own scheme cancels.
- **Cleaned column:** the play's value less its stadium's crew effect, fit on earlier seasons only (W27) and shrunk toward 0 by the seasons behind it.
- **Reliability:** the share of a team-season rate's spread that isn't the crew's.
- **Recorder break:** a season where a column's league rate jumps and a second reader or the outcome doesn't (H198's rule, read with a tight control).
- **Road-weighted rate:** the CEO's rule, road games weighted three to one.

### Builds on
| Source | What we use | Why |
|---|---|---|
| this exploration | the seven linked columns; the crew design; the breaks | what to clean, and how |
| F621, H194 | pass location and assisted share as the stadium's | the first two cases |
| PFR, FTN, outcomes | second readers | the break table's controls |
| `environment` | roof and surface | to check what the crew effect isn't |

**Already tried:**
- the three-family ridge fit, which gave sacks a negative stadium repeat (replaced by the crew design);
- the road-only rate, which loses half the sample on clean columns.

### Assumptions
1. **A crew's lean is stable within a building across seasons.** The strong four repeat +0.70 to +0.83. A crew change shows as a break, and the build checks stadium-season residuals for them.
2. **The home team's scheme cancels in home-minus-road.** The offense and defense differences agree at +0.69 to +0.88 on the strong four, which a scheme can't do.
3. **The weaker three (QB hits, passes defensed, receivers named) are partly the crew's.** They're cleaned only if cleaning beats leaving them raw on the target. Otherwise they ship raw, with their reliability.
4. **Shared buildings** (MetLife, SoFi) have one crew. The build checks the two tenants' effects against each other.

### Inputs and outputs
- **Inputs:** play-by-play 2006 on (participation and FTN only for the break table's controls), PFR 2018 on. All are known the day after a game. The crew effects come from completed seasons, so the in-season version knows them before kickoff.
- **Outputs, versioned:**
  - per play: the cleaned value of each cleaned column;
  - per stadium and season: the crew effect with its 80% interval;
  - per column and season: the reliability;
  - one break table (column, season, size, second reader, verdict).

  The walk-forward history uses only seasons before each row.

### Tests
- **No-noise target (approved by the CEO, 2026-12-08):** a team's next-season road-only rate on each cleaned column. It's recorded by many crews, so no one crew's lean is in it. The cleaned team-season rate must:
  - beat a shuffled version (crew effects assigned to random stadiums);
  - beat the plain rate (90% interval above 0) on the strong four;
  - tie or beat the CEO's road-weighted rate.
- **Downstream, reported:** the yardstick (crude-forecaster yards) with cleaned against raw columns feeding one play-level reader (line-play's run direction). The pitch's odds: 30% for +0.2% or more.
- **Success looks like:** the strong four beat plain and tie or beat road ×3. The reliability and break tables match the exploration (assisted share, run location and gap the lowest reliability; pressure 2018 and man 2023 in the break table).
- **Failure looks like:** cleaning loses to road ×3. Then the rule ships with the break table, and cleaning is parked.
- **Seasons:** walk-forward from 2009 (three seasons of crew history); 2021-2024 held out; the 2025 vault stays sealed; the earlier-seasons check (W14) on 2009-2020.

### Plan (the ladder)
1. **Baseline:** the plain rate.
2. **The CEO's rule:** road ×3. This is the simple bar.
3. **Crew effect from the last three seasons,** shrunk (the second look's version).
4. **Crew effect from a shrinkage model:** stadium, season and break terms, with crew changes allowed at breaks.

Each rung reports gains per season (W13). The time box is one build. Open ideas that fit are run or listed: none today.

### Odds (Claude, before the build)
- 75% cleaned beats plain on 3+ of the strong four.
- 50% rung 4 beats road ×3 with its interval above 0. It's a method on the same data, so it can lose.
- Size: rung 4 over road ×3, about +0.02 in r (80% −0.02 to +0.06).
- 30% the downstream yardstick gains +0.2% or more.
