# Night batch N3, the rest: saved walks

**Run 2026-12-06** in a session started by the build chat, branch `claude/n3-rest-saved-walks-b799fd`. Odds and pass rules were committed first in [`N3b_bets.md`](N3b_bets.md) (commit ca18e60). Every script starts with `seal()` (decision 0079); no read raised `SealedSeason`. No package code changed, so no pytest run. No MLflow runs (discovery). No new technical decision file.

## In short

- **Three things pay:** blending context-live's trees with its linear rung (I66), trees for opportunity-quality's 3-game forecast and receiving yards (I103), and reading the COVID codes right in availability's next-3 forecast (I139, much more than bet).
- **One needs your go:** the 3-game trees reverse on 2014-2015, which blocks shipping (W14).
- The QB mixture fails (I120). The before-and-after's link with a QB's rating is carried by the team's starting rate (I488).

## Verdicts against the odds

Intervals are 90%. A positive gain is better.

| Idea | Odds (written first) | Result | Matched? | Close as |
|---|---|---|---|---|
| **I66** 50/50 blend of trees and linear means | 55% lowers rushing yards' squared error; 0.1 to 0.3 points of share | 2023-2024 rushing **+0.23 points (+0.13 to +0.32)**, dropback **+0.15 (+0.08 to +0.21)**, both seasons. Earlier 2017-2022 (situation rungs): +0.27 (+0.22 to +0.32) and +0.13 (+0.10 to +0.16). Top tenth of rushing: actual 5.20, trees 6.09, blend 5.73 | Yes; size inside | **Graduated** (context-live's next build) |
| **I103** trees for the other horizons | 75% win at 3 games (about 1%); 50% rest of season | Range score, 2016-2024: 3 games **+1.71% (+1.41 to +2.05)**, all 9 seasons; rest of season +0.29% (−0.06 to +0.67), tie; receiving yards **+1.62% (+1.34 to +1.88)**, all 9. Earlier 2014-2015: 3 games **−1.24% (−2.19 to −0.29)**, rest +5.18%, receiving yards +3.56% | 3 games held, size above; rest a tie | 3 games **graduated, shipping blocked** (W14); receiving yards **graduated**; rest of season **killed** (tie goes to the lasso) |
| **I120** QB thrown touchdowns as a mixture | 55% the 1+ slope reaches 0.9-1.1 with error under 3 points | Slope **1.06**, error **3.8 points**: fail. Negative binomial: slope 0.76, error 2.9. Log loss of 1+: mixture **−0.76% (−1.87 to +0.39)** against it; of 2+: −3.85% (−4.86 to −2.79) | No | **Killed** |
| **I139** the COVID reserve codes | 80% next 3's 2020-2021 range score improves 1%+; under 0.2% on the whole backtest | Next 3, 2020-2021 **+5.02% (+3.44 to +6.61)**; 2022-2024 +1.51% (+1.18 to +1.85); whole backtest **+2.16%**. Rest of season: 2020-2021 +1.67%, 2022-2024 **−0.98% (−1.43 to −0.49)**, whole +0.09% | First part held, size far above; "under 0.2%" wrong for next 3 | **Graduated for next 3**; rest of season **mixed** |
| **I488** before-and-after: regression to the mean? | 65% the r falls under 0.2 once partialled (80% 0.0 to 0.3) | QB +0.37 → **−0.02 (−0.20 to +0.17)**. RB +0.35 → **+0.23 (−0.06 to +0.48)**. Beyond donor teams' ordinary fall-back: QB +0.17, RB +0.10, both intervals including zero | QB yes; RB just over the line; both inside the range | **Answered**: mostly yes, see the case against |

**Count:** 3 of 4 gain ideas pay (I66, I103, I139); I488 is a question, now answered. The batch row expected about 3 of 6 for all of N3.

## What was wrong with the runner's two attempts

- **I66 was not really blocked.** The backtest's saved frames (`interim/context_live_build/backtest/<outcome>.parquet`) hold every rung's mean on the same plays, keyed by `game_id` and `play_id`. Nothing needed refitting for 2023-2024.
- **I120 was unfair in two ways.** Its "keeps the job" share was games played so far over team games, so every QB counted as a non-starter before his first game (35% of rows). It also compared with a Poisson. Here the chance is a logistic regression on the depth chart, injury report and past snaps known at the forecast moment, fit on earlier seasons (its slope 0.86), and the comparison is a negative binomial on the same means, spread fit on the same earlier rows.

## Technical calls

1. **I66:** the linear partner is the linear rung with the same inputs (`3-live-linear`). The earlier-seasons check uses the situation rungs, since live fields start in 2022. A weight fit on each training window's last fifth swung from 0.12 to 0.69 on rushing and did no better, so the fixed 50/50 is the one to ship.
2. **I103:** only the mean's method changes; horizon trees keep the lasso rung's way of making ranges (coverage of the 80% range: 0.800 against 0.804 at 3 games).
3. **I120:** "keeper" is half the offensive snaps or more in at least half of the team's remaining games. A second comparison (negative binomial with its spread split by depth chart) is reported too.
4. **I139:** R59 is read as listed and Out that week, still a health absence; R62 leaves the record and the rows. Done by wrapping two functions in the script, not in the package. `n3b_i139_check.py` shows today's code reproduces the saved old walks exactly, so the gain isn't drift. It leaves one cache file, `interim/availability/build/n3b_i139_features.parquet`.
5. **I488:** the starting rate is the 8 games before; donors are the other 31 teams' same side on the same weeks.
6. **Commit trailer:** these commits say Claude Sonnet 5.5, the model that ran, not Opus 5.5 as the brief asked.

## New findings

- **F550 (I66):** a 50/50 blend of context-live's trees and linear means beats the trees for rushing and dropback yards (+0.23 and +0.15 points of share), mostly by pulling in the trees' over-shoot at the top.
- **F551 (I103):** trees beat the lasso by about 1.7% of the range score for opportunity over the next 3 games and for next game's receiving yards, in every season 2016-2024; over the rest of the season they tie.
- **F552 (I120):** a two-part mixture fixes the slope of a QB's rest-of-season 1+ thrown-touchdown chance (1.06) but not its calibration error (3.8 points), and is no better than the negative binomial in log loss.
- **F553 (I139):** reading Reserve/COVID-19 as injured reserve hurt availability's next-3 forecast well past 2021: fixing it gains 5.0% in 2020-2021 and 1.5% in 2022-2024, through the moves the chain learns.
- **F554 (I139):** the rest-of-season chain under-forecasts absences in 2022-2024 (1.69 games against 1.74 actual) and the fix widens that (1.58), so the COVID stints had been hiding part of a miss.
- **F555 (I488):** F455's before-and-after correlation is carried by the team's starting rate: a QB's rating correlates 0.63 with it, and any team gives back about two thirds of a hot or cold 8 games.

## The case against

- **I66:** the live test is two seasons. The gain is about a quarter of a point of share on forecasts that explain 2.5%. The earlier check blends different inputs from the live rungs. Only the mean is blended, so the published ranges would need their own look.
- **I103:** the reversal sits on 2014 (−3.3%; 2015 +0.7%), which trains on 2013 alone, so thin data is the likely cause, but that is not tested. The same two seasons swing hard the other way for the other variants, so they are a noisy check. The yardstick boards were not re-scored.
- **I120:** one design of mixture. The non-keeper's rate and the keeper definition are choices. By season the slope runs from 0.68 to 1.58, and 2021 alone costs 11%.
- **I139:** 2022-2024 gains for next 3 and loses for rest of season from the same change. R59 as "Out" was one of the two readings the idea named; its own state was not tried. Next game and games-played were not re-walked. 2020-2021 are unusual seasons that won't recur.
- **I488:** partialling the starting rate also removes real signal, because the starter produced that rate. Partialling the games 9 to 16 before instead leaves +0.36 (QB) and +0.34 (RB). So this says the before-and-after cannot separate a player's value from a hot stretch, not that absences cost nothing. 72 QB and 52 RB events.

## Fitting ideas not run

- **I462:** already killed in C1.
- **I117's confirmation against the shipped B:** td-expert's next build, as the first N3 note says.

## New ideas (odds written now; they need homes)

| # | Idea | Odds | Size (middle, 80%) | Proposed home |
|---|---|---|---|---|
| **I550** | A QB's season touchdowns from a distribution of games started (0 to all left) times a count per start, in place of two parts | 30% meets I120's bar | 1+ log loss +0.5% (−2% to +3%) | td-expert's next build |
| **I551** | A walk-forward recalibration of the rest-of-season absence mean removes the 2022-2024 loss from the COVID fix | 55% | rest range score 2022-2024 +1% (−0.5% to +2.5%) against the shipped chain | availability's next build |
| **I552** | The same blend for context-live's other amounts (depth of target, time to throw) | 55% it beats the trees for both | +0.1 points of share (−0.02 to +0.25) | context-live's next build |
| **I553** | A 50/50 blend of lasso and trees for rest-of-season opportunity | 55% it beats the lasso | range score +0.7% (−0.2% to +1.5%) | opportunity-quality's next build |

## Suggested spot-check

**I139 in 2022-2024:** take the reserve-state rows and compare the old and new chains' moves out of reserve. It decides whether next 3's gain and rest of season's loss are the same correction seen twice.

## Question for the CEO

**Should the 3-game trees (I103) ship despite reversing on 2014-2015?** They win every season from 2016 (+1.7%) but lose 1.2% on 2014-2015, and under your rule that blocks them. My recommendation is to hold until opportunity-quality's next build checks whether the thin 2013 training window is the cause.

## Rows for the build chat to log (shared tables not edited here)

- **IDEAS:** graduate I66, I103 (3 games blocked by W14; receiving yards; rest of season killed), I139 (next 3; rest mixed); kill I120; close I488 as answered; add I550-I553.
- **FINDINGS / KNOWLEDGE:** F550-F555; mark F455 explained by F555.
- **NIGHT_BATCHES:** N3 fully run 2026-12-06.

## Files

`n3b_common.py`; `n3b_i66.py`, `n3b_i103.py`, `n3b_i120.py`, `n3b_i139.py`, `n3b_i488.py`, each with its `.txt` and `_seasons.csv`; `n3b_i139_check.py` and `.txt`.
