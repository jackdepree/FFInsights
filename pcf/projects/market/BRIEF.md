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
