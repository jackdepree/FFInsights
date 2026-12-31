# 0150: VOE leaves WAR's weekly forecast (version 8, a candidate)

2026-12-28. The CEO wants VOE and WAR "distinct, but both aimed at the same thing" and leaned towards dropping VOE from WAR, leaving the call to the strategy chat, which dropped it, put nothing in its place (the small stand-in failed, I1598) and accepted the cost. Rules and odds: [`war/V8_RULES.md`](../../projects/war/V8_RULES.md). Numbers: [`war/RESULTS.md`](../../projects/war/RESULTS.md).

**Version 7 stays in use.** Version 8 is built and run (`87e1a3b2d8f4459b8435c795aff3d400`) but not switched in: on 2018-19, before the test seasons, the defense forecast is clearly worse, which the charter's W14 says blocks shipping until fixed or the CEO gives the go.

1. **One setting holds VOE's place in the forecast,** `run.VOE_IN_FORECAST`. True (the default) is version 7; False is version 8, with last value and season to date as the base and no `Pv`. Added after the first build so the board fixes don't wait for the switch.
2. **With the setting off, VOE is only the board's comparison column.** A test reads `run.py` and fails if VOE reaches the forecast outside the setting.
3. **The column counts this season's plays** (`ratings.season_chances`). VOE's saved `chances` on offense are three-season totals. VOE's code is unchanged.
4. **Flags are computed once, after the pass split,** on the final `war_season` (`board.flags`, called by `split.final_board`). `run.py` computes none, so the run's `board.parquet` has no flag columns.
5. **A gap of exactly 40 percentile points is flagged:** it is rounded first (in floats it came to 0.39999999999999997). One player on the 2024 board.
6. **`downstream.py` runs its two VOE comparisons only where the run has `Pv`.**
7. **The board is `build/board_2024_v5.csv`, the same under 7 and 8** (the setting moves no player value). `board_2024_v4.csv`, as version 7 first shipped, is untouched.

One repair was tried and failed (I1640, F1638): holding the opponent step's weight back on few seasons closes 2018-19 but leaves 2020-24 0.91% worse than version 7. Nothing in the package changed for it.
