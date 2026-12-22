# Kickoff: betting price reaction (`price-reaction`)

**Date:** 2026-12-22 · **Picked by the CEO** (2026-12-22: "I think, yeah, the prices idea is good for the next kickoff"; retro 14's pitch N) · **Layer:** 1 (an expert) · **Cadence:** in_season

**On hold:** waits behind [`team-capital`](../team-capital/KICKOFF.md). First named `prices`; split and renamed by the CEO, 2026-12-22: "we can talk about basically two experts ... we should rename both of them. They can't just be named prices because that's ambiguous". Rankings and daily fantasy salaries stay in it beside the betting lines. No hunches yet.

## The question

When something happens to a player or a team, how do the prices move: expert rankings, daily fantasy salaries and betting lines? Which one reacts too little, too much or too late?

## The usual way

- **Betting:** professionals track when each line opens and how it moves, and measure themselves against the closing line. The close is treated as the best forecast there is; the money is made before it, by reacting to news first.
- **Daily fantasy:** salaries are set early in the week and don't move. When a starter is ruled out on Friday, his backup is still at the old price, and everybody looks for him.
- **Rankings:** experts update through the week, at different speeds. The consensus averages quick and slow ones together.
- **The research method** is the event study, from finance: line up many like events at time zero and compare the price before, just after, and at the result.

## Two analogies

1. **Stock prices after earnings.** Prices jump on the news, then keep drifting the same way for weeks, because some investors react late. The drift is the part the first jump missed. It suggests asking what's left after the first move.
2. **Gas stations and the oil price.** Pumps go up fast when oil rises and come down slowly when it falls. The same news, two speeds. It suggests looking at good news and bad news apart.

## The data menu (W30)

Plain facts, no ideas.

**The prices**

| Source | What it has | Years | How often | Known when? |
|---|---|---|---|---|
| **Expert rankings** (FantasyPros ECR) | Rank, best, worst and the experts' spread, by player | Dec 2019 on | **One snapshot a week**, Fridays from 2022 (mostly Thursdays or Fridays before) | The day it was taken |
| **DFS salaries** (RotoGuru) | DraftKings and FanDuel salary by player | 2014-2021 | One a week | Early in the week; no time given |
| **Team lines** (ESPN) | Opening and closing spread and total | 2022 on (2022 parses badly) | Two points a week, no times | Opening early in the week; the close at kickoff |
| **Team lines** (nflverse) | Spread and total near the close | 1999 on | One | At kickoff |
| **Player props** (ESPN) | Opening and last line, no prices | 2024 on; thin in 2022-2023 | Two points, no times | |
| **Our own collected lines and props** (ESPN, The Odds API) | Lines with the time we saved them; The Odds API also has prices | From 2026-10-28 | About five times a week | Our save time |

**The news**

| Source | What it has | Years | Dated how? |
|---|---|---|---|
| **Injury reports** (nflverse) | Practice status, game status, the injury | 2009 on | The last change, to the minute, 2010-2024. No times from 2025 |
| **Weekly rosters, trades** (nflverse) | Reserve lists, cuts, moves, trades | 2002 on for most | By week; trades by day |
| **Depth charts** (nflverse) | Who is listed first | By week; daily from 2025 | |
| **Who actually played** (nflverse) | Snap counts | 2012 on | After the game |
| **ESPN's transactions log** | Every signing, cut, reserve-list move and trade, in one sentence | Back to at least 2010 (1,413 in 2010; 3,154 in 2022) | By day. **Downloaded 2026-12-22** (the CEO's yes): 36,329 moves, 2010 to 2026 |
| **ESPN's news and injury notes** | Headlines, summaries, a written note on each listed player | From the day our collector starts | ESPN's time and the time we saw it |

**The results:** every player's stat line and every score, 1999-2024. The 2025 vault stays closed.

**What free data can't see**
- **How a ranking moved inside a week.** One snapshot a week shows last Friday against this Friday, nothing between.
- **How a line moved through a week before this season.** Only where it opened and closed.
- **Rankings and salaries together:** both exist only for 2020 and 2021.
- **Who bet, how much, or how many people owned a player** in daily fantasy.
- **When news first leaked.** Reports are dated when published, and prices may have moved earlier.

## What we've already learned

- **The closing line prices most things right.** `market` tested turnovers, blowouts, popularity, travel, referees and more; one of nine ideas in its second look held, and it's fading.
- **One lead points this way.** In 443 games in 2023-2024, when the spread moved a point toward a team, the result beat the close by about half a point more (+0.52, range +0.01 to +0.95). It barely clears zero and it's one book.
- **Rankings slightly under-react to efficiency** (H270): the opposite of what we bet.
- **Turnovers are already discounted,** by about 0.43 points each.

**How it differs from `market`:** `market` asks where the closing line is wrong. This asks how three kinds of price respond to the same news, and which one lags the others.

## Next

The CEO's hunches, when this project is picked up. The news collector ([`explore/collect_espn_news.py`](explore/collect_espn_news.py)) builds its data in the meantime.
