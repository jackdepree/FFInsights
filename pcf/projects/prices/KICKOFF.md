# Kickoff: prices (`prices`)

**Date:** 2026-12-22 · **Picked by the CEO** (2026-12-22: "I think, yeah, the prices idea is good for the next kickoff"; retro 14's pitch N) · **Layer:** 1 (an expert) · **Cadence:** in_season

**Waiting for:** the CEO's confidence in H288 and H289, and a yes to the wider scope below.

## The question

When something happens to a player or a team, how do the prices move: expert rankings, daily fantasy salaries and betting lines? Which one reacts too little, too much or too late?

## The CEO's direction (2026-12-22)

> "my hunches on prices are that obviously like some positions are going to have way more capital going into them. And I think that is going to be reflected in our VOE and our WAR metrics. I think those like showing where points, not necessarily like almost causally, but still very associational, where points are allocated will be very highly correlated with the capital that a team invests in positions on like a position and roles and archetypes basis. Like obviously quarterbacks are going to be super highly invested in because they hold a lot of wins above replacement and have a lot of value over expectation. So I think the direction we should go in is we should like obviously do exploration and look at the raw data and try and maybe make some clusters and look at some different methodologies and try and predict different stuff. But then I think we should also say that if our values don't correlate with other known to be true real factors that we've found, then there's something's missing, because I don't believe that all of the professionals are making massive mistakes."

**This is a different price from the pitch.** The pitch meant rankings, DFS salaries and betting lines, and how they react to news. The CEO means the money teams spend. **Proposed scope, for the CEO's yes:** one expert on what professionals pay, in two parts.

| Part | The question | Order |
|---|---|---|
| **A. What teams pay** (the CEO's) | Does the money follow the value our VOE and WAR measure, by position and by role? Where they disagree, who's right? | First |
| **B. How prices react to news** (the pitch) | Which of rankings, salaries and lines lags? | Second, or its own project |

### The hunches

| # | The claim | CEO | Claude, on the claim as worded |
|---|---|---|---|
| **H288** | Where teams put their money, by position and by role, is very highly correlated with where VOE and WAR say the value is | asked | 35% |
| **H289** | Where our values and the professionals' money disagree, our values are missing something | asked | 60% |

**Why 35% on H288:** quarterbacks alone could make the correlation look high, so the claim has to hold without them too. There WAR has known gaps: receivers nearly vanish on its board, and linemen are mostly their team. With quarterbacks in, I'd say 75%.

**What the data can't see:** the money is the player's price, not only his value. Rookie deals are fixed by draft slot, stars are capped by the franchise tag, and supply matters (a good quarterback is rare; a good running back isn't). So a mismatch can mean our value is wrong, or that the price isn't about value.

**Free data can observe both claims.** No stand-in is needed.

### Draft pass rules (final once the CEO's confidence is in)

- **H288:** each group's share of veteran cap money against its share of value above replacement, 2016-2024. **Held** if the rank correlation is 0.7 or more **without quarterbacks** (a stand-in for "very highly"), and players' roles inside a position line up too, beyond shuffled copies. Expected: 0.5 (80% between 0.1 and 0.8). Rookie deals are left out of the money and reported apart.
- **H289:** where a player's pay and our value disagree most, using deals signed before the season, next season's results land closer to the pay. Held if pay adds to our value on held-out seasons, interval above zero, by position. Expected: +0.5% of squared error (80% -0.2% to +1.5%).
- **One planted check first** (W37), and every number is reported with and without quarterbacks.

### Ways to look at it (methods, together)

1. **Side by side:** money share and value share by position and by role, season by season. Simple; ten or so groups, so one odd group moves it a lot.
2. **Player by player:** forecast a player's next veteran deal from our values and his role, on held-out years. Many more rows; it learns what the market pays for, including its habits.
3. **Exploratory: clusters** (the CEO's push). Group players by what they do and what they're worth, never showing the pay, then see whether pay differs by cluster. It can find roles we haven't named, and it can also find groups that mean nothing, so it's checked against shuffled copies.

### What we already know about pay

- **Contracts carry talent our numbers miss** (F736): small but there in all eight seasons.
- **They didn't help** as a starting guess for players with little history (F746).
- **Teams pay edge rushers for the passing-down role** (F85).
- **Pay says who plays next season** (F862), mostly pay itself, not the guarantees.
- **The CEO keeps contracts out of WAR,** which is what makes this a fair test: WAR has never seen the money.

### Data for part A

| Source | What it has | Years |
|---|---|---|
| **Contracts** (OverTheCap, through nflverse) | 54,343 deals: average a year, share of the cap, guarantees, length, draft round | Thin before 2011; about 2,000 or more a year from 2016 |
| **Year-by-year cap table** inside each contract row | Cap number, share of the cap and cash paid, by season and team | Same |
| **VOE and WAR** | Value by player and unit | 2016-2024 |
| **Roles** (`roles-archetypes`) | Six usage rates per side, and named roles | Same |
| **Draft picks, trades, transactions** | Other forms of capital: picks spent, and moves by day | Picks and trades for decades; transactions 2010 on |

**Known when:** deals carry only the year they were signed. The transactions log gives days for many of them.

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

1. The CEO's confidence in H288 and H289, and the scope.
2. The exploration of part A in a Sonnet session, starting with the raw data.
3. The brief, after the exploration.

New ids start above every open branch: ideas at I1080, hunches at H290.
