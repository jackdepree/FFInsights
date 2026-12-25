# VOE run defense, corrected: what the versions showed

2026-12-25, the VOE run-defense session. Rules: [`RUN_DEFENSE.md`](../../player-or-team/RUN_DEFENSE.md). Choices settled first: [`METHOD.md`](METHOD.md) (nothing in it was changed after a result). Code: [`versions.py`](versions.py), [`evaluate.py`](evaluate.py). Nothing published was changed.

## In plain words
- **The mistake is fixed.** Run defense now counts tackles for loss on runs only. Sacks no longer count.
- **Propose V1, the plain fix.** None of the fancier versions (stops, pass rush, presence) beat it.
- **The fix costs the headline number.** VOE's defense test falls from +6.14% to +4.56% (difference -1.58, -3.52 to +0.08). The published figure was leaning on sacks counted twice.
- **The new run value is weak.** It repeats 0.27 from one season to the next, and on its own it isn't clearly better than last season's run rate at forecasting a defense's runs (+2.90, -0.26 to +5.33).
- **The tests are blunt.** They missed an effect we planted on purpose. "Didn't beat V1" means "not seen", not "not there".
- **Reader still grades low and Bolton high** under V1. V4 (presence) is kinder to Reader, but it didn't earn its place.

**How to read the numbers.** Each test forecasts a defense's next season from its own last-season rate, then adds the players it actually used times their values. The gain is the share of squared forecast error removed, in percent. Ranges are 90%, resampling teams. Main window 2019-2024; 2017-2018 is the check.

## The versions
| | Credit | Published test, 2019-24 | Run yardstick, 2019-24 | Run yardstick, 2017-18 | Repeats | With pass rush |
|---|---|---|---|---|---|---|
| V0 | As published (can't ship) | +6.14 (+2.27 to +10.19) | +4.90 (+2.22 to +7.30) | -7.50 | 0.54 | 0.70 |
| **V1** | Tackles for loss on runs | +4.56 (+1.15 to +7.96) | +2.90 (-0.26 to +5.33) | -4.23 | 0.27 | 0.25 |
| V2 | V1 + stops | +4.06 (+1.01 to +7.24) | +1.56 (-0.61 to +3.72) | -2.53 | 0.54 | -0.04 |
| V3 | V1; stops for DBs; pass rush for the front | +3.54 (-0.32 to +7.01) | +2.85 (+0.14 to +5.24) | -1.65 | 0.63 | 0.34 |
| V4 | V2 + presence | +3.42 (+0.49 to +6.53) | +1.83 (-0.55 to +4.24) | -1.31 | 0.40 | -0.02 |

The published test uses the pass-rush column beside run defense; pass rush alone scores +3.89. The run yardstick uses the run-defense column alone, on success over expected.

## The two decisions
| Decision | 2019-2024 | 2017-2018 | Verdict |
|---|---|---|---|
| **1.** V3 against V0, published test (I1237) | **-2.60 (-5.43 to +0.42)** | -1.34 (-5.99 to +3.70) | Fails |
| **2.** V4 against V1, run yardstick (I1238) | **-1.07 (-4.48 to +3.00)** | +2.91 (-7.06 to +10.84) | Fails |

Also against V1 on the run yardstick: V2 -1.34 (-4.25 to +1.77), V3 -0.05 (-2.79 to +3.16). No version clears zero, so the rules give **V1**.

Claude's odds before: I1237 20%, middle -0.5 (80% -3 to +2); I1238 35%, middle +1 (80% -1.5 to +4). Both failed, both inside the range.

## Published baselines
Offense +11.85% (+4.89 to +18.74) and defense +6.14% (+2.27 to +10.19) came back exactly. V0 rebuilds the published run-defense values with zero gap (9,006 player-seasons).

## The bug elsewhere
- Share of credit from the wrong play type: **run defense 51.9%, pass rush 0%, coverage 0%.** Only run defense had it.
- `run.py`'s I461 block had the same credit and is fixed. Its published report line was made with the old credit and wasn't rerun.
- **Runs** here are 122,448 plays (2016-2024): 7,729 scrambles (6.3%), 3 kneels. QB sneaks aren't flagged in the data (19 descriptions say "sneak").

## Second measure and sensitivities
- **EPA a run, 2019-24:** V0 +4.87, V1 +0.67, V2 +0.71, V3 +0.72, V4 -0.51. No version beats V1. V4 is worse than V2: -1.22 (-2.20 to -0.10).
- **Run yardstick with the pass-rush column too, or with shares of run plays:** same conclusion; nothing beats V1.
- **V2 without tackle-with-assist:** +1.25 (-1.84 to +4.24), slightly lower than V2.
- **V3 as separate team columns, published test:** +3.26, and below V0 by -2.88 (-5.12 to -0.90).
- **Shuffled values** (20 draws each) gain -1.00 to -0.69 on average: no hidden leak.

## Planted effects: how much to trust the failures
- **In the plays.** 20% of linemen and linebackers turned some successful runs into failures while on the field, with no tackle credit.
  - At a 5% chance per successful run (about 2 points of success): presence saw it faintly (planted players higher by +0.68 points). V4 over V1 was +0.29, above zero in 0 of 5 draws.
  - At 10% (about 4 points): presence higher by +1.67; V4 over V1 +1.77 (0 of 5 clear); V4 over V2 +1.75 (2 of 5).
  - So presence points the right way and recovers about a third of the size, but the team test can't confirm an effect this big.
- **In the team result.** A V3-only effect worth 2% of the variance moved V3 over V0 from -2.60 to +1.00 (-3.30 to +5.65); 5% moved it to +4.50 (-0.95 to +10.14). Neither clears zero.

## Repeats, movers, pass rush, positions
300+ run snaps, adjacent seasons. Correlations.

| | Repeats all / DL / LB / DB | Stayers | Movers (119) | With pass rush, DL / LB / DB |
|---|---|---|---|---|
| V0 | .54 / .56 / .55 / .45 | .55 | .43 | .77 / .71 / .56 |
| V1 | .27 / .26 / .22 / .32 | .27 | .24 | .31 / .22 / .33 |
| V2 | .54 / .47 / .43 / .63 | .55 | .50 | -.08 / -.20 / .49 |
| V3 | .63 / .63 / .64 / .63 | .65 | .51 | .72 / .79 / .49 |
| V4 | .40 / .44 / .35 / .30 | .39 | .46 | -.12 / -.13 / .37 |

Linemen have too few movers (9) to read. V3's front value repeats because it is mostly pass rush. V2 repeats well for defensive backs but that didn't forecast team runs better. On raw rates, V0 and V1 match [`IDEAS_REVIEW.md`](../../player-or-team/IDEAS_REVIEW.md) (0.55 and 0.27).

## Reader, Bolton and Williams (a look; it picks nothing)
Percentile within position group, 200+ run snaps.

| Reader (DL) | 2016 | 2017 | 2018 | 2019 | 2021 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| V0 | 18 | 16 | 28 | 56 | 24 | 19 | 43 |
| V1 | 31 | 7 | 32 | 44 | 23 | 26 | 37 |
| V2 | 59 | 65 | 24 | 97 | 69 | 59 | 61 |
| V3 | 31 | 42 | 12 | 62 | 18 | 28 | 39 |
| V4 | 75 | 65 | 45 | 99 | 70 | 51 | 85 |

| Bolton (LB) | 2021 | 2022 | 2024 |
|---|---|---|---|
| V0 | 86 | 57 | 80 |
| V1 | 100 | 88 | 87 |
| V2 | 100 | 84 | 77 |
| V3 | 78 | 65 | 72 |
| V4 | 99 | 80 | 97 |

Quinnen Williams was added after the results: the CEO named him as Reader's opposite (tackles for loss, but poor against the run).

| Williams (DL) | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| V0 | 96 | 72 | 88 | 73 | 58 |
| V1 | 88 | 67 | 55 | 88 | 70 |
| V2 | 99 | 80 | 64 | 98 | 19 |
| V3 | 86 | 77 | 94 | 85 | 85 |
| V4 | 99 | 58 | 29 | 97 | 19 |

His tackles for loss on runs are above the middle every season (V1, 55th to 88th). He reads poor against the run only in 2022 under V4 (29th) and in 2024 under V2 and V4 (19th). So these measures mostly don't show the weakness.

**2024 top 10 under V1 (also the proposal), 200+ run snaps.**
- **DL (of 111):** Rousseau, Crosby, Campbell, Garrett, Grover Stewart, Madubuike, Leonard Williams, Zach Allen, McGuire, Jalen Carter.
- **LB (of 94):** Diaby, T.J. Watt, Burns, Al-Shaair, Baun, Quincy Williams, Devin Bush, Verse, Strnad, Fowler.

The position data files many edge rushers as linebackers.

## The case against proposing V1
- **V0 forecasts runs better than V1 in 2019-24**, clearly on EPA (+4.20, +2.80 to +5.64), though not clearly on success (+2.00, -0.22 to +4.30). It flips on 2017-18 (not clearly). Sacks seem to carry something about a front's run defense. V0 is wrong as a description (it counts pass plays as runs), but the information may deserve a clearly named home. V3 was one attempt and didn't get it.
- **V1 adds little.** Over pass rush alone it adds +0.67 (-1.94 to +2.88) on the published test.
- **Every version is below zero on the run yardstick in 2017-18**, with very wide ranges (64 team-seasons). The run yardstick as a whole is shaky.
- **V3's 2017 and 2018 weights** rest on 37 and 66 player pairs, and 2016 is V1.

## What wasn't checked
- No film, and no who-blocked-whom. Linemen who play together can't be split by presence.
- Whether tackles for loss follow the scheme or the player (H355), by instruction.
- Anything about WAR, which the other session owns.
- The 2025 season, which stays sealed.
- The saved outputs and next-season ranges weren't rebuilt.

## Before merging
The fix is now the code's default. **The next rerun of `voe.run` or `next_range` would publish V1**, and the saved run-defense values would change. So the merge is effectively the CEO's yes to V1. `run_d_all_plays=True` rebuilds the old values.

Version values for all seasons are in `data/interim/voe_run_defense/values.parquet`, with the full printed results beside it.
