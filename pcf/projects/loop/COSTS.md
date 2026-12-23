# What each lap costs

Made by `cost.py`, 2026-12-23. API list prices, not what the CEO's plan charges. The strategy chat's row is everything it did in the lap's window, so it's an upper bound.

**Before the loop** (the funnel pilot, 2026-12-22): funnel 49.8M tokens, $9.38; single session 7.2M, $1.99.

| Lap | Who | Model | Requests | Tokens | API price |
|---|---|---|---|---|---|
| lap1 | loop-lap1-scorer-5c8529 | sonnet | 94 | 15.41M | $4.17 |
| lap1 | loop-lap1-search-8186e5 | sonnet | 30 | 4.11M | $1.45 |
| lap1 | strategy chat | haiku | 3 | 0.10M | $0.01 |
| lap1 | strategy chat | opus | 59 | 11.26M | $9.11 |
| **lap1** | **all** | | 186 | 30.89M | **$14.74** |
| lap2 | loop-lap2-practice-a37d9f | sonnet | 13 | 1.55M | $0.82 |
| lap2 | loop-lap2-scorer-74713e | sonnet | 46 | 7.64M | $3.04 |
| lap2 | loop-lap2-search-b0411d | sonnet | 68 | 8.46M | $4.48 |
| lap2 | strategy chat | haiku | 4 | 0.07M | $0.01 |
| lap2 | strategy chat | opus | 43 | 8.26M | $5.93 |
| **lap2** | **all** | | 174 | 25.98M | **$14.27** |
| lap3 | loop-lap3-scorer-798fa2 | sonnet | 75 | 14.88M | $5.66 |
| lap3 | loop-lap3-search-d2a6ea | sonnet | 79 | 12.00M | $4.74 |
| lap3 | strategy chat | opus | 66 | 13.77M | $10.89 |
| **lap3** | **all** | | 220 | 40.65M | **$21.29** |
