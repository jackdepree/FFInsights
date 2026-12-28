# Brief: Market expert (`market`)

> Retro 10's pitch B, picked by the CEO on 2026-12-08 ("I think we should go with all three, A, B, and C"). Kicked off the same day, after scorekeeper's brief (the CEO: "Yes let's kick off the market project now"). W34: the pitch gave the gap and a method; the hunches come from the CEO, here, before any research.

**Status:** draft (kickoff, 2026-12-08: the usual way, analogies, the data menu; waiting for the CEO's hunches) · **Layer:** expert · **Cadence:** in_season (from the pitch)

## The usual way

Professional bettors keep their own power ratings, compare them with the line, and bet where the two disagree by more than the vig. They judge themselves by closing line value: whether the line later moved their way. That counts more than wins and losses, which take thousands of bets to separate from luck. Academic studies treat the NFL betting market as close to efficient, with a few small, documented leans: the wind and totals, key numbers (3 and 7), home underdogs in some eras, and slow reactions to some news. The trade itself watches line movement: who moved it (sharp money, or the public), when, and whether the move went too far or not far enough.

## Analogies

- **Price discovery in finance.** A stock price takes in news over minutes to days, and studies measure how fast and how fully. Prices drift after earnings in the direction of the surprise, because the market under-reacts at first. It suggests treating each piece of news (an injury report, an inactive, a forecast) as an event, and asking whether the line's move, and then the result, keeps going the same way.
- **The favourite-longshot bias in horse racing.** Crowds overbet long shots and underbet favourites, by a predictable amount, in the same direction for decades. It suggests looking for a lean that's about the bettors, not the football: a kind of game or line the public prices the same wrong way every year.

## The data menu (W30)

Plain facts: what we have, its years and level of detail, and when it's known. No ideas. Profile: `explore/data_menu.py`, output `explore/data_menu.txt` (seasons ≤2024; the 2025 vault stays sealed).

**Closing lines** (nflverse `load_schedules`; game; known at kickoff):
- **What's there:** spread and total for 6,991 games, 1999-2024. Moneylines and the prices on the spread and total from 2007.
- **Their size:** the spread averages +2.3 to the home team (sd 6.0), and the total averages 43.5 (sd 4.9).
- **How far results land from them:** the margin beyond the spread has an sd of 13.2 points, and the total beyond the line 13.4.
- **The source is one consensus close,** not a named book, and the time it was taken isn't stated.

**Opening and closing lines with prices** (ESPN, gathered by `odds-collection`; game; history pulled in October 2026):
- **2022-2024:** a file per game, with up to 20 providers (ESPN BET, Caesars, DraftKings, MGM, bet365 and others). FanDuel appears in only 24 game rows.
- **An opening line exists only for ESPN BET:** none in 2022, about 192 of 285 games in 2023 (from mid-season), and 284 of 284 in 2024. That's about 476 games with both an open and a close for the spread and total, with prices.
- **No times in between.** We have the open, the close and the current line, so the line's path isn't known.
- **Player props:** opening and current lines, no prices, from 2024.

**Our own lines with times** (The Odds API and ESPN, collected since 2026-10-28):
- FanDuel and other books, with prices and our fetch time.
- **All in sealed seasons** (2026), so the exploration can't read them. They serve the live ledger and later builds.

**News with a time:**
- **Injury reports** (`load_injuries`, 2009-2024; player-week): 4,500-6,200 rows a season and 700-1,100 players ruled out. `date_modified` (when the report last changed) is filled from 2010.
- **Inactives:** known about 90 minutes before kickoff, from the weekly rosters and participation (after the game).
- **Weather:** Open-Meteo's archived forecasts, 584 game files from 2022 (environment saves them 5, 3, 1 and 0 days out), and observed weather for 5,268 games from 1999.
- **Depth charts, trades and coaching changes,** with their known-at rules (`DATA_SOURCES.md`).

**Our own outputs a market expert can read** (walk-forward histories):
- **Elo and team strength:** game margin forecasts.
- **qb-talent:** QB value. The market moves the spread 0.55 per point of our value while the margin moves 0.80 (I241).
- **availability:** who plays.
- **environment:** the wind and rain tax. The close runs 2.8 points high in 10-15 mph wind (F150), and the wind bet won 65 of 108 (F151).
- **crude-forecaster:** yards.
- **The prediction ledger:** our forecasts recorded before kickoff from 2026.

**Earlier findings:**
- P31: no team input has paid at the margin beside Elo or the market since retro 7.
- F633: a QB's absence costs 3.1 points, matched.
- F636: no sign the market overreacts to missing value.

**What free data can't see:**
- the line's path through the week before 2026 (only the open and the close);
- which book moved first;
- the money and ticket splits (who bet what);
- limits and the books' own power ratings;
- the time a piece of news reached the market, as opposed to the time a report file changed.

## CEO hunches (2026-12-08, word for word)

The CEO asked for prompts first ("Can you help me with ideas for hunches?"). Claude gave ten open questions with no side taken. The claims, sides and confidences below are the CEO's.

| # | Hunch | CEO | Claude (as worded) | Data wall (W26) |
|---|---|---|---|---|
| H199 | "I am 30% confident that popular teams have a line that favors them more often than the unpopular teams." | 30% | 25%; about −0.4 points a game for popular teams (80% −1.2 to +0.3) | Popularity isn't in free data. The stand-in is the previous season's national TV games, from the schedule. |
| H200 | "I am 25% confident that after large victories and defeats the next game line is skewed toward recency bias, yet elo may not see the large victory as impressive especially if there were a lot of turnovers." | 25% | 25%; about 0.5 points of swing-back (80% −0.3 to +1.5) | Observable: closing lines and results. |
| H201 | "I am 60% confident that recent games with many turnovers are weighed too heavily in the next game's line." | 60% | 35%; a team +3 or better on turnovers covers by about −0.5 next (80% −1.5 to +0.4) | Observable: turnovers in play-by-play from 1999. |
| H202 | "I would hope that voe carries information that the market incorrectly calculates like a backup qb starting or a strong defensive player returning from injury, so I am only 20% confident." | 20% | 25%; disagreements of 1.5+ points cover about 53% (80% 48% to 58%). Side bets: QB changes 35%, a defender returning 10% | Who plays is known from the injury report and inactives (availability). VOE comes from its walk-forward history. |

**Claude's plain twin** (a conditional claim gets one): **I679.** Does the line overreact to the last game at all, with no size condition? 25%.

**Why my numbers sit where they do:**
- **H201 is the one I'd most like to be wrong about.** Turnovers are mostly luck, and the betting literature says the market already discounts them. Still, the CEO's 60% is the highest odds on the board, so it's a real disagreement.
- **H202 has a head start:** I241 found the market moves the spread 0.55 per point of QB value while the margin moves 0.80.
- **H199's stand-in is weak.** National TV games are partly a reward for being good, so the test must hold team quality fixed (Elo).

## Methods (football claims first; my picks, with the veto list below)

Every test reads the **margin beyond the closing spread** (the team's margin plus its spread) as the target. **The second outcome** (W32) is the **margin beyond Elo's forecast**. It tells "the line is wrong" apart from "the line and Elo are both wrong". Intervals are 90%, from a bootstrap over games (a game's two teams move together). Seasons are 1999-2024, with spread prices from 2007, and the 2025 vault stays sealed.

1. **H199, the popular side.**
   - **The stand-in:** each team's count of national TV games (Thursday, Sunday and Monday night, and the late national Sunday window) in the previous season's schedule. The top 8 are "popular".
   - **The test:** their margin beyond the spread against the rest, with Elo's rating difference held fixed.
   - **Holds when** the popular teams' margin is lower with its interval below 0.
2. **H200 and I679, recency.**
   - **The tests:** the next game's margin beyond the spread, on the last game's margin beyond the spread. H200 uses only games after a 14+ point miss (either way); I679 uses every game.
   - **H200 holds when** the slope is below 0 with its interval below 0.
   - **The Elo part:** the same on the margin beyond Elo, with the blowout split by its turnover margin.
3. **H201, turnovers.**
   - **The test:** the next game's margin beyond the spread, on the last game's turnover margin (giveaways against takeaways), with the last game's margin beyond the spread held fixed. The second control keeps H201 apart from H200.
   - **Holds when** the slope is below 0 with its interval below 0.
4. **H202, VOE's lineup news.**
   - **The input:** the VOE value of who plays against who usually plays, for each team and game (availability's who-plays, VOE's walk-forward values).
   - **The test:** the margin beyond the spread on the difference between the two teams.
   - **Holds when** the slope is above 0 with its interval above 0. The cover rate where VOE and the line disagree by 1.5+ points is reported against 52.4% (−110).
   - **Side bets:** QB changes, and defensive starters returning.
5. **Exploratory: the line's own move as an event study** (2023-2024, about 476 games with ESPN BET's open and close).
   - **Does the move from open to close follow the week's news?** The news is injuries ruled out (by VOE value) and the wind forecast.
   - **Does the result keep going the same way after the close?** That would be drift, finance's under-reaction.
   - **This is small and discovery only.** It also tests I150 (the open-to-close move as a target), from the backlog.

**The backlog look** (before the run): I150, I241 and I211 fit. I150 is method 5, I241 is H202's QB side bet, and I211 (the live wind bet) is scored after 2026, not here.

**Technical calls (veto list):**
- the margin beyond the closing spread as the target, because nflverse's close is one consensus with no named book;
- a game's two rows are bootstrapped together;
- popularity's stand-in is the previous season's national TV games;
- a "large" result is 14+ points beyond the spread;
- a cover at −110 is the bar (52.4%).

## What we expect (W16)

**The favourite-longshot bias, run backwards.** The racing crowd leans the same wrong way for decades, but the NFL market is deeper, and its books set the price, not the crowd. We expect:
- most of these leans to be smaller than the vig: margins beyond the spread within ±0.5 points, cover rates within 50-54%;
- the market to take turnovers and last week's result about right;
- the one place with a head start to be QB lineup news (I241).

The noise ceiling comes first. The margin beyond the spread has an sd of 13.2 points, and the line already removes everything the season's information can. So the room is tiny, and any gain is read against it.

## Direction, and parked (the CEO, 2026-12-08)

> "The market expert should aim at the line's move plus lineup news. We can always adjust in the future. But I think we might need to park it and avoid a build until we find stronger evidence and direction."

- **The aim:** the move from the opening to the closing line, with VOE's lineup news beside it. The late-season motivation flag (I684, fading) may come along as a small input.
- **Parked; no build** until there is stronger evidence. The two looks (EXPLORATION.md) found only two survivors in 13 tests: the drift after the line moves (443 games, one book, an interval barely clear of 0) and a fading late-season edge.
- **What would reopen it:** a season of our own timed lines (odds-collection, 2026 on, scored once the 2026 season is unsealed), so the move and the drift can be tested on lines we know the timing of. Free open lines before 2023 don't exist, so nothing else can settle it sooner.
- **Ideas homed here:** I150 (the move as a target) and I241 (QB changes by our value) wait with it; I211 (the wind bet, live) keeps its own home.
