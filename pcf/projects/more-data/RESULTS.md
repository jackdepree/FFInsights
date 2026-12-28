# Getting more real data: what it settled

Branch `claude/more-data-513735`, 2026-12-28. Rules were committed before each part's answers
([`RULES.md`](RULES.md), [`RULES_B.md`](RULES_B.md), [`RULES_C.md`](RULES_C.md)). Seasons through 2024.

## In short

- **Older plays settle about a third of the "couldn't tell" pile.** Of 30 open questions, 11 now have an answer: 6 yes,
  5 no. 1 is still unsettled, and for 18 the test still can't see an effect of the expected size, so they weren't opened.
- **Most of the new yeses are small.** Two of the six are below the size we said would matter, and one (F124) is the
  opposite of how it sounds: a rate that just rose tends to fall back.
- **Filled-in pressure can't be judged.** The guess is a little better than counting hits, but no test can see whether it
  forecasts the next season or game better by the expected 0.3%. So 2006-2015 was not filled.
- **College data: transfers seem to keep less than NFL players who change teams**, mostly in receiving and defense. That
  is a measurement, not a passed test: neither college question can be seen at its expected size.

## Words used

- **gain:** percent less squared error when forecasting each season from earlier ones only.
- **share kept / coef:** how much of a number carries into next season.
- **90% range:** where the answer plausibly lies; a range crossing zero hasn't settled the sign.
- **planted check:** we hide a fake effect of the expected size and see how often the test finds it. Under 60%, the real
  answer isn't opened.

## Part 1: the pile reopened (I1590)

**Claude's bet** (before any test): 55% that 10 or more settle; "middle 10, mostly as no". Ten or more settled (11):
held. "Mostly as no" did not: 6 yes, 5 no.

The list, what was dropped from it and why are in [`RULES.md`](RULES.md); the fixed order in [`ORDER.md`](ORDER.md).
Each item was rebuilt against a plain baseline, the same way for both eras. So a "yes" here is about that plain version,
not about the original expert's forecast.

| # | Item | Question | Planted: found, 1999-2015 / pooled | 1999-2015 alone (90%) | 2016-2024 alone | Pooled (90%) | Range narrowed | Answer |
|---|---|---|---|---|---|---|---|---|
| 1 | I1247 | Backs' yards a carry rise with a running QB | 45% / 72% | not opened | not opened | not opened | — | Can't see it |
| 2 | H355 | Movers keep less of their tackles for loss (coef) | 89% / 100% | -0.082 (-0.142 to -0.022) | -0.107 | -0.091 (-0.135 to -0.045) | 38% | **Yes** |
| 3 | H9 | More rock-paper-scissors circles than chance (share) | 99% / 100% | +0.005 (-0.003 to +0.012) | +0.012 | +0.007 (+0.001 to +0.013) | 31% | **No** |
| 4 | F1139 | A QB's runs help forecast his EPA | 17% / 12% | not opened | not opened | not opened | — | Can't see it |
| 5 | I1135 | Halftime leader's offense explains the second-half shrink (points) | 95% / 99% | +0.053 (-0.203 to +0.304) | +0.001 | +0.034 (-0.170 to +0.240) | 39% | **No** |
| 6 | F64 | Rushing TDs over expected partly repeat (share kept) | 100% / 100% | +0.167 (+0.103 to +0.230) | +0.242 | +0.199 (+0.142 to +0.253) | 42% | **Yes** |
| 7 | F955 | Recalibrated chance of a QB throwing a TD | 24% / 32% | not opened | not opened | not opened | — | Can't see it |
| 8 | F989 | Team yards rebound when the QB returns | 27% / 42% | not opened | not opened | not opened | — | Can't see it |
| 9 | F62 | QB red-zone carries add to rushing TDs (gain) | 91% / 100% | +1.64% (-0.48% to +3.86%) | +7.07% | +4.85% (+1.16% to +7.88%) | 31% | Unsettled |
| 10 | H3 | Win probability says more than margin (gain) | 63% / 86% | -0.28% (-0.59% to -0.04%) | +0.01% | -0.18% (-0.38% to -0.02%) | -61% | **No** |
| 11 | H40 | EPA and win probability a series add | 24% / 42% | not opened | not opened | not opened | — | Can't see it |
| 12 | H7 | Passing and rushing parts add to margin | 21% / 48% | not opened | not opened | not opened | — | Can't see it |
| 13 | F953 | QB's share of carries adds to his rushing yards (gain) | 98% / 100% | +0.68% (+0.14% to +1.28%) | +1.23% | +0.95% (+0.48% to +1.44%) | 26% | **Yes** |
| 14 | F1132 | Run stops beat tackles for loss | 11% / 16% | not opened | not opened | not opened | — | Can't see it |
| 15 | I36 | Discount last year after a new QB or coach | 1% / 2% | not opened | not opened | not opened | — | Can't see it |
| 16 | F1543 | Other backs run worse without the lead back | 58% / 80% | not opened | not opened | not opened | — | Can't see it |
| 17 | H27 | A moved QB's pass rate travels | 25% / 36% | not opened | not opened | not opened | — | Can't see it |
| 18 | F933 | A QB's own miss size adds to his range (gain) | 95% / 100% | -0.01% (-0.08% to +0.07%) | +0.04% | +0.01% (-0.05% to +0.08%) | 37% | **No** |
| 19 | F1262 | A QB-receiver pair part, same coach | 52% / 76% | not opened | not opened | not opened | — | Can't see it |
| 20 | F654 | Big receivers repeat red-zone TDs more | 16% / 28% | not opened | not opened | not opened | — | Can't see it |
| 21 | F991 | Weak run defense shifts targets to backs (points) | 100% / 100% | +0.069 (-0.120 to +0.255) | -0.002 | +0.040 (-0.078 to +0.153) | 31% | **No** |
| 22 | F124 | A rate's recent change adds (gain) | 66% / 94% | +4.70% (+3.07% to +6.29%) | +6.18% | +5.36% (+4.09% to +6.56%) | 33% | **Yes** (read below) |
| 23 | I1251 | Teammates' EPA helps forecast a receiver | 13% / 36% | not opened | not opened | not opened | — | Can't see it |
| 24 | F1135 | Drop interceptions from a receiver's EPA | 24% / 43% | not opened | not opened | not opened | — | Can't see it |
| 25 | F951 | Efficiency adds to rest-of-season volume | 4% / 26% | not opened | not opened | not opened | — | Can't see it |
| 26 | I902 | New coach's pass volume times target share | 0% / 0% | not opened | not opened | not opened | — | Can't see it |
| 27 | H268 | Rates at several grains forecast better (gain) | 100% / 100% | +0.21% (+0.06% to +0.36%) | +0.39% | +0.30% (+0.21% to +0.40%) | 20% | **Yes**, small |
| 28 | F1002 | A bundle of small inputs adds to receiving yards (gain) | 95% / 100% | +0.47% (+0.31% to +0.63%) | +0.55% | +0.51% (+0.40% to +0.62%) | 18% | **Yes**, small |
| 29 | H296 | The QB decides who gains when the top receiver is quiet | 37% / 62% | not opened | not opened | not opened | — | Can't see it |
| 30 | F1267 | New QB's lift helps the receiver | 0% / 0% | not opened | not opened | not opened | — | Can't see it |

"Range narrowed" compares the pooled 90% range with the 2016-2024 one. H3's got wider (-61%): its older seasons are
noisier. **No answer reverses between eras.**

### Reading the yeses

- **F64, rushing touchdowns over expected:** a player keeps about 0.20 of them (backs alone 0.087, 0.035 to 0.138; the
  finding's "about a tenth" stands).
- **F124, read with care:** the gain is real (5.4%), but every one of the eight weights is **negative**. A rate that just
  rose tends to fall back. It is the earlier season pulling the latest one back, not momentum. The finding's wording,
  "where a rate was heading adds", reads the wrong way round in football terms.
- **F953, a quarterback's share of carries:** +0.95%, up in 17 of 24 seasons.
- **F1002, the bundle of small inputs:** +0.51%, up in all 18 seasons scored. It is measured against trailing yards and
  targets only, so it does not overturn "nothing visible beside the volume forecast".
- **H268, several grains:** +0.30%, up in 17 of 18 seasons; below the 0.5% we said would matter.
- **H355, movers and tackles for loss:** real (-0.09 on the slope; a shade under the 0.10 that would matter). In like units
  tackles for loss read -0.10, run stops -0.06, games played -0.015 (crossing zero). So it is tackle stats in general, not something special to tackles for loss.

### The noes

F933 (+0.01%, range under 0.5%), F991 (+0.04 points, inside ±0.5), H3 (win probability: -0.18%), H9 (circles: +0.7
points of share, range wholly under the 2 points that would matter, though it just clears zero) and I1135 (+0.03 points).

### Proposed to the CEO (hunches are the CEO's to close)

| Hunch | Proposed |
|---|---|
| H3, win probability says more than margin | Leaning failed |
| H9, rock-paper-scissors | Stays leaning failed |
| H268, several grains | Held, small (+0.30%) |
| H355, tackles for loss are the scheme's | Movers keep less, held; but run stops show it as much |

### Can't see

18 items were not opened; the table shows how rarely each planted effect was found. Five of them are found under 25% of
the time even pooled. With nothing planted, the gain tests almost never pass; the three coefficient tests pass 8-9% of
the time against the 5% intended, so read F64 and H355's ranges as a little narrow.

## Part 2: filled-in pressure (I1549)

A model learned from 2020-2024 which dropbacks were pressured (hits, depth, down, distance, situation), then guessed
2016-2019 with the truth hidden.

**How good is the guess** (measured, decides nothing):

| | Filled | Hits (and sacks) only |
|---|---|---|
| Telling pressured from clean, play by play (0.5 = coin flip) | 0.69 | 0.63 |
| Link with the true rate, quarterback seasons (156) | 0.78 | 0.75 |
| Link with the true rate, pass-rush unit seasons (128) | 0.75 | 0.74 |
| Repeats next season, quarterbacks, 2016-2019 (truth 0.33) | 0.53 | 0.47 |
| Repeats next season, rush units, 2016-2019 (truth 0.38) | 0.39 | 0.35 |

**Does it forecast better?** Not opened.

| Test | Cases | +0.3% found | +1% found | +10% found |
|---|---|---|---|---|
| Next season, quarterbacks | 85 | 3% | 14% | 44% |
| Next season, rush units | 96 | 12% | 11% | 56% |
| Next game from the last 8, quarterbacks | 1,737 | 31% | 68% | 100% |
| Next game from the last 8, rush units | 1,917 | 30% | 78% | 100% |

Under the rules, no test could be opened, so practice did not pass and **2006-2015 was not filled**. The next-game test
could see a gain of 1%; the expected 0.3% is below what four seasons can show. Claude's 15% is not scored.

Two things learned on the way: participation data leaves pressure blank on sacks for 2016-2022 (we counted every sack as
pressure), and 2016-2017 flag pressure less often (25% of dropbacks against about 30%).

## Part 3: college data (I1591, I1592)

College Football Data, 2010-2024, 90 calls of the 150 allowed. Terms checked 2026-12-28: our use is allowed; raw data may
not be republished, so it stays out of git. Defense stats start in 2016.

### Who keeps a stat after changing schools (I1591)

**The claim** (college and NFL rank the stats alike) **can't be seen:** a true link of +0.5 across 19 stats would be found
30% of the time (with nothing planted, 4%). Claude's 45% is not scored.

**As a measurement only:** the share of the stayers' year-to-year repeat that movers keep.

| Stat | College movers | College share kept (90%) | NFL movers | NFL share kept (90%) |
|---|---|---|---|---|
| Catch share | 198 | 0.18 (0.00 to 0.44) | 327 | 0.56 (0.37 to 0.75) |
| Receiving yard share | 198 | 0.04 (0.00 to 0.31) | 327 | 0.60 (0.40 to 0.79) |
| Yards per catch | 198 | 0.17 (0.00 to 0.47) | 327 | 0.66 (0.44 to 0.90) |
| Carry share | 174 | 0.49 (0.19 to 0.77) | 128 | 0.48 (0.22 to 0.74) |
| Yards per carry | 174 | 0.68 (0.42 to 0.95) | 128 | 0.20 (0.00 to 1.19) |
| Completion % | 109 | 0.19 (0.00 to 0.50) | 72 | 0.53 (0.19 to 0.85) |
| Tackle share | 532 | 0.54 (0.36 to 0.72) | 749 | 0.83 (0.70 to 0.97) |
| Tackles-for-loss share | 532 | 0.45 (0.26 to 0.66) | 668 | 0.66 (0.48 to 0.85) |
| Sack share | 532 | 0.48 (0.24 to 0.75) | 749 | 0.94 (0.79 to 1.10) |
| Passes-defended share | 532 | 0.43 (0.20 to 0.67) | 749 | 0.80 (0.66 to 0.95) |

All 19 are in [`explore/college_open1.json`](explore/college_open1.json). Keeping only same-level moves changes little.
One oddity: solo share of tackles stays with an NFL player not at all (0.00), but partly with a college one (0.59).
Transfers are not a random group (many move because they stopped playing), and college data has no games played, so a
share mixes playing time with skill.

### A rookie's college record beside his draft pick (I1592)

1,869 drafted players, 2016-2024; 89% matched to a college season. **Not opened: the test can't see it.**

| Value | Rookies scored | +0.2% found (expected) | +1% found | +3% found |
|---|---|---|---|---|
| VOE, first season | 1,446 | 12% | 60% (59.5) | 93% |
| WAR, first season | 1,235 | 9% | 38% | 90% |

A college record worth 3% on top of the pick would have been seen; whether there is one was not looked at. Claude's 12%
is not scored.

## The case against

- **The yeses lean on the plain baseline.** Against the expert's real forecast, a gain of 0.3-1% could easily vanish
  (F953 and F1002 already sat beside stronger forecasts and showed less there).
- **Older football is different football.** The answers agree across eras, but "1999-2015 alone" is fresh evidence only if
  the thing hasn't changed; where data holes forced it, targets skip 2003-2008.
- **Thirty chances.** A correction for thirty tests was applied; all six yeses also clear zero on 1999-2015 alone.
- **The college table compares unlike moves.** A transfer and an NFL free agent leave for different reasons.

## Checked twice

[`rebuild.py`](rebuild.py) and [`rebuild_bc.py`](rebuild_bc.py) redo the deciding numbers from the raw files, sharing no
code. Part 1's 12 opened answers match to four decimals (H9, a simulation, to 0.001). Part 2's and I1592's planted checks
agree on every open-or-not call (I1592's +1% rate for VOE reads 56% there and 59.5% here, under the bar both times).
Four of I1591's movers' and stayers' links (two stats, two leagues) match. I1591's planted 30% was **not** rebuilt.

## Technical calls you can veto

1. "Starts after 1999" read strictly: nothing using air yards or expected pass. A 2006-on reading would add items.
2. Items rebuilt with plain baselines, not the original experts.
3. Regular season only; no target seasons for 2003-2008.
4. Where nothing can be shuffled, the planted check uses the test's own resampling noise.
5. All 30 counted in the correction, including the 18 not opened.
6. Sacks always count as pressure.
7. A second, next-game test was added to the pressure question, in the rules, before any answer.
8. College: level held by power conference or not; FBS schools only; rookies matched by name and school.
9. The assumed spread and link sizes inside I1591's planted check.

## What went wrong

- The first row count showed older rosters use other position names and team codes; fixed before any answer.
- One era cell for H9 came out empty from a too-strict row minimum; fixed after the first opening, then H9 rerun. Pooled
  and older numbers unaffected.
- The opened answers used 20,000 resamples where the rules said 2,000.
- Two scripts depended on the order rows came back in. The NFL movers' table did (a tied "main team"): fixed and rerun,
  numbers moved by 0.01-0.03. The planted checks do too: a rerun read F124's older-season rate as 63% against the 66%
  recorded before opening. Both are over the 60% bar, F124 by little.
- F124 was written with a direction that reads as momentum; the answer is its opposite.
