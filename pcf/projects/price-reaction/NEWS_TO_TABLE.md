# Turning news into a table: can we, how far back, is it worth it? (2026-12-28)

**The CEO asked (2026-12-28):** "is there a way we can use journals or news articles from ESPN or some other public API ... where it says the date that the article was published ... can we take all of that text data and turn it into tabular data? ... can fill out like 15 or 10 years in the past? ... that we can use for predictions and forecasting?"

**Short answer: yes for turning text into a table; only partly for 10 to 15 years back.** Claude can read an article and fill in columns. Old articles are the hard part. Start with the dated text we already hold.

## What we can get

| Source | Back to | What it is | State |
|---|---|---|---|
| **NFL injury reports** (nflverse) | 2009 | Already a table: 95,957 rows with injury, practice and game status; times from 2010 | Have it, in use |
| **ESPN's transactions log** | 2010 | 36,329 dated sentences: signings, cuts, trades, injured reserve | Have it |
| **ESPN's news and injury notes** | 2026-12-22 | Written notes and headlines, with the time we saw them | Our collector saves them twice a day. The feed keeps about a day of league news, so it can't be filled in backwards |
| **GDELT** (a free index of world news) | 2017 for its search, by its own blog | Titles, dates and links, not whole articles, as described by third parties. Its terms allow commercial use with credit | **Not tested:** it turned our one test search away as too busy |
| **Common Crawl news** | August 2016 | Whole articles, dated by when they were crawled. A sample, not everything. The articles still belong to their publishers | Not tested; whether NFL coverage is thick enough is unknown |
| **New York Times, The Guardian** | not checked | Our reader can't open their pages, so their terms are unread | Thin on single players in any case |

So **15 years: injuries and moves. About 10 years: news, if the two archives hold enough NFL.** Full ESPN articles that far back aren't on offer from any free source we found.

## The table it would make
One row for each player and article: `player, team, published, first seen, kind (injury, role, lineup, contract, coach's words), direction (up, down, none), certainty (reported, expected, confirmed), games expected to miss, who said it, source link`. We keep the facts and the link, not the article.

## Three traps
1. **Claude knows how it turned out.** Reading a 2019 story, it may know the player tore his knee in 2020, and the column leaks the future. Studies of stock news found this and cover up the names before reading ([example](https://arxiv.org/pdf/2309.17322)). We would cover names, teams and dates, then check the answers against unmasked ones. The cleanest proof is news from after the model was trained, which is what our collector is saving now.
2. **Articles get edited.** The date must be when it could first be read, not the last edit.
3. **Famous players get more news.** More articles must not count as better news.

## Is it worth it?
**Unproven.** The injury report already decides most of who plays (its ranking score on Saturday is 0.92, where 1 is perfect; `participation#F2`), and betting lines take in most news. What a table of news could add is what neither says: a role growing, a coach hinting at a split, a player hurt but not listed.

The cheap way to find out, in this order:
1. **The ceiling (I1622), no articles needed.** Give the yardstick next game's real snap share beyond what we forecast, for healthy players only. That is what perfect role news would be worth. If it is small, stop.
2. **What we already hold (I1623).** Turn the 36,329 transactions into columns and see whether they improve the snap forecast on earlier seasons.
3. **A 500-article trial** from one season, if step 1 pays and an archive proves thick enough. It needs the CEO's sign-off as a new source.
