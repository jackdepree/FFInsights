# 0118: the quarterback's seat and WAR on VOE 3 are saved as candidates

2026-12-26, for the CEO's "put the quarterback expert into wars weekly forecast and rebuild war". Rules: `projects/war/QB_SEAT_RULES.md`; results: `projects/war/QB_SEAT.md`. Vetoable calls:

1. **The expected starter** is last game's starter unless ruled Out or Doubtful or off the roster; in the first game and when he is out, the lowest depth-chart quarterback (`pcf.experts.qb_starts.expected_starters`). As of Saturday noon, Thursday noon for Thursday games.
2. **His value** is the game's own `qb-talent` row when he is the listed starter, else his latest earlier row, else 0 (a replacement).
3. **One column in the shipped regression,** 0 on defense (`pcf.experts.war.seat`), with WAR's own quarterback left in its lineup column.
4. **Not wired into `war.run`.** The default run still writes today's model. The candidates are war versions 2 (seat), 3 (VOE 3) and 4 (both) in `war.history_runs`; nothing reads them. Switching is the CEO's.
5. **"Forecasts worse"** for the correction meant a 90% interval wholly below zero. VOE 3 meets it at -0.005%; the recommendation is still to switch, since it fixes what the number measures.
6. **`qb-talent`'s next-season number stays off the board:** not shown, and a tie keeps the simpler side.
