# Balancing the books of VOE and WAR (I1546, 2026-12-28)

Accounting only. No forecast was made or tested, and no mend is "better" because a board looks nicer. Rules fixed before counting: [RULES.md](RULES.md).

## In plain words

Every play is worth some points. A clean system pays them out exactly once. Ours doesn't. From 2021-2024, the share of offensive snaps paid exactly once is **44% in VOE**, **47% in WAR's forward value** and **85% on WAR's season board**.

The breaks, ranked by how many of the top 50 players move 10 or more places when each is mended on the 2024 board:

| # | Break | Who it moves | Top 50 moving 10+ |
|---|---|---|---|
| 1 | **WAR pays a pass rusher twice for a sack or hit:** once in plus-minus (which sees every play) and again as a "hits bonus". The bonus is 85% of linemen's and linebackers' season points | Edge and interior rushers fall: together 74 wins down to 10 | 8 on the season board, 34 on forward value |
| 2 | **VOE pays every targeted pass twice** (passer whole, receiver whole) | Passers and receivers | 18 on VOE's ranking. Not a one-line fix: see below |
| 3 | **Two prices for one play** (VOE smooths a play's points; WAR takes them raw) | Everyone on offense | VOE at WAR's price: 10. WAR at VOE's price: 15 instead of 8 |
| 4 | **WAR's forward value pays a receiver's pass twice** while the season board beside it pays once | Receivers, tight ends | 5 (forward) |
| 5 | **A quarterback's own run:** half is paid on the season board, nothing at all in forward value | Quarterbacks (+4.8 wins in total) | 5 (forward) |
| 6 | **A receiver's or tight end's run pays nobody in WAR** | Tight ends +2 wins, receivers -2 | 0 (176 players move further down the list) |
| 7 | **Two replacement rules** for a shared play | Quarterbacks (+1 win) | 0 |
| 8 | VOE counts a sack twice for the sacker (sack plus hit, on 95% of sacks) | Rushers, lower down | 0 |
| 9 | Fumbled snaps: VOE charges the quarterback, WAR mostly nobody | Barely anyone | 0 |

**I1546's claim held:** all mends together move **8 of the season board's top 50** (claim: at least 5; my odds were 70%, about 9). **It rests on one call.** If the hits bonus is kept and everything else mended, the number is 0.

**Mending the books does not bring the two measures closer.** The board flags 155 players where WAR and VOE disagree sharply. After every mend, 212 players would be flagged.

## The map

"Whole" means the full points of the play. `W` = `src/pcf/experts/war`, `V` = `src/pcf/experts/voe`.

| Play | VOE (player values and the forecast's `Pv`) | WAR player values | WAR weekly forecast |
|---|---|---|---|
| Pass to a receiver or tight end | passer whole **and** receiver whole (`V/values.py:160-167`) | season board: half each (`W/split.py:77-85`). Forward and history: whole and whole (`W/ratings.py:65-80`) | whole and whole (`W/ratings.py:65-80`) |
| Pass to a back | passer whole and receiver whole | half each (`W/ratings.py:86-108`, `split.py:80-82`) | passer whole, back nothing (`ratings.py:65-80`) |
| Sack, throwaway | passer whole | passer whole | passer whole |
| Interception | passer whole, target whole if there is one | as for a pass | as for a pass |
| Back's run | runner whole | runner whole | runner whole |
| Quarterback run or scramble | runner whole, as a "back" job | season board: half (`split.py:32-44`). Forward, history: **nobody** (`ratings.py:65-80`) | **nobody** |
| Receiver's run | runner whole | **nobody** | **nobody** |
| Aborted snap | runner whole (often the quarterback) | mostly nobody (`split.py:38`) | mostly nobody |
| Kneel, spike, two-point, penalty with no play | dropped (`V/data.py:67-69`) | dropped (`W/data.py:75-77`) | dropped |
| Penalty tacked onto a run or pass (1,962 plays) | stays in the play's points | stays | stays |
| Rush, cover, run defense | named events over the position's rate, priced in points per event (`V/values.py:108-123, 174`); sack 1 + hit 1 (`V/data.py:36-38`) | plus-minus over all plays (`ratings.py:143`), plus a hits bonus for DL and LB (`W/sizing.py:70-94`) | plus-minus, plus a separate hits column (`ratings.py:243-271`) |
| Offensive line | nothing on the board | plus-minus on every snap, on top of the skill shares | plus-minus |
| Price of a play | smoothed EPA over the situation (`V/outcome.py:56-80`, `V/ladder.py:77`) | raw EPA | raw EPA |

The board's last steps: replacement `W/board.py:31-36`; sizing `W/sizing.py:39-94`; the split replaces three positions' season value afterwards, `W/split.py:221-227`.

## The count, 2021-2024

146,998 offensive snaps, -2,246.5 points in all. "Shares" add who was paid. "Paid per point" is the sum of paid sizes over the sum of play sizes: 1.0 is balanced.

| | Once | More than once | In part | Nobody | Paid per point |
|---|---|---|---|---|---|
| VOE | 44.2% | 47.5% | 0% | 8.3% | 1.48 |
| WAR forward / history | 46.6% | 38.5% | 0.0% | 14.9% | 1.33 |
| WAR season board | 85.0% | 0% | 5.1% | 10.0% | 0.88 |
| WAR weekly forecast | 46.6% | 38.5% | 0% | 14.9% | 1.33 |

By play type (full table: `out/offense_by_type.csv`):

| Play | Plays | Points | VOE | WAR forward | WAR season |
|---|---|---|---|---|---|
| Passes to receivers and tight ends | 55,149 | +18,499 | twice | twice | once |
| Passes to backs | 12,935 | +734 | twice | once | once |
| Sacks, throwaways | 8,007 | -11,580 | once | once | once |
| Interceptions | 1,675 | -7,395 | twice | twice | once |
| Back runs | 47,234 | -3,091 | once | once | once |
| Scrambles | 3,912 | +1,909 | once | nobody | half |
| Designed quarterback runs | 3,369 | +717 | once | nobody | half |
| Receiver runs | 1,936 | +248 | once | nobody | nobody |
| Aborted snaps | 418 | -959 | once | nobody (93%) | nobody (93%) |
| Penalty, no play | 9,736 | -305 | nobody | nobody | nobody |
| Kneels, spikes, two-point tries | 2,453 | -1,055 | nobody | nobody | nobody |

**Regressions, counted apart.** On offense the skill shares already hand out each paid play; the line's plus-minus adds 1,772 season points on top (2021-2024). On defense the plus-minus is the only payment for defensive backs. For linemen and linebackers the hits bonus pays the same sacks and hits again: 10,775 of their 12,691 season points.

**Defense in VOE** (`out/defense_by_type.csv`): a named event exists on 29% of throwaways, 17% of interceptions, 9% of back runs and 99% of sacks. A sack usually carries two or more (95%), which is why one man is counted twice.

**Checks.** The ledger rebuilds what was shipped (`check.py`): WAR history 8,166 rows, the 2024 board's `war_season` and `war_forward` on all 1,157 rows, VOE's 18,487 job rows. The sizing multipliers rebuild to 1e-15. A second script with no shared code (`recount.py`) gets the same plays, points and shares. The one difference: about 100 runs by Taysom Hill in 2022, whom WAR labels a quarterback and the weekly roster a tight end.

## What each mend moves (2024 board, 1,157 players)

Full table: `out/moves.csv`; names: `out/movers.csv`; totals by position: `out/totals_by_position.csv`.

| Mend, alone | Season board: top 50 moving 10+ | Forward: top 50 moving 10+ |
|---|---|---|
| No hits bonus | 8 | 34 |
| One share a target | 0 (already so) | 5 |
| Quarterback keeps half his run | 0 (already so) | 5 |
| Other runners paid | 0 | 0 |
| One replacement rule | 0 | 0 |
| Aborted snaps to the team | 0 | 0 |
| **All together (the reading)** | **8** | **33** |

**Biggest movers, season board, all mends:** Trey Hendrickson 38th to 921st, Will McDonald IV 47th to 572nd, Myles Garrett 44th to 461st, Nik Bonitto 40th to 260th, Zach Allen 23rd to 166th, T.J. Watt 28th to 148th. Up into the top 50: Mark Andrews (88th to 47th), Tank Bigsby, Emanuel Wilson, Ja'Marr Chase.

**Forward value** also sees Taysom Hill go from 1,073rd to 25th once his runs are paid.

**Totals by position, season board, all mends (wins):** DL 38.4 to 3.9, LB 35.3 to 6.4, QB 45.4 to 46.4, TE 4.8 to 6.9, WR 12.3 to 10.0, RB 37.1 to 37.2, DB and OL unchanged.

**VOE's own ranking** (all its mends): 16 of its top 50 move 10+. Joe Burrow falls 21st to 1,110th. That is an artefact worth knowing: halve the passer's share while sacks stay wholly his, with **no replacement level** for skill players, and most quarterbacks fall below zero. VOE can't share a pass without also gaining a baseline.

**The hits bonus, a note.** Dropping it was fixed in advance as the smallest change that pays a sack once. The accounting says it is paid twice. It does not say the bonus is useless: it may carry what plus-minus is too noisy to see.

## Judgment calls: options side by side

Each row is "all mends", with one call changed. None is chosen here.

| Call | Option | Season top 50 moving 10+ | Forward |
|---|---|---|---|
| (the reading) | QB half, pass half each, raw price, no hits bonus | 8 | 33 |
| A quarterback's own run | all his | 9 | 34 |
| Split of a pass | passer 62% (how much each repeats) | 9 | 32 |
| Price of a play | VOE's smoothed price | 15 | 32 |
| Pass rushers' hits | keep the bonus | 0 | 6 |

Not built: giving the other half of a quarterback's run to the linemen. Their plus-minus already sees that run, so it would pay it twice. Also not built: refitting plus-minus without sack plays, which picks plays by their outcome.

## Other inconsistencies

| What | Where it differs |
|---|---|
| Replacement level | Skill players in WAR: 25th percentile per play among 50+ touches. Linemen and defenders: 25th percentile of players with 100-400 snaps. Season board split: per whole touch; history: per share. VOE: **none** for skill players, so its "wins" for them are over average |
| In-season replacement (F1524) | Taken over every kind of touch, not within position: for 2024, tight ends 0.059 vs 0.101 a touch within position, receivers 0.059 vs 0.084. Weekly forecast only |
| Shrinkage and sizing | VOE shrinks by job (60 to 300 chances). WAR does not shrink the season value; it sizes forward value by position. Its season value is unsized **except** the hits bonus, which carries the forward multiplier (`sizing.py:93`), so a mend elsewhere nudges it |
| Sizing that can switch off (F1523) | The code can set every multiplier to 1.0 (`sizing.py:64-66`). It never has in version 7: the smallest spread is 0.20 |
| Minimum plays | Board: 200+ snaps. Replacement: 50+ touches or 100-400 snaps |
| Seasons pooled | VOE offense: three (1, 0.5, 0.25). VOE defense: one. WAR: one, except LB and DB plus-minus, three |
| Coverage | VOE's published roster sum leaves coverage out; the board's `voe_war` column counts it |
| Opponent | Only WAR's weekly forecast adjusts, and only for defenses |
| Position labels | VOE and WAR disagree on 1 of 8,165 player-seasons |
| Units | VOE is points per chance; WAR is points per snap on the field. Signs agree |

## The disagreement flags

The task said 160: that is the older `board_2024_v3.csv`. The shipped board (`board_2024_v4.csv`) has **155**. A flag means WAR's and VOE's percentile within the position differ by 40 points or more.

Each went into the first bin that clears it (`out/flags.csv`):

| Bin | Flags |
|---|---|
| VOE has no value at his position (all offensive linemen) | 38 |
| Cleared by mending the breaks | 30 |
| Cleared by then putting VOE over WAR's replacement rule | 6 |
| **Stands: the evidence about the player differs** | **81** (46 DB) |

Read bins 2 and 3 with care: flags near the 40-point line flip easily, and mending creates more than it clears.

| Columns compared | Of the 155, still flagged | Newly flagged | Flags on the board |
|---|---|---|---|
| As the board shows them | 152 | 4 | 156 |
| WAR mended only | 144 | 83 | 227 |
| VOE mended only | 129 | 24 | 153 |
| Both mended | 125 | 94 | 219 |
| Both mended, one replacement rule | 121 | 91 | 212 |

WAR's mend adds the most: without the hits bonus, rushers rest on plus-minus alone, while VOE rates them on sacks and hits.

## Plain bugs found, left for the CEO

1. **The flags are computed on a column the board no longer shows.** `run.py:756-760` computes them, then `split.py:221-227` replaces `war_season` for QB, WR and TE and does not recompute. On the shown column, 3 of the 155 are not flags and 4 are missing.
2. **VOE reads an older cached table.** `voe/run.py:673-674` reuses `outcomes.parquet`, which still carries nflverse's completion-probability columns, not ours; the staleness check (`voe/data.py:112`) looks only at `plays.parquet`. The shipped values rebuild exactly from it. Whether a fresh cache would change them is not checked.

## The plan's leads

| Lead | Verdict |
|---|---|
| VOE prices a throw on completion and yards after the catch over expected | **Wrong** for the shipped run: it uses smoothed EPA over the situation. The two prices still differ (correlation 0.93, a gap of 0.16-1.5 points a play by type) |
| WAR 7 gives a back half his targets while the weekly forecast keeps version 6's rates | Right: in the forecast the passer has a back's target whole |
| Half of a quarterback's run may go to nobody | Right for the season board; in forward value and the forecast the **whole** run goes to nobody |
| Linemen and defenders come through plus-minus, which sees the same plays again | Partly: a double payment for the line (on top of skill shares) and rushers (hits bonus). Not for defensive backs |
| Replacement differs between in season and season rating (F1524) | Right; forecast only |
| Multipliers can jump to exactly 1.0 (F1523) | Right in the code; never happens in version 7 |
