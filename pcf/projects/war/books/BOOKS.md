# Balancing the books of VOE and WAR (I1546, 2026-12-28)

Accounting only. No forecast was made or tested, and no mend is "better" because a board looks nicer. Rules fixed before counting: [RULES.md](RULES.md).

## In plain words

Every play is worth some points. A clean model pays them out exactly once. Neither of ours does. From 2021-2024, the share of offensive snaps paid exactly once is **44% in VOE**, **47% in WAR's forward value** and **85% on WAR's season board**.

The CEO wants VOE and WAR to stay distinct (see the amendment in [RULES.md](RULES.md)), so a difference between them is not a break. A **break** is a fault inside one model: paid twice, paid to nobody, or two rules in one model. Ranked by how many of that model's top 50 move 10 or more places when it is mended on the 2024 board:

| # | Fault | Model | Top 50 moving 10+ |
|---|---|---|---|
| 1 | The VOE column on WAR's board uses **two replacement rules**: linemen and defenders are measured over a replacement player, skill players are not | VOE as the board shows it | 41 (how to mend it is a choice; not in "all mends") |
| 2 | **A pass rusher is paid twice for a sack or hit:** in plus-minus (which sees every play) and again as a "hits bonus". The bonus is 85% of linemen's and linebackers' season points | WAR | 8 on the season board, 34 on forward value |
| 3 | **Every targeted pass is paid twice** (passer whole, receiver whole) | VOE | 18 |
| 4 | **Receivers' passes are paid twice in forward value**, once on the season board beside it | WAR | 5 |
| 5 | **A quarterback's own run pays nobody** in forward value and the weekly forecast (the season board pays half, the CEO's call) | WAR | 5 (forward) |
| 6 | **A receiver's or tight end's run pays nobody** | WAR | 0 (176 players move further down) |
| 7 | **Two replacement rules** for a shared play (season board and history) | WAR | 0 |
| 8 | A sack is counted twice for the sacker (sack plus hit, on 95% of sacks) | VOE | 0 |
| 9 | A back's target goes half to him in player values and not at all in the forecast; in-season replacement ignores position (F1524) | WAR | forecast only, not on the board |
| 10 | The offensive line's plus-minus sits on top of skill shares that already add to the whole play | WAR | not mended: it would need a refit |

**I1546's claim held:** all WAR mends together move **8 of the season board's top 50** (claim: at least 5; my odds were 70%, about 9). **It rests on one call.** If the hits bonus is kept and everything else mended, the number is 0.

VOE with its faults mended (rows 3 and 8) moves 12 of its top 50.

**Mending the books does not bring the two measures closer**, and was not meant to. The board flags 155 players where WAR and VOE disagree sharply. After every mend, 228 would be flagged.

**WAR is not independent of VOE today:** WAR's weekly forecast takes VOE's projection as one of its inputs.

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

Full table: `out/moves.csv`; names: `out/movers.csv`; totals by position: `out/totals_by_position.csv`. Only faults are mended. Nothing is moved to bring the models closer.

| WAR mend, alone | Season board: top 50 moving 10+ | Forward: top 50 moving 10+ |
|---|---|---|
| No hits bonus | 8 | 34 |
| One share a target | 0 (already so) | 5 |
| Quarterback keeps half his run | 0 (already so) | 5 |
| Other runners paid | 0 | 0 |
| One replacement rule | 0 | 0 |
| Aborted snaps to the team | 0 | 0 |
| **All together (the reading)** | **8** | **33** |

| VOE mend | VOE's ranking: top 50 moving 10+ |
|---|---|
| One share a target | 18 |
| A sack counted once | 0 |
| **All VOE faults** | **12** |
| Option: one replacement rule in the board's VOE column, alone | 41 |
| Option: all VOE faults plus that rule | 40 |

**Biggest movers, season board, all WAR mends:** Trey Hendrickson 38th to 921st, Will McDonald IV 47th to 572nd, Myles Garrett 44th to 461st, Nik Bonitto 40th to 260th, Zach Allen 23rd to 166th, T.J. Watt 28th to 148th. Up into the top 50: Mark Andrews (88th to 47th), Tank Bigsby, Emanuel Wilson, Ja'Marr Chase.

**Forward value** also sees Taysom Hill go from 1,073rd to 25th once his runs are paid.

**Totals by position, season board, all WAR mends (wins):** DL 38.4 to 3.9, LB 35.3 to 6.4, QB 45.4 to 46.4, TE 4.8 to 6.9, WR 12.3 to 10.0, RB 37.1 to 37.2, DB and OL unchanged.

**VOE, all faults mended:** QB 13.8 wins to -26.4, WR 68.4 to 26.9, TE 19.9 to 7.7; Joe Burrow falls 21st to 1,146th. That is fault 1 showing through fault 3: halve the passer's share while sacks stay wholly his, with no replacement level, and most quarterbacks fall below zero. With the replacement rule added, quarterbacks total 55.1, backs 16.3, receivers 9.2, and the biggest movers are quarterbacks rising back (Aaron Rodgers, Caleb Williams, Anthony Richardson). **VOE's pass can't be shared without a replacement rule being chosen with it.**

**The hits bonus, a note.** Dropping it was fixed in advance as the smallest change that pays a sack once. The accounting says it is paid twice. It does not say the bonus is useless: it may carry what plus-minus is too noisy to see.

## Judgment calls: options side by side

Each row is "all WAR mends" with one call changed. None is chosen here.

| Call | Option | Season top 50 moving 10+ | Forward |
|---|---|---|---|
| (the reading) | QB half, pass half each, no hits bonus | 8 | 33 |
| A quarterback's own run | all his | 9 | 34 |
| Split of a pass | passer 62% (how much each repeats) | 9 | 32 |
| Pass rushers' hits | keep the bonus | 0 | 6 |

The other calls are VOE's replacement rule (table above) and whether VOE means to rate the passer and the receiver each on the whole play. If it does, row 3 is a chosen difference, not a fault. Nothing written says so today.

**What-ifs that are not mends** (they pull one model towards the other): WAR priced at VOE's smoothed EPA moves 15 on the season board; VOE at raw EPA moves 10; VOE paying a quarterback half his run moves 3.

Not built: giving the other half of a quarterback's run to the linemen. Their plus-minus already sees that run, so it would pay it twice. Also not built: refitting plus-minus without sack plays, which picks plays by their outcome.

## The differences, sorted

(a) **chosen:** a brief, decision or code comment gives a reason. (b) **accidental:** none found. (c) **a fault inside one model.** `D` = `docs/decisions`.

| Difference | Sort | Where the reason is, or the fault |
|---|---|---|
| Price of a play: VOE smoothed, WAR raw | a | D0072 item 3 (VOE); D0098 item 3 (WAR, carried over from the gate) |
| Defense: VOE counts named events, WAR uses plus-minus | a | D0072 item 6; D0098 item 3 |
| Replacement: VOE's values are over its group's average, WAR's over replacement | a | "value over expected" (D0072 item 8); D0098 item 13 |
| A quarterback's run: VOE to the runner whole, WAR's season board half | a | D0072 item 6; D0114 (the CEO: half "for now") |
| A pass: WAR's board halves it | a | D0100, D0140 |
| Shrinkage: VOE by chances, WAR by sizing multipliers | a | D0072 item 6; `sizing.py:1-5` |
| Seasons pooled: VOE offense three, WAR one (LB, DB three) | a | D0072 item 8; D0098 item 3 |
| Minimum chances and snaps | a | comments at `values.py:27`, `ratings.py:24`, `board.py:17` |
| Coverage left out of VOE's published sum, counted in the board's column | a | D0073; `ratings.py:276` |
| Only WAR's forecast adjusts for the opponent | a | D0130 |
| Units: VOE a chance, WAR a snap on the field | a | each module's docstring |
| Position labels (1 of 8,165 player-seasons) | b | VOE takes the on-field mode, WAR the weekly roster |
| Hits bonus on top of plus-minus | c | twice (WAR) |
| Line plus-minus on top of skill shares | c | twice (WAR) |
| Forward value: passer whole and receiver whole | c | twice (WAR), and a second rule beside the season board |
| Forward value and forecast: quarterback runs | c | nobody (WAR) |
| Receivers' and tight ends' runs; aborted snaps | c | nobody (WAR) |
| Back targets: values half, forecast none | c | two rules (WAR); D0140 chose it for values only |
| Season board vs history replacement; in-season replacement (F1524) | c | two rules (WAR) |
| Targeted pass: passer whole and receiver whole | c | twice (VOE); D0072 lists the jobs but not that they should add past the play |
| Sack plus hit on one sack | c | twice (VOE) |
| Board's VOE column: replacement for some positions only | c | two rules; applied by WAR's `board.py:73-75` |

Penalties with no play, two-point tries, kneels and spikes pay nobody in both. They are dropped on purpose (`V/data.py:67-69`, `W/data.py:75-77`), so they are not faults here.

## Where one model reads the other

| Where | What is read |
|---|---|
| `W/data.py:40, 121` | WAR loads VOE's saved `voe/job_values`, version 3 |
| `W/ratings.py:275-285` | turns them into VOE points per snap on the field |
| `W/run.py:297, 305` | projects them onto each week's lineup: the column `Pv` |
| `W/run.py:48` | **`Pv` is in the base of WAR's weekly forecast**, so every "WAR adds" test was measured on top of VOE, and the forecast is not independent of it |
| `W/run.py:485`, `W/board.py:73-75` | the board's `voe_war`: VOE's events with WAR's replacement, positions and points per win |
| `W/run.py:756-760` | the disagreement flags compare the two |
| `W/run.py:849, 856` | saved history (`voe_points`) and weekly units (`Pv`) carry VOE forward |
| `W/downstream.py:50-52` | a report setting the two side by side |

VOE reads nothing of WAR. Both read the same play, snap and participation tables. A test that means to compare two independent forecasts has to take `Pv` out of WAR's first.

## Two details behind the sort

- **In-season replacement (F1524):** taken over every kind of touch, not within position: for 2024, tight ends 0.059 vs 0.101 a touch within position, receivers 0.059 vs 0.084. Weekly forecast only.
- **Sizing that can switch off (F1523):** the code can set every multiplier to 1.0 (`sizing.py:64-66`). It never has in version 7: the smallest spread is 0.20. WAR's season value is unsized except the hits bonus, which carries the forward multiplier (`sizing.py:93`).

## The disagreement flags

The task said 160: that is the older `board_2024_v3.csv`. The shipped board (`board_2024_v4.csv`) has **155**. A flag means WAR's and VOE's percentile within the position differ by 40 points or more.

Each went into the first bin that fits (`out/flags.csv`), with only faults mended:

| Bin | Flags |
|---|---|
| VOE has no value at his position (offensive linemen) | 38 |
| Cleared by mending faults (13 of them defensive backs) | 23 |
| **Stands: the two models differ about him** | **94** (46 DB) |

Of the 94 that stand, 6 would clear if the board's VOE column used one replacement rule.

Read bin 2 with care: flags near the 40-point line flip easily, and mending creates more than it clears.

| Columns compared | Of the 155, still flagged | Newly flagged | Flags on the board |
|---|---|---|---|
| As the board shows them | 152 | 4 | 156 |
| WAR mended only | 144 | 83 | 227 |
| VOE mended only | 136 | 22 | 158 |
| Both mended | 132 | 96 | 228 |
| Both mended, plus one replacement rule (not a mend) | 128 | 92 | 220 |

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
