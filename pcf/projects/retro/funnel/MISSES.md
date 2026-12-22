# Where the winners' base still loses: the misses study (2017-2020 only)

Round two, step 1C ([`../haiku_pilot.md`](../haiku_pilot.md)). Script: [`misses.py`](misses.py); every table as a csv in [`proof/`](proof) (`misses_targets.csv`, `misses_carries.csv`, `misses_by_season_*.csv`, `misses_summary.txt`, `misses_sim.txt`). **No fixes were tried.** Nothing from 2021 on was read: the script loads the haiku files (which end at 2020) and 2016-2020 play data for the starting quarterback.

## The answer in short

1. **Almost nothing is recoverable by a group-wide correction, for any group known before kickoff.** The best pre-kickoff row removes at most 0.4% of its target's squared error, and most rows are within noise of 0. The base is already well calibrated for backs, receivers and tight ends, for a teammate out, a return, a new team, a new quarterback, a lopsided line, rest and the injury report.
2. **A model of the miss built on all these flags** (small trees, fit on earlier seasons, next season scored) removes **+0.20% (-0.11 to +0.53) of targets' squared error and +0.74% (+0.01 to +1.57) of carries'** on 2020, and **loses 2.2% / 4.2% on 2019** (one training season). So the flags together hold little too. This is a ceiling for these flags and this method, not a promise.
3. **The error is mostly luck and shocks nobody sees before kickoff.** Estimated luck is about 90% of targets' squared error and 82% of carries' (a floor of 62% / 38% if the outcome were a plain Poisson count). The shocks are large: games where the team's total came in 25% off the forecast hold 38% of targets' squared error and 53% of carries', and games where he got under half or over 1.5 times his expected snaps hold 25% and 44% (the two overlap): **not forecastable** (tables below).
4. **If the team's total had been known exactly, 16.5% (15.4 to 17.5) of targets' and 24.2% (22.0 to 26.4) of carries' squared error would go; if his snap share had been known, 19.8% and 33.2%; both, 34.8% and 59.9%.** These are hindsight, not a target: they say where the large unknown sits (team volume and his snaps), and that the groups above don't see it in advance.
5. **Little is recoverable anywhere** from groups known before kickoff, so round two's search should expect gains of the 0.1-0.4% kind, the size the pilot's weaker winners had (per_snap +0.25%). Those are findable (the final read sees 0.15% at 80% power) but small.

## The base's forecasts: walk-forward, and which seasons that leaves

The base's forecast for season s is a per-position line on **[the shipped forecast, the no-history flag, the winners' columns for that target]**, fit on games played in **2017..s-1** (the shipped forecast, which has the same walk-forward form, exists from 2017). That leaves **2018, 2019 and 2020** (5,484 / 5,418 / 5,660 played player-games). **2017 has no honest base forecast** (no earlier season with a shipped forecast to fit weights on), and **2018's weights are fit on one season**, so 2018 is the weakest year: several carry rows are large in 2018 and gone in 2019-2020 (`misses_by_season_*.csv`). Every table therefore also gives the **2019-2020 result alone** ("firm, 2019-20 only").

Check against the scorer: squared error of targets + carries together on 2019-2020 is **11.05** for this walk-forward base and **11.14** for the scorer's own baseline beside the same columns (the scorer fits from 2016 on the raw product; this fits from 2017 on the shipped forecast). The difference, 0.8%, is why the base here isn't claimed to be the scorer's exact baseline.

## What was known before kickoff

Groups come from `rows` and `outcomes` of earlier games only. Definitions:

- **a key teammate out** = a teammate whose last-8 share of team targets is 12%+ or of carries 20%+ and who is Out, Doubtful or has a chance of being active under 25% in the Saturday run; counted at his own position group (backs; receivers and tight ends) or at the other group.
- **a key teammate returns** = a key teammate who missed the previous game and has a chance of being active of 60%+.
- **back after missing last game only / 3 or more straight** = his previous one (or three) rows were games he did not play, and he has played before.
- **new team** = his team differs from his previous row's. **Rookie** = years in the league 0. **1-4 earlier games** = not a rookie. **Veteran with no earlier game** = in the league but no row played in the file.
- **a new starting quarterback** = the passer with the most attempts in this game differs from the team's previous game. **This one is read from the game itself**, because the files hold no depth chart: it is right when the starter is announced and played (nearly always) and wrong when a starter is hurt early. Treat it as a mild leak: it is the only group that is not strictly pre-kickoff.
- **lopsided / total line**: the betting line is known at kickoff (after the Saturday run, before the game). **Rest, tags, practice status, week, age, snap trend** are in the data dictionary as known by the run.
- **the last game far above / below his average** = last game's targets (carries) at least 4 and twice his last-8 mean, or his last-8 mean at least 3 and last game half of it or less.
- Position and **forecast-size bands** are by the base's own forecast.
- **Not forecastable** (known only after the game, marked in separate tables): he got under half (over 1.5 times) his expected snaps (injury, benching, blowout or a break), his team won / lost by 17+, a one-score game, a shootout (55+ points) or a low-scoring one (35 or fewer), and the team's total targets (carries) came in 25% over / under the forecast. A game he missed isn't scored at all (given-they-play only), so a late scratch isn't in any table.

**Groups overlap.** Of the 16,562 player-games, 29% carry none of 15 event flags, 36% one, 22% two, 13% three or more; the groups that overlap most: Questionable and limited practice (68% of the smaller group), a key teammate returning with a new team (44%), with long rest (37%) and with a big favourite (27%). Each row is its own comparison, and **shares of error do not add up across rows**.

## The columns

- **share of all squared error**: the group's squared misses over all squared misses of that target, 2018-2020. **Average miss** = actual - forecast (positive: the base leans low). **Luck by the curve**: the share of all squared error the luck estimate (below) puts in the group.
- **firm recoverable**: the squared error one group-wide correction would remove (scale the group's forecast by one factor), less what a fitted factor gains from pure noise, as a share of all of that target's squared error. 90% interval from resampling the 153 weeks. It is **a floor**, and the only column I rank on.
- **possible**: the group's squared error beyond the luck estimate. **Not a bound and not for ranking**: see the check. Read it as a lead.
- For the groups defined by an outcome (the not-forecastable table) the miss is large by construction, so their "firm" numbers show the size of the shock, not something to fix.

## Luck: how it is estimated, and the check

Plain luck is the variance of a count no forecast could remove. I estimate it from games where nothing unusual happened (**the luck-curve games**: a veteran of 16+ games, no tag or limited practice, same team and quarterback, last game played, no key teammate out or returning, |spread| under 7, weeks 4-14, 6-9 days of rest; 1,834 games): in them, mean squared miss as a smooth function of the forecast, `a*m + b*m^2` (a Poisson count has a=1, b=0; a gamma-mixed one has b>0). Whatever the forecast misses in those games is counted as luck, so **it overstates luck, and recoverable error is at least what's left**. The least that luck can be is the Poisson floor (variance = the forecast), also given in `misses_summary.txt`.

**Check on made-up data with a known answer** (`python misses.py sim`, `proof/misses_sim.txt`; 200,000 games, outcomes negative binomial with known true means). Group A: the forecast too low by 25% (a real, recoverable miss). B: noisier outcomes, forecast right (pure luck). C: the forecast noisy around the truth (recoverable, signs vary). Percent of all squared error:

| Group | True recoverable | firm | possible |
|---|---:|---:|---:|
| clean | 0.00 | 0.00 | 0.04 |
| A: forecast 25% low | 2.32 | **2.39** | 7.10 |
| B: noisier outcomes only | 0.00 | **0.00** | **17.92** |
| C: noisy forecast | 5.91 | 1.20 | 3.89 |

The true luck share of all squared error is 90.8%; the curve says 71.1% (it undercounts the noisier group's luck). So: **firm finds a real group-wide miss at its size (A), reports 0 for pure luck (B), and finds part of a miss whose sign varies (C): a floor. "Possible" charges B's extra luck as recoverable, overstates A and understates C, so it can't tell a noisier group from a worse forecast.** The "possible" column is kept because it shows where the spread is largest (RB carries, WR targets), but nothing is ranked on it.

## Results

Targets and carries are scored apart. Rows are sorted by firm; groups with fewer than 30 games are left out of the tables (`tagged Doubtful` has 4 and `tagged Probable` has 0 in these seasons).

#### targets: known before kickoff

| group | player-games | share of all squared error | average miss (actual - forecast) | luck by the curve | firm recoverable (90% interval) | firm, 2019-20 only | possible |
|---|---:|---:|---:|---:|---:|---:|---:|
| position TE | 4,380 | 19.4% | +0.09 | 18.0% | +0.12% (+0.04 to +0.25) | +0.10% | +1.4% |
| low total line (<= 40) | 1,280 | 6.7% | -0.22 | 6.6% | +0.09% (+0.01 to +0.27) | +0.03% | +0.1% |
| he is back after missing last game only | 1,018 | 5.0% | +0.16 | 3.4% | +0.09% (+0.02 to +0.21) | +0.19% | +1.6% |
| position RB | 4,925 | 20.8% | -0.08 | 19.1% | +0.06% (+0.01 to +0.16) | +0.04% | +1.7% |
| high total line (>= 49) | 5,184 | 30.7% | +0.05 | 28.5% | +0.06% (-0.00 to +0.18) | +0.05% | +2.2% |
| position WR | 7,257 | 59.8% | +0.05 | 53.0% | +0.04% (-0.01 to +0.14) | +0.03% | +6.8% |
| weeks 15 and later | 3,088 | 18.2% | +0.06 | 16.4% | +0.04% (-0.00 to +0.14) | +0.07% | +1.8% |
| weeks 1-3 | 3,114 | 20.3% | +0.08 | 17.1% | +0.04% (-0.00 to +0.13) | -0.00% | +3.2% |
| forecast targets: 3 to 5 | 3,307 | 26.4% | +0.10 | 22.9% | +0.04% (-0.01 to +0.12) | +0.04% | +3.5% |
| last game's targets far above his average (2x, at least 4) | 884 | 6.8% | +0.19 | 5.4% | +0.03% (-0.01 to +0.13) | +0.02% | +1.4% |
| forecast targets: 5 or more | 3,653 | 45.2% | +0.10 | 43.5% | +0.03% (-0.01 to +0.12) | +0.02% | +1.7% |
| snap share falling (-15 points vs his last 8) | 2,236 | 12.0% | -0.13 | 10.1% | +0.03% (-0.00 to +0.11) | -0.00% | +1.9% |
| a veteran with no earlier game in the file | 86 | 0.2% | -0.29 | 0.2% | +0.02% (+0.00 to +0.04) | +0.02% | +0.0% |
| expected lopsided, big underdog (spread >= 9.5) | 1,334 | 7.5% | -0.09 | 7.3% | +0.02% (-0.01 to +0.12) | +0.05% | +0.3% |
| a new starting quarterback (vs team's last game) | 1,942 | 11.8% | -0.07 | 10.5% | +0.02% (-0.01 to +0.10) | +0.02% | +1.2% |
| a teammate out at his position (key role) | 1,834 | 8.8% | +0.08 | 6.8% | +0.02% (-0.00 to +0.07) | +0.03% | +2.0% |
| he is back after missing 3 or more straight | 361 | 1.3% | +0.13 | 1.0% | +0.02% (-0.00 to +0.10) | +0.10% | +0.3% |
| a key teammate returns (missed last game) | 3,680 | 22.7% | +0.02 | 19.9% | +0.01% (-0.01 to +0.10) | +0.01% | +2.8% |
| long rest (11 days or more) | 1,150 | 6.9% | -0.11 | 6.3% | +0.01% (-0.01 to +0.12) | -0.00% | +0.6% |
| 1 to 4 earlier games (not a rookie) | 408 | 1.5% | -0.14 | 0.9% | +0.01% (-0.00 to +0.07) | +0.02% | +0.6% |
| forecast targets: 1.5 to 3 | 3,922 | 17.1% | -0.06 | 15.1% | +0.01% (-0.00 to +0.05) | +0.01% | +2.0% |
| away | 8,282 | 48.9% | +0.00 | 45.3% | +0.01% (-0.01 to +0.09) | -0.00% | +3.6% |
| limited practice | 741 | 6.1% | -0.07 | 5.6% | +0.01% (-0.01 to +0.06) | +0.02% | +0.5% |
| rookie (years in league 0) | 2,572 | 13.4% | +0.06 | 10.8% | +0.00% (-0.01 to +0.04) | +0.00% | +2.6% |
| a teammate out at the other position group | 2,202 | 13.1% | +0.03 | 11.5% | +0.00% (-0.01 to +0.07) | -0.01% | +1.6% |
| nothing unusual (the luck-curve games) | 1,834 | 11.7% | +0.02 | 11.9% | +0.00% (-0.01 to +0.06) | -0.00% | -0.1% |
| expected lopsided, big favourite (spread <= -9.5) | 1,346 | 7.9% | +0.02 | 7.2% | +0.00% (-0.01 to +0.08) | +0.02% | +0.7% |
| last game's targets far below his average (half, average 3+) | 1,475 | 12.5% | +0.05 | 10.6% | +0.00% (-0.01 to +0.05) | +0.07% | +1.9% |
| new team since his last game | 310 | 1.7% | -0.03 | 1.2% | -0.00% (-0.00 to +0.10) | +0.02% | +0.5% |
| forecast targets: under 0.5 | 1,079 | 0.8% | +0.01 | 0.7% | -0.00% (-0.00 to +0.00) | -0.00% | +0.1% |
| forecast targets: 0.5 to 1.5 | 4,601 | 10.5% | -0.01 | 7.8% | -0.00% (-0.00 to +0.01) | -0.00% | +2.6% |
| age 30 or older | 1,866 | 10.7% | -0.06 | 11.1% | -0.01% (-0.01 to +0.03) | +0.00% | -0.4% |
| short rest (5 days or fewer) | 980 | 6.1% | +0.01 | 5.4% | -0.01% (-0.01 to +0.06) | -0.01% | +0.8% |
| snap share rising (+15 points vs his last 8) | 2,287 | 16.9% | +0.01 | 14.2% | -0.01% (-0.01 to +0.05) | -0.01% | +2.7% |
| tagged Questionable | 692 | 5.4% | +0.05 | 4.5% | -0.01% (-0.01 to +0.03) | -0.01% | +0.8% |

#### targets: known only after the game

| group | player-games | share of all squared error | average miss (actual - forecast) | luck by the curve | firm recoverable (90% interval) | firm, 2019-20 only | possible |
|---|---:|---:|---:|---:|---:|---:|---:|
| he got under half his expected snaps (injury, benching or blowout) | 2,623 | 10.1% | -1.19 | 7.8% | +8.07% (+7.28 to +8.91) | +8.18% | +2.3% |
| the team's targets came in 25% over forecast | 2,314 | 26.1% | +1.27 | 12.6% | +7.00% (+6.09 to +7.92) | +6.72% | +13.4% |
| the team's targets came in 25% under forecast | 2,586 | 12.0% | -1.00 | 13.9% | +4.60% (+3.95 to +5.32) | +4.12% | -1.9% |
| he got over 1.5x his expected snaps | 1,785 | 15.2% | +1.36 | 5.3% | +3.88% (+3.28 to +4.47) | +4.40% | +9.9% |
| his team won by 17 or more | 2,096 | 10.5% | -0.41 | 11.2% | +0.57% (+0.34 to +0.86) | +0.45% | -0.7% |
| a one-score game (margin 8 or less) | 8,716 | 55.1% | +0.11 | 47.7% | +0.39% (+0.19 to +0.64) | +0.31% | +7.5% |
| a shootout (both teams' points 55 or more) | 4,901 | 32.8% | +0.18 | 26.9% | +0.38% (+0.15 to +0.68) | +0.41% | +5.9% |
| his team lost by 17 or more | 2,027 | 12.9% | +0.14 | 11.0% | +0.01% (-0.01 to +0.10) | +0.02% | +1.9% |
| a low-scoring game (35 points or fewer) | 3,274 | 19.4% | -0.08 | 17.7% | +0.01% (-0.01 to +0.10) | +0.01% | +1.7% |

All player-games, targets: 16,562; luck by the curve 90.1%; firm +0.04% (-0.00 to +0.15); possible +9.9% (+7.3 to +12.4).

#### carries: known before kickoff

| group | player-games | share of all squared error | average miss (actual - forecast) | luck by the curve | firm recoverable (90% interval) | firm, 2019-20 only | possible |
|---|---:|---:|---:|---:|---:|---:|---:|
| weeks 1-3 | 3,114 | 19.8% | -0.12 | 16.0% | +0.36% (+0.05 to +0.89) | +0.06% | +3.8% |
| position RB | 4,925 | 98.1% | -0.11 | 79.5% | +0.20% (+0.02 to +0.56) | -0.02% | +18.6% |
| forecast carries: 5 or more | 2,644 | 80.1% | -0.23 | 69.2% | +0.19% (+0.00 to +0.56) | -0.04% | +11.0% |
| age 30 or older | 1,866 | 7.7% | -0.10 | 6.2% | +0.17% (+0.01 to +0.46) | +0.23% | +1.5% |
| a veteran with no earlier game in the file | 86 | 0.4% | -0.57 | 0.2% | +0.17% (+0.01 to +0.43) | +0.04% | +0.2% |
| a key teammate returns (missed last game) | 3,680 | 24.3% | -0.09 | 17.8% | +0.14% (-0.00 to +0.49) | +0.01% | +6.5% |
| new team since his last game | 310 | 2.5% | -0.21 | 1.4% | +0.13% (+0.00 to +0.49) | +0.31% | +1.2% |
| away | 8,282 | 51.9% | -0.02 | 41.2% | +0.11% (-0.00 to +0.47) | +0.01% | +10.7% |
| a teammate out at his position (key role) | 1,834 | 6.0% | +0.08 | 2.9% | +0.10% (+0.00 to +0.35) | +0.15% | +3.1% |
| last game's carries far below his average (half, average 3+) | 815 | 17.6% | -0.31 | 11.6% | +0.07% (-0.02 to +0.32) | -0.02% | +6.0% |
| nothing unusual (the luck-curve games) | 1,834 | 8.5% | -0.07 | 9.2% | +0.06% (-0.00 to +0.27) | -0.00% | -0.7% |
| he is back after missing last game only | 1,018 | 6.8% | +0.15 | 3.7% | +0.05% (-0.01 to +0.36) | +0.02% | +3.1% |
| expected lopsided, big underdog (spread >= 9.5) | 1,334 | 7.4% | -0.06 | 6.4% | +0.04% (-0.00 to +0.23) | +0.03% | +1.0% |
| high total line (>= 49) | 5,184 | 30.0% | -0.02 | 25.2% | +0.03% (-0.00 to +0.18) | -0.01% | +4.8% |
| a new starting quarterback (vs team's last game) | 1,942 | 13.7% | -0.02 | 9.5% | +0.03% (-0.01 to +0.18) | -0.01% | +4.2% |
| 1 to 4 earlier games (not a rookie) | 408 | 1.3% | -0.04 | 0.8% | +0.03% (-0.00 to +0.23) | +0.02% | +0.5% |
| long rest (11 days or more) | 1,150 | 8.2% | +0.01 | 5.7% | +0.02% (-0.01 to +0.15) | +0.02% | +2.5% |
| snap share rising (+15 points vs his last 8) | 2,287 | 16.2% | -0.03 | 13.6% | +0.02% (-0.01 to +0.15) | -0.00% | +2.6% |
| forecast carries: 1.5 to 3 | 582 | 5.4% | +0.18 | 3.1% | +0.01% (-0.01 to +0.09) | +0.05% | +2.4% |
| limited practice | 741 | 4.8% | +0.00 | 3.8% | +0.01% (-0.01 to +0.18) | -0.01% | +1.0% |
| snap share falling (-15 points vs his last 8) | 2,236 | 11.9% | -0.05 | 9.2% | +0.01% (-0.01 to +0.12) | -0.01% | +2.7% |
| weeks 15 and later | 3,088 | 20.3% | +0.04 | 15.0% | +0.00% (-0.01 to +0.09) | +0.04% | +5.3% |
| he is back after missing 3 or more straight | 361 | 2.7% | +0.16 | 1.2% | +0.00% (-0.01 to +0.25) | -0.00% | +1.5% |
| forecast carries: under 0.5 | 11,744 | 1.3% | +0.00 | 2.1% | +0.00% (-0.00 to +0.00) | +0.01% | -0.8% |
| forecast carries: 0.5 to 1.5 | 936 | 2.5% | +0.00 | 1.8% | +0.00% (-0.00 to +0.02) | -0.00% | +0.7% |
| position WR | 7,257 | 1.8% | +0.01 | 2.6% | +0.00% (-0.00 to +0.02) | +0.00% | -0.8% |
| a teammate out at the other position group | 2,202 | 18.7% | -0.05 | 15.7% | +0.00% (-0.01 to +0.11) | -0.01% | +2.9% |
| position TE | 4,380 | 0.1% | +0.00 | 0.1% | +0.00% (-0.00 to +0.00) | +0.00% | -0.1% |
| low total line (<= 40) | 1,280 | 9.6% | +0.07 | 6.4% | -0.00% (-0.01 to +0.12) | +0.04% | +3.1% |
| forecast carries: 3 to 5 | 656 | 10.6% | -0.08 | 6.1% | -0.00% (-0.02 to +0.10) | +0.02% | +4.5% |
| short rest (5 days or fewer) | 980 | 5.7% | -0.06 | 4.9% | -0.01% (-0.01 to +0.06) | -0.01% | +0.8% |
| tagged Questionable | 692 | 5.0% | +0.11 | 3.7% | -0.01% (-0.01 to +0.12) | -0.00% | +1.3% |
| expected lopsided, big favourite (spread <= -9.5) | 1,346 | 8.6% | +0.08 | 6.9% | -0.01% (-0.01 to +0.14) | +0.03% | +1.7% |
| rookie (years in league 0) | 2,572 | 19.6% | +0.05 | 13.3% | -0.01% (-0.01 to +0.11) | +0.06% | +6.2% |
| last game's carries far above his average (2x, at least 4) | 282 | 7.2% | +0.33 | 4.8% | -0.02% (-0.03 to +0.11) | -0.01% | +2.4% |

#### carries: known only after the game

| group | player-games | share of all squared error | average miss (actual - forecast) | luck by the curve | firm recoverable (90% interval) | firm, 2019-20 only | possible |
|---|---:|---:|---:|---:|---:|---:|---:|
| he got under half his expected snaps (injury, benching or blowout) | 2,623 | 16.3% | -0.99 | 8.6% | +14.56% (+13.02 to +16.16) | +14.14% | +7.7% |
| the team's carries came in 25% under forecast | 3,131 | 18.1% | -0.79 | 15.7% | +10.71% (+9.26 to +12.20) | +8.92% | +2.4% |
| he got over 1.5x his expected snaps | 1,785 | 28.1% | +1.42 | 8.0% | +9.63% (+7.82 to +11.69) | +10.70% | +20.1% |
| the team's carries came in 25% over forecast | 3,066 | 34.5% | +0.78 | 15.1% | +8.19% (+6.93 to +9.62) | +8.50% | +19.4% |
| his team lost by 17 or more | 2,027 | 11.5% | -0.46 | 10.1% | +3.17% (+2.35 to +4.16) | +2.47% | +1.4% |
| his team won by 17 or more | 2,096 | 16.1% | +0.41 | 10.5% | +0.65% (+0.32 to +1.10) | +0.58% | +5.6% |
| a shootout (both teams' points 55 or more) | 4,901 | 28.9% | -0.03 | 24.2% | +0.08% (-0.00 to +0.27) | -0.00% | +4.7% |
| a one-score game (margin 8 or less) | 8,716 | 49.3% | -0.05 | 43.2% | +0.01% (-0.01 to +0.13) | +0.04% | +6.1% |
| a low-scoring game (35 points or fewer) | 3,274 | 19.9% | -0.02 | 16.3% | -0.00% (-0.01 to +0.13) | +0.07% | +3.6% |

All player-games, carries: 16,562; luck by the curve 82.2%; firm +0.21% (+0.03 to +0.57); possible +17.8% (+13.7 to +21.6).

### Pre-kickoff rows that stand up (firm interval above 0 and the same sign on 2019-2020 alone)

| Rank | Row | Firm recoverable, 2018-20 (90%) | 2019-20 alone | Average miss | Reading |
|---|---|---|---|---|---|
| 1 | carries, age 30 or older (1,866) | +0.17% (+0.01 to +0.46) | +0.23% | -0.10 | forecast leans high for old backs |
| 2 | targets, tight ends (4,380) | +0.12% (+0.04 to +0.25) | +0.10% | +0.09 | forecast leans low for tight ends |
| 3 | carries, new team since his last game (310) | +0.13% (+0.00 to +0.49) | +0.31% | -0.21 | forecast leans high for a back on a new team |
| 4 | targets, back after missing last game only (1,018) | +0.09% (+0.02 to +0.21) | +0.19% | +0.16 | forecast leans low in the first game back |
| 5 | carries, a teammate out at his position (1,834) | +0.10% (+0.00 to +0.35) | +0.15% | +0.08 | leans low; the base's split of an absent back's carries is nearly right |

**Big in 2018 only (weights fit on one season), so not trusted:** carries in weeks 1-3 (+0.36%, 2019-20 +0.06%), carries by backs (+0.20%, 2019-20 -0.02%), carries with a forecast of 5 or more (+0.19%, -0.04%). **Looked like something and wasn't:** a key teammate returning, rookies, a new quarterback, lopsided lines, short or long rest, the Questionable tag, limited practice, home or away: firm at most +0.14% in either target, intervals touching 0 and nothing that held in 2019-20 (`misses_*.csv`).

All of these are 0.1-0.2% of one target's squared error. In the units of the pilot (a gain on targets and carries together), a try that fixed one of them completely would score very roughly +0.05 to +0.1%.

## Candidate directions for the next searches (up to eight, each tied to a row)

1. **Old backs' carries** (carries, age 30+; firm +0.17%, leans high by 0.10). Age decline of a back's share and a role's shelf life, beside the base.
2. **A back on a new team** (carries, new team; firm +0.13%, +0.31% in 2019-20; leans high by 0.2-0.3). A carry share doesn't travel (axiom 1's exception): start him from the new team's backfield instead of his old share. 310 games over three seasons: expect a wide interval.
3. **Tight ends' targets** (targets, TE; firm +0.12%; leans low). A tight-end-specific share or calibration, which the pie shares don't have.
4. **The first game back after one missed game** (targets, back after missing last game only; firm +0.09%, +0.19% in 2019-20; leans low; carries "possible" +3.1). A ramp: his usage that first week against his average.
5. **Who inherits when a back is out** (carries, a teammate out at his position; firm +0.10%, +0.15% in 2019-20; "possible" +3.1). The base re-splits proportionally; try the next man up, or a role (goal-line, passing downs) by who is left.
6. **A drop in role** (carries, last game far below his average; leans high by 0.31, "possible" +6.0, firm +0.07% only). Whether a sharp one-game drop is the start of a demotion that last-8 means are slow to see.
7. **Team volume** (the team's total came in 25% off the forecast in 38% of targets' and 53% of carries' squared error; hindsight ceiling 16.5% / 24.2%). Not forecastable as a group, but the base takes team totals as given. A direction that tests, at team level, whether anything known before kickoff (pace, the line, the quarterback, the opponent) predicts that surprise. The rows that would carry it (lopsided, high or low total, new quarterback) show nothing at the player level, so the odds are low.
8. **Early season** (carries and targets, weeks 1-3; carries firm +0.36% but only in 2018; targets "possible" +3.3). Offseason changes (a new coach, a depth chart, a free agent) as priors for the first weeks. Weak: nothing held in 2019-2020.

**Closed paths from this study:** the Questionable and practice tags, rest, a new quarterback, lopsided lines and total lines (beyond the 0.06-0.09% of a low or high total), rookies and returns after several games add nothing at group level; in-game snap shocks are not forecastable.

## What I couldn't do or am not sure of

- **2017 can't be scored** (no earlier shipped forecast), and **2018 rests on one training season**: some of its carry rows are probably the base's thin weights, not football.
- **The quarterback flag is read from the game** (see above).
- **The "firm" floor sees only one group-wide factor.** Misses that vary inside a group (C in the check) are mostly invisible to it, and I can't tell them from luck. The trees diagnostic is the other look, and it also found little.
- **The luck curve is built from 1,834 games** and treats everything the forecast misses in them as luck. It is a conservative estimate, so recoverable error is probably a bit larger than shown, but the made-up check shows it isn't a bound either way.
- **Overlap:** the same game sits in many rows; the intervals resample weeks, not players, so a few players could carry a row.
- Nothing about 80% ranges (the scorer scores the mean on squared error).
