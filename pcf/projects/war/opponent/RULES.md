# Should WAR's weekly forecast know the opponent? Rules, before any result (2026-12-26)

Ideas I1275, I1276 and I1278, from the autopilot's study of WAR's 2018-2020 misses. Odds as written there: 85% (+3%), 65% (+0.8%), 30% (+0.3%).

- **Forecast:** WAR version 5's saved weekly numbers (run d846b05c), each side's EPA a play. Scored on **2021-2024**; the weights learn from every earlier season since 2018.
- **I1275:** the forecast plus the opposing unit's own saved forecast, against the forecast alone with the same refit. Both sides together decide.
- **I1276 (defense only):** adds the opposing quarterback's seat value, against I1275's version.
- **I1278:** adds the league's average miss in this season's earlier weeks, by side, against I1275's version. Both sides decide.
- **Held:** the 90% interval (weeks resampled) is above zero, and it beats 19 of 19 copies with the added column shuffled among the games of the same season.
- **Planted check first:** an effect the size of the written middle, put on a shuffled copy; the interval must clear zero 60% of the time, or the answer isn't opened.
- **Not claimed:** this is a better forecast of a game. It changes no player's WAR. Known before: F320 and H248 (adjusting a player's season for opponents adds nothing).
