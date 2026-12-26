# 0130: WAR's weekly forecast knows the opponent (version 6)

2026-12-26. The CEO: "Yes have the opponent and opposing qb built into war's forecast." Report: [`war/opponent/REPORT.md`](../../projects/war/opponent/REPORT.md).

1. **A last step, per side:** actual on the unit's version 5 forecast plus the opposing unit's, fitted on earlier seasons' saved forecasts; a defense adds the opposing quarterback's `qb` value.
2. **Thin seasons:** opponent from 2019, quarterback from 2020. The quarterback's rule was set after seeing 2019.
3. **Ranges** come from the step's training misses on that side, as version 5's come from its training fit.
4. **A unit-game with no opponent forecast keeps the unit's own** and its own ranges.
5. **`own*` columns** keep the unit alone. Readers pairing units read them.
6. **Built on both sides as asked,** though on offense it ties version 5 over 2021-2024. Keeping the offense on version 5 is open for the CEO.
