# 0130: WAR's weekly forecast knows a defense's opponent (version 6)

2026-12-26. The CEO: "Yes have the opponent and opposing qb built into war's forecast", then "Yes war version 6 should be changed" (defenses only). Report: [`war/opponent/REPORT.md`](../../projects/war/opponent/REPORT.md).

1. **A last step, defenses only:** actual on the defense's version 5 forecast, the opposing offense's and the opposing quarterback's `qb` value, fitted on earlier seasons' saved forecasts.
2. **Offenses keep version 5.** Built first on both sides, the step removed -0.12% (-1.41 to +1.13) of the offense's squared error over 2021-2024 (2019 -0.76, 2020 +6.88, 2021 -3.14, 2022 +0.78, 2023 +0.12, 2024 +2.07). A tie goes to the simpler model. Against it: 2020 and 2024 were above zero. The call was made on the test seasons' results.
3. **Thin seasons:** opponent from 2019, quarterback from 2020. The quarterback's rule was set after seeing 2019.
4. **Ranges** of a defense come from the step's training misses, as version 5's come from its training fit.
5. **A defense with no opponent forecast keeps its own** and its own ranges.
6. **`own*` columns** keep each unit alone; on an offense they equal `mean`. Readers pairing units read them.
