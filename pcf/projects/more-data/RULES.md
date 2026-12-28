# More data: rules, written before any answer was opened (2026-12-28)

Three parts, one commit of rules each. Part A here (I1590); parts B (I1549) and C (I1591, I1592) get their own file before their first answer. The odds in the idea rows stand unchanged.

## Part A: reopen the "couldn't tell" pile with 1999-2015 plays

### What may be used
Only what nflverse has from 1999: play-by-play (without air yards, yards after catch, completion probability, expected pass), rosters, schedules (scores, lines, starting QB, head coaches, rest). **Dropped** as starting later: lineups (2016), snap counts (2013), depth charts (2001), injury report (2009), combine (2000), air yards and everything built on it (2006), `xpass` (2006), charting (PFR 2018, FTN 2022), time to throw and tracking (2016), the VOE, WAR, qb-talent and td-expert saved numbers (2013 at the earliest).

**Holes inside 1999-2015**, found by counting before anything else:
- **Targets on incompletions are blank in 2003-2008.** Every item that counts targets drops those six seasons, from fitting and scoring.
- QB hits are blank in 2003-2005 and recorded differently before 2006; tackle-for-loss names are blank in 2003-2007. No item uses hits; tackles for loss are read as a solo tackle on a play flagged `tackled_for_loss`.

### How an item is read
- Every item is **rebuilt from play-by-play with a plain baseline**, the same way for both eras. Where the original used an expert's forecast, this doesn't: the 2016-2024 column shows what the rebuild reads beside the published number.
- **Old** = 1999-2015 alone, the fresh evidence. **New** = 2016-2024. **Pooled** = both. 2025 and 2026 are never read.
- **Forecast items ("gain")**: walk forward by season, fit on earlier seasons only (at least 2), least squares with and without the added columns; the number is % less squared error. **Effect items ("coef")**: the named coefficient, season effects removed. **Plain items ("mean")**: a mean over games or seasons.
- **90% range**: 2,000 resamples of the named cluster (player, team or season) whole.
- **Planted check first.** On 1999-2015 alone: the added column (or predictor) is shuffled within season, a fake effect of the planted size is added to the outcome, and the test runs on it; 100 shuffles. Found = the 90% range clears zero on the claim's side. **Under 60% found: "can't see it", the answer is not computed.** A second reading, pooled, is printed for the record and decides nothing.
- **Settled yes:** old points the claim's way, pooled 90% range clears zero, and the pooled one-sided p survives Holm at 0.05 over the 30 items (all 30 count, opened or not).
- **Settled no:** the pooled 90% range lies wholly below "matters" (on the claim's side). For two-sided items, wholly inside ±matters.
- Everything else: **unsettled**. A yes or no on an item whose old-alone check failed is not possible, since it isn't opened.
- **Eras:** new minus old, with a 90% range. A **reversal** = old and new each clear zero with opposite signs.
- **Narrowing** = 1 - pooled range width / new range width.
- Hunches: a change of verdict is only proposed.

### Order
By **gain in sample** (rows 1999-2015 over rows 2016-2024 in the item's own table, counted without computing the answer), most first; ties by value to VOE and WAR (A = a player's value, B = how a player's plays are read or forecast, C = team or coach). The counted order is [ORDER.md](ORDER.md), committed before any answer.

### The 30
"Claim" is the direction called positive. "Plant" = expected size. Gain sizes are % of squared error.

| Id | Question (as rebuilt) | Kind, cluster | Claim (positive) | Plant | Matters | Value |
|---|---|---|---|---|---|---|
| F951 | Rest-of-season targets + carries a game (after week 8), beside first-8 usage and last season's: add efficiency (EPA and yards a chance, first 8 games) | gain, player | efficiency helps | 0.3 | 1.0 | B |
| F1132 | Next season's team EPA a run allowed: stops a run in place of tackles for loss a run, both summed from the new roster's defenders' last season | gain, team | stops beat tackles for loss | 1.0 | 2.0 | A |
| F1139 | QB's next-season EPA a play (dropbacks and designed runs): add EPA of his runs to his pass EPA a dropback | gain, player | runs help | 1.1 | 1.0 | A |
| F1135 | Receiver's next-season EPA a target: last season's without interceptions in place of with them | gain, player | taking them out helps | 0.7 | 0.5 | A |
| F64 | Rushing TDs over expected a carry (expected by yard line, fit on earlier seasons), next season on this one; 30+ carries both | coef, player | share kept | 0.16 | 0.10 | A |
| F124 | Next season's rate (yards a target, catch rate, yards a carry, EPA a dropback, TD rate, INT rate, sack rate, scramble rate; standardized, pooled), beside last season's: add its change over the last two | gain, player | the trend helps | 1.5 | 1.0 | B |
| F654 | Red-zone TD a target, next season on this one: extra slope for big receivers (6'3"+ or 215 lb+), 10+ red-zone targets both | coef, player | big repeat more | 0.08 | 0.08 | B |
| F933 | (with F954) QB's miss size on passing yards next game (from his last 8): beside his last 4 misses, add his career miss size before this game | gain, player | player-level size helps | 0.9 | 0.5 | B |
| F953 | QB rushing yards next game, beside his last 8: add his share of team carries | gain, player | share helps | 0.8 | 0.5 | B |
| F989 | The main QB's first game back: team receiving yards over the last-8 mean, minus 1 | mean, team | yards rebound above the mean | 0.03 | 0.03 | C |
| F991 | Backs' share of team targets on the opponent's run weakness (yards a carry allowed, last 8), points per standard deviation, two-sided | coef, team | weak run defense shifts targets to backs | 0.4 | 0.5 | C |
| F1002 | Next game's receiving yards beside trailing yards and targets: add rest, division game, age, team implied total, spread, new team, yards the opponent allows his position | gain, player | the bundle helps | 0.2 | 0.5 | B |
| F1262 | QB's yards a target over his receivers' with other passers, next season on this one: extra slope when the head coach is the same | coef, player | a pair part exists | 0.20 | 0.10 | B |
| F1267 | Receiver's next-season yards a game when his team's opening-day QB changes, beside last season's: add new QB's prior yards a dropback minus the old one's | gain, player | the QB's lift helps | 0.5 | 1.0 | B |
| I1247 | Change in a back's yards a carry between seasons on the change in his QBs' designed runs a game (same team), per 2.2 runs | coef, player | backs gain beside a running QB | 0.15 | 0.10 | A |
| F62 | QB's rest-of-season rushing TDs (after week 8), beside his rushing yards and carries: add red-zone carries a game | gain, player | red-zone carries help | 10.0 | 3.0 | B |
| F955 | QB rest-of-season "1+ thrown TD": Poisson chance from his mean, recalibrated on earlier seasons, against the base rate (squared error of the chance) | gain, player | recalibrated beats the base rate | 1.0 | 1.0 | C |
| F1543 | Team's other backs' EPA a carry when the lead back has no carry or target (but plays later), against their season mean | mean, team | they run worse | 0.02 | 0.02 | A |
| H3 | Next game's margin, beside each team's trailing margin: add trailing average win probability | gain, season | win probability says more | 0.5 | 0.5 | C |
| H7 | Next game's margin, beside trailing margin: add trailing passing and rushing EPA for and against | gain, season | the parts help | 0.5 | 0.5 | C |
| H9 | Share of three-team circles in each season's results, minus the share a points-rating simulation gives (200 seasons) | mean, season | more circles than chance | 0.02 | 0.02 | C |
| H27 | A moved QB's neutral pass rate (downs 1-2, quarters 1-3, within 7 points) travels: his old team's rate, beside the new team's previous rate | coef, player | it travels | 0.10 | 0.15 | B |
| H40 | Next game's margin beside trailing EPA a play: add EPA a series and win probability added a series | gain, season | series add | 0.5 | 0.5 | C |
| H268 | Next game's yards from scrimmage, beside per-game yards, targets and carries: add per-drive, per-play and per-dropback shares | gain, player | several grains help | 0.3 | 0.5 | B |
| H296 | Top receiver quiet (under half his usual targets): the other groups' share change, this such game on the last one; extra slope when the same QB threw both | coef, team | the QB decides who gains | 0.10 | 0.10 | B |
| H355 | Defender's tackles for loss on runs a game, next season on this one: less slope for players who moved | coef, player | movers keep less | 0.10 | 0.10 | A |
| I36 | Weeks 1-4 team EPA a play, beside last season's: less carry-over after a new QB or head coach | gain, team | the discount helps | 0.3 | 0.5 | C |
| I902 | Receiver's next-season yards beside last season's: add target share times the new head coach's earlier pass attempts a game | gain, player | the product helps | 0.2 | 0.5 | B |
| I1135 | Halftime leader's second-half points short of the game line's expectation, minus the trailer's points over it | mean, game | the shrink is mostly the leader's offense | 0.5 | 0.5 | C |
| I1251 | Staying receiver's next-season EPA a target beside his own: add teammates' EPA a target | gain, player | teammates help | 0.8 | 1.0 | A |

### Dropped, and why
- **Lineups or snap counts:** I1270, H378, H379, H380, F1133, F1192, I1252, I1246, F1285, I1201, F915, F987, F999, H46, H368, H369, H375, F1138, F1554, F1562, F1563, I1520, I1526, I1273, I1297, I969, H384, H48.
- **WAR, VOE, qb-talent or td-expert saved numbers:** F1177, I1259, F1172, I1279, F1520, F1521, I1524, F61, F67, H53, H275, F1002's depth-chart column (dropped from that item).
- **Air yards, expected pass or completion probability (2006+):** F14, F24, F854, F882, F1265, F1300, F1006, H58, H84, H294, H19, H387.
- **Charting, tracking, time to throw, injury report, depth charts, odds history for props, DC or OC history:** F57 (slot read from depth charts), F601, F720, F726, F864, F869, F636, F929, F993, F995-F998, F1005, F1009, F1013, F1014, F1015, F1121, F1122, F1123, F1124, F1283, F1284, F1522, F997, H12, H14, H17, H63, H157, H289, H299, H300, H304, H306, H308, H309, H317, H321, H322, H334, H344, H347, H359, H362, H386, H396, H397, I94, I511, I1073, I1127, I1245, F1012.
- **Already used 1999-2015:** F409 (2006-2024), F1305 and I1077 (2000-2024), I1248 (1999-2008), I1540 and F1540-F1541 (1999-2015), I1202, H341.
- **Same question as an item kept:** I832, I1242 (F1139); F954 (F933); F1282, H365 (I1247); F1560 and I1541 (a method that needs inputs from 2006).
- **Not about football:** I1216, I1217, I1218, F1131, F980.

### Added with the code, before any answer
- Regular season only.
- **Planted check where nothing can be shuffled** (the "mean" items H9, F989, F1543, I1135, and the two swap items F1132 and F1135): found = the chance a true effect of the planted size clears zero, given the test's own resampling noise on 1999-2015. The estimate itself is not printed or saved.
- 2002-2015 rosters use finer positions and older team codes; they are mapped to the usual ones (`items.roster`).
