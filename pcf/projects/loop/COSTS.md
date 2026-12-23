# What each lap costs

Made by `cost.py`, 2026-12-22. API list prices, not what the CEO's plan charges. The strategy chat's row is everything it did in the lap's window, so it's an upper bound.

**Before the loop** (the funnel pilot, 2026-12-22): funnel 49.8M tokens, $9.38; single session 7.2M, $1.99.

| Lap | Who | Model | Requests | Tokens | API price |
|---|---|---|---|---|---|
| lap1 | loop-lap1-scorer-5c8529 | sonnet | 94 | 15.41M | $4.17 |
| lap1 | loop-lap1-search-8186e5 | sonnet | 30 | 4.11M | $1.45 |
| lap1 | strategy chat | haiku | 3 | 0.10M | $0.01 |
| lap1 | strategy chat | opus | 59 | 11.26M | $9.11 |
| **lap1** | **all** | | 186 | 30.89M | **$14.74** |
| lap2 | loop-lap2-practice-a37d9f | sonnet | 13 | 1.55M | $0.82 |
| lap2 | strategy chat | opus | 4 | 0.84M | $0.40 |
| **lap2** | **all** | | 17 | 2.39M | **$1.21** |
