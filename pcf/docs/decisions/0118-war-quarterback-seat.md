# 0118: the quarterback's seat and WAR on VOE 3 (switched in 2026-12-26)

2026-12-26, for the CEO's "put the quarterback expert into wars weekly forecast and rebuild war". Rules: `projects/war/QB_SEAT_RULES.md`; results: `projects/war/QB_SEAT.md`. Vetoable calls:

1. **The expected starter** is last game's starter unless ruled Out or Doubtful or off the roster; in the first game and when he is out, the lowest depth-chart quarterback (`pcf.experts.qb_starts.expected_starters`). As of Saturday noon, Thursday noon for Thursday games.
2. **His value** is the game's own `qb-talent` row when he is the listed starter, else his latest earlier row, else 0 (a replacement).
3. **One column in the shipped regression,** 0 on defense (`pcf.experts.war.seat`), with WAR's own quarterback left in its lineup column.
4. **Not wired into `war.run` at first (replaced by the switch below).** The default run still writes today's model. The candidates are war versions 2 (seat), 3 (VOE 3) and 4 (both) in `war.history_runs`; nothing reads them. Switching is the CEO's.
5. **"Forecasts worse"** for the correction meant a 90% interval wholly below zero. VOE 3 meets it at -0.005%; the recommendation is still to switch, since it fixes what the number measures.
6. **`qb-talent`'s next-season number stays off the board:** the test can't see a gain under about 15% (W74), and a tie keeps the simpler side.

## The switch (2026-12-26)

The CEO, relayed by the strategy chat: "Merge war work, and make the two switches".

- **`war.run` adds the seat as rung 6**, under the same test as the other columns (partial r above zero and no reversal in 2017-19). It passes. `war/data.py` pins `voe/job_values` 3. The run is war version 5 (`d846b05cdf274a33af1d2236ceb404b1`); its weekly forecast matches candidate 4 to 2e-15.
- **The 2024 board is a new file**, `projects/war/build/board_2024_v3.csv`. `board_2024.csv` and `board_2024_v2.csv` stay as they were. The build's reports and side tables are the new run's.
- **`new_ideas/common.py` reads `job_values` 3**, so its no-later-plays test checks today's code. Its committed results were made on 2.
- **`voe/next_range.py` still reads version 1.** WAR's switch doesn't cover it.
- **Readers of saved WAR runs stay on version 1.**
- **For the CEO before the merge:** the seat does worse on 2018-19 ([`QB_SEAT.md`](../../projects/war/QB_SEAT.md)). W14 blocks shipping until that's fixed or they give the go.
