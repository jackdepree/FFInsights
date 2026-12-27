# WAR's biggest weekly misses, 2018-2020

What goes with them, from columns known before kickoff. A description of three seasons, not a test: about 60 columns a side were looked at, so a few will line up by chance. Forecast: WAR version 1's saved walk-forward units (no saved WAR weekly forecast covers 2016-2017). Script: [`war_misses.py`](war_misses.py).

## Offense: 1536 unit-games

Typical miss 0.203 EPA a play; average miss +0.017. The biggest tenth are at least 0.338; 49% of them are above the forecast.

Columns that line up with the miss's direction, or its size, with the same sign in all three seasons (top 6 each):

| Column | Goes with | r, three seasons | r by season | Biggest tenth's mean | Everyone's mean | Games where it isn't 0 |
|---|---|---|---|---|---|---|
| opp_mean | direction | -0.200 | -0.12, -0.27, -0.25 | 0.024 | 0.019 | 1536 |
| spread | direction | -0.159 | -0.12, -0.20, -0.16 | 0.468 | 0.000 | 1536 |
| total_line | direction | +0.145 | +0.21, +0.04, +0.14 | 46.497 | 46.575 | 1536 |
| own_out_QB | direction | -0.082 | -0.05, -0.05, -0.15 | 0.071 | 0.061 | 93 |
| opp_out_DL | direction | +0.064 | +0.03, +0.08, +0.06 | 0.169 | 0.111 | 171 |
| own_out_WR | direction | -0.052 | -0.07, -0.06, -0.04 | 0.175 | 0.163 | 251 |
| div_game | size | +0.052 | +0.03, +0.00, +0.12 | 0.416 | 0.375 | 576 |
| spread | size | +0.041 | +0.01, +0.07, +0.03 | 0.468 | 0.000 | 1536 |

## Defense: 1536 unit-games

Typical miss 0.210 EPA a play; average miss -0.028. The biggest tenth are at least 0.346; 51% of them are above the forecast.

Columns that line up with the miss's direction, or its size, with the same sign in all three seasons (top 6 each):

| Column | Goes with | r, three seasons | r by season | Biggest tenth's mean | Everyone's mean | Games where it isn't 0 |
|---|---|---|---|---|---|---|
| opp_mean | direction | -0.299 | -0.32, -0.24, -0.32 | -0.007 | -0.008 | 1536 |
| spread | direction | -0.249 | -0.23, -0.28, -0.24 | 0.166 | 0.000 | 1536 |
| total_line | direction | -0.226 | -0.29, -0.13, -0.22 | 46.383 | 46.575 | 1536 |
| opp_out_QB | direction | +0.137 | +0.09, +0.09, +0.20 | 0.058 | 0.061 | 93 |
| opp_out_WR | direction | +0.104 | +0.13, +0.12, +0.04 | 0.123 | 0.163 | 251 |
| season_miss | direction | +0.095 | +0.05, +0.13, +0.04 | -0.016 | -0.031 | 1440 |
| mean | size | +0.061 | +0.04, +0.08, +0.06 | 0.025 | 0.019 | 1536 |
| total_line | size | +0.060 | +0.11, +0.07, +0.01 | 46.383 | 46.575 | 1536 |
| opp_out_RB | size | +0.035 | +0.06, +0.03, +0.04 | 0.039 | 0.044 | 67 |
| own_out_DB | size | +0.026 | +0.01, +0.03, +0.06 | 0.344 | 0.320 | 491 |
| short_week | size | +0.024 | +0.04, +0.01, +0.02 | 0.084 | 0.059 | 91 |

## What it says

- **The forecast doesn't look at who the unit is playing.** It misses low when the opponent's own WAR forecast is weak and high when it is strong (r -0.20 offense, -0.30 defense, same sign every season). This is by far the biggest lead.
- **Favorites beat their forecast** (the spread column: negative means favored). Much of that is likely the same thing: the opponent, and what the market knows.
- **A missing quarterback still isn't fully counted** (version 1 has no quarterback seat; F1171 already covers the offense). For a defense, an opposing regular quarterback being out goes with doing better than forecast.
- **The size of the miss has almost nothing to go on:** every correlation is 0.06 or less.

Draft ideas from this are in [`IDEAS.md`](../IDEAS.md), I1275 to I1278. None is tested.
