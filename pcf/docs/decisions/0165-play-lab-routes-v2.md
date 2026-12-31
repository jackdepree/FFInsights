# 0165: play lab, receiver against coverage, version 2

**Date:** 2026-12-30 · **Decided by:** Claude (technical calls, open to the CEO's veto) · **Applies to:** `projects/play-lab/routes` · Rules: `RULES_V2.md`, results: `RESULTS_V2.md`

1. **Breakup is a fitting target:** an incomplete pass with a defender credited who is not a defensive lineman. Passes a lineman touched are dropped, since the lab has no line.
2. **Eras are not pooled.** 2021-2022 and 2023-2024 name outs and crossers differently and chart coverage differently. Fit on 2023-2024; 2021-2022 hitch, slant and go are a held-back check.
3. **One switch a step** (`attach`, `wait`, `hole`); with none, version 1 replays exactly (tested).
4. **Route pace** on slant, go and quick out is set from real air yards at the real throw time, because a sprinting receiver lands far past real catch points. Air yards are therefore not evidence.
5. **A free linebacker** is present on the share of man throws that are Cover 1 with four or fewer rushers.
6. **Fixed after measuring:** the man defender's target spot was inside the receiver's body; moved just outside it.
7. **One search** of version 1's six knobs, smaller than version 1's (900 settings) to avoid heavy runs before the speed-up.
8. **Zone not built and nothing held back opened,** because man coverage fits no setting.

## Version 2.1 (same day; results `RESULTS_V21.md`)
9. **Three more switches** (`sit`, `stay`, `face`); versions 1 and 2 replay exactly without them (tested). `stay` was reworded once, before its second code.
10. **Thrown plays:** of two looks at a route, the more open at release. The verdict is read on these; every-play figures are shown beside them.
11. **Stop on man coverage.** Neither bar set before was met (4.48 bars against 4.4; slant minus quick out breakups +0.9 against +3). No third round, no zone.

## Round three (same day, stop lifted by the strategy chat; results `RESULTS_V3.md`)
12. **Four switches** (`spot`, `turn`, `lane`, `settle`) and three more searched knobs. 2.1 replays exactly without them.
13. **Balls batted at the line** are played at the real 1.1% and left out of the lab's rates, as the real targets leave them out.
14. **The cut starts early** so that a route ends at its drawn depth (fixed after measuring, before the search).
15. **Kept settings:** within 0.75 error bars of the best, at most 30. Five qualified.
16. **Stop.** 5.26 bars against 3, slant minus quick out breakups +1.8 against +5. No page, no zone here.

## Version 4: five against seven (same day, `RULES_V4.md`, `RESULTS_V4.md`)
17. **One-on-one tuning is left;** version 4 is a new file, `full.py`, with five receivers and seven coverage defenders.
18. **Held out:** 2023-2024 post and corner, all of 2021-2022, NGS separation. Fitted and judged: eight routes, man and zone, 2023-2024.
19. **The quarterback's clock is drawn from real throw times;** he takes the first open read, else the most open. No throw past 40 yd.
20. **Knobs stay at hand defaults and no search** until the rules look right. Bar missed: 12 of 16 catch rates off.

## Version 4.1 (same day, `RULES_V41.md`, `RESULTS_V41.md`)
21. **Four switches** (`top`, `end`, `miss`, `lean`); all off replays version 4. All four stay on, not the best-scoring subset.
22. **Pass error fitted to untouched incompletions only:** 0.63 + 0.092 x depth yd. The 40-yard rule is removed.
23. **No search yet:** the quarterback's deep throwing and the never-fired throwaway come first.

## Version 4.2 (same day, `RULES_V42.md`, `RESULTS_V42.md`)
24. **The quarterback reads one man at a time;** room needed = 2 yd + 0.050 x depth, fitted to the 2021-2024 depth mix (all targeted passes but screens). Depth is fitted, not a check.
25. **Only stopping routes work back** (`sit`). Kept though slightly worse on catch rates, as written in advance.
26. **No search.** Three of four bars missed on a fresh seed; reported as is.

## Version 4.3 (2026-12-30, `RULES_V43.md`, `RESULTS_V43.md`)
27. **Three movement switches** (`mirror`, `rally`, `cut`) are on: the back's man follows him, defenders run at the ball, a hard cut costs speed.
28. **The path test is off** after two tries that did not move the route mix. The page uses `pick`: 4.2's room test, no throw before the break, and a comparison between open men.
29. **"Far more open" (5 yd) is a placeholder for the CEO's call.** It sends the back far more balls than real; not tuned.
