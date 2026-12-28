# 0150: VOE leaves WAR's weekly forecast (version 8, a candidate)

2026-12-28. The CEO wants VOE and WAR "distinct, but both aimed at the same thing" and leaned towards dropping VOE from WAR, leaving the call to the strategy chat, which dropped it, put nothing in its place (the small stand-in failed, I1598) and accepted the cost. Rules and odds: [`war/V8_RULES.md`](../../projects/war/V8_RULES.md). Numbers: [`war/RESULTS.md`](../../projects/war/RESULTS.md).

**Version 7 stays in use.** Version 8 is built and run (`87e1a3b2d8f4459b8435c795aff3d400`) but not switched in: on 2018-19, before the test seasons, the defense forecast is clearly worse, which the charter's W14 says blocks shipping until fixed or the CEO gives the go.

1. **The forecast's base is last value and season to date** (`run.BASE`). `Pv` leaves `units.parquet`; the run no longer builds VOE's lineup projection.
2. **VOE stays on the board as a comparison column,** never an input. A test reads `run.py` and fails if VOE reaches anything else.
3. **The column counts this season's plays** (`ratings.season_chances`). VOE's saved `chances` on offense are three-season totals. VOE's code is unchanged.
4. **Flags are computed once, after the pass split,** on the final `war_season` (`board.flags`, called by `split.final_board`). `run.py` computes none, so the run's `board.parquet` has no flag columns.
5. **A gap of exactly 40 percentile points is flagged:** it is rounded first (in floats it came to 0.39999999999999997). One player on the 2024 board.
6. **The two VOE comparisons in `downstream.py`** needed `Pv` and are removed.
7. **The board is `build/board_2024_v5.csv`;** version 7's `board_2024_v4.csv` is untouched.
