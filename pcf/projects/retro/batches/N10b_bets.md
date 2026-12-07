# Night batch N10, the rest (I141, I410, H6): odds and pass rules, written before any run (2026-12-06)

Claude's odds. Nothing below was run first; only column names and board sizes were looked at.

## The control (replaces C2's)

C2 used each test's own 19 copies for its p, so no p could be under 0.05 while Benjamini-Hochberg needed 0.003. Now:

1. **Each test's statistic** is a z: the weekly drop in squared error (new minus old, summed over the 2019-2024 weeks) over its week-to-week spread. The size of the gain and its 90% week-resampled interval are reported as before.
2. **Copies keep the input's structure.** 19 copies a test. A team's value moves to another team of the same season (one relabelling a season, held all season); a player's value moves to another player of the same position and season who also has a value (missing rows stay missing). C2's within-week shuffle broke a season-long trait into weekly noise, which is too easy a null.
3. **The copies' z are pooled** across all tests of the same horizon (next, rest) and unit (team input, player input): thousands of null values, so a p can be far below 0.003. p = (1 + copies at or above the real z) / (1 + copies).
4. **Correction: Benjamini-Hochberg at 10%** over every I141 test in one family.
5. **A pass** ("discovery") = survives (4), its 90% interval is above 0, and it beats all 19 of its own copies.
6. **The control must be shown to work first** (`n10b_control.py`): planted team and player signals built from the board's own future misses (leaky on purpose) sized near +0.1%, +0.25% and +0.5%, and 20 pure-noise traits. The control passes if it finds the +0.25% and +0.5% plants and none or one of the noise traits. If it fails, I fix it before any real test and say so.

## I141: the test

- **Boards:** passing, rushing, receiving, QB rushing and team yards; next game and rest of season (10 boards), against the crude forecast.
- **Inputs:** per-game measures as the mean of the unit's previous 16 games before the row's game (at least 4). Participation's charted measures as last season's value (retrospective).
- **Whose value:** an offense measure is the row team's; a defense measure is the opponent's; a QB measure is the row team's starting QB's; a skill player's measure is his own, on the boards of his positions.
- **Left out:** pairs already tested on the board they were built for (the five calls on team yards, next game).
- **Discoveries are then checked** beside every expert group the board has (and, for rushing, beside the opponent's yards a carry allowed), per season (W13). A discovery that disappears there is reported as "stands in for something we have".
- **Pass:** a measure "finds a board" if it has a discovery. A gain carried by one or two seasons graduates flagged small. Nothing becomes a champion without a build.

| Bet (from IDEAS.md I141) | Odds |
|---|---|
| At least one measure passes | 55% (2026-11-25); given C2, now 85% |
| Three or more pass | 25% (2026-11-25); now 55% |
| The best adds 0.3%+ on some board | 35% |

Size of the best gain: middle +0.35%, 80% +0.15% to +1.2%. Count of measures finding a board: middle 4, 80% 1 to 10.

### Per measure, written now (chance of at least one discovery)

| Measure | Odds |
|---|---|
| N7: opponent's pass rushers sent | 65% |
| N7: opponent's blitz rate | 35% |
| N7: opponent's box count | 35% |
| N7: opponent's man rate, two-high rate | 8% each |
| N7: team's play action over expected (FTN, 2022 on: little data) | 10% |
| N7: fourth-down go rate over expected | 6% |
| Offense: shotgun, no-huddle, pass rate over expected, tempo or pace, plays per drive | 15% each |
| Offense: pass EPA, rush EPA, series success, finishing | 20% each (the experts beside may already hold them) |
| Offense: personnel and formation rates, time to throw, what it faced | 10% each |
| Defense: pass rate over expected faced, pressure rate, EPA and success allowed, stuffs, nickel, dime | 20% each |
| QB: scramble rate | 45% (QB rushing is the obvious other board) |
| QB: sack rate, depth, CPOE, time to throw | 15% each |
| Players: points over expected, on-field pass rate, role gap, deep or goal-line share, separation, contact yards, broken tackles | 20% each |
| Low-repeat measures (return TDs, fumble luck, long TDs, near misses, interceptions) | 4% each |

Re-run of C2's three rushing calls in C2's own form (last season's value), beside the opponent's yards a carry: 40% at least one keeps an interval above 0.

## H6 (the CEO's; hunches are the CEO's to close)

As sharpened: "a measure that repeats week to week at 0.5 or more improves a forecast of a different outcome, one it wasn't built for, more often than a measure that doesn't."

- **Week r** is measured here the same way for every input: unit-season means of odd weeks against even weeks, season-centred. Season-level charted measures use their register value.
- **Rule:** share of 0.5+ measures with a discovery, minus the share of the others, measures resampled. **Proposed held** if the 90% interval is above 0; **proposed failed** if the difference is 0 or below; **unclear** otherwise. Beside it, the same comparison on each measure's mean z over its boards (not part of the rule).
- Claude's odds (retro 4, kept): 50% the claim holds. For this rule's "proposed held": 40%.

## I410: the ownership map

- **Measures:** every team measure above that carries season to season (r 0.2+), season pairs 2007-2024 (charted from 2016).
- **Fit:** next season's value on this season's, plus this season's × "stayed" for six owners at once: head coach, offensive coordinator, defensive coordinator, QB, the line (3+ of its five most-used), the receivers (both of the top two). Teams resampled.
- **Clear owner:** an owner's carry-over term is above 0 and survives Benjamini-Hochberg at 10% across all measure × owner terms. "Nobody's we can see" otherwise. Player measures get the movers reading (share kept, `pcf.validation.owners`).
- **The flag:** for measures with a clear owner, last season's value zeroed when the owner left, beside the plain value, on the 5 next-game and 5 rest boards, 19 copies (which teams lost the owner, relabelled within season), same control and correction in its own family.

| Bet (from IDEAS.md I410) | Odds |
|---|---|
| 3+ measures have a clear owner other than the head coach | 55% (2026-12-01); with this correction I'd now say 35% |
| An owner-change flag pays on 1+ boards | 30%; about +0.3% of that board's squared error (80% −0.2% to +1.0%) |

Both numbers for the first bet are scored; the dated one is the official one.
