# H356: do the tackles in front make the linebacker?

Rules written 2026-12-25, after the CEO's 40% and before the test. Claude: 35%, middle +4% (80% -4 to +12).

- **Linebackers:** off-ball ones (listed inside or middle), 200+ run snaps in the season, 2017-2024.
- **The tackle in front:** among his team's defensive tackles and nose tackles with 150+ run snaps this season, the one with the best run-only value **from the season before** (WAR's run value, 200+ run snaps that season). No such tackle, no row.
- **A stop:** he is credited with a tackle (or a share of one) on a run that failed: under 40% of the yards to go on first down, half on second, all of it on third and fourth.
- **The comparison:** the same linebacker, the same season, with that tackle on the field against off it, 50+ run snaps each way. Down, distance and field position are taken out first.
- **The number that decides:** how many more stops a run snap he makes with the tackle on, as a percent of his rate without him. Range 90%, resampling team-seasons.
- **Held:** the range is above zero. **Failed:** it is all under +10%, too small to be "a significant portion". Above zero and all under +10%: held, small. **Unclear:** anything else.
- **Can the test see it?** Made-up stops on the real snaps, with no lift and with +10%.
- **Beside it, deciding nothing:** the same game only; tackles in the top third only; the tackle picked by tackles for loss instead; the team's other regular tackle; all tackles, not only stops; tackles for loss; next to how often runs fail for the whole team.
- **Looks:** Bolton with and without Chris Jones; Nakobe Dean's 2024 with and without Jalen Carter.

Seen before the test: Chris Jones ranks 4th to 39th on a run-only rating in 2016-2023 (told to the CEO before their 40%).

**The CEO's counterexamples** (2026-12-25): "Nakobe Dean (Las Vegas Raiders) and Arvell Reese (New York Giants) are the clearest 2026 counterexamples to Nick Bolton—high-impact linebackers who generate unassisted tackles and backfield disruption behind porous defensive fronts." Our tests stop at 2024, so Reese can't be looked at, and Dean only in Philadelphia.

## Result (2026-12-25, after the rules above were committed)
**Held, small** (closed 2026-12-25). With his team's best run-defending tackle on the field, a linebacker makes 3.6% more stops a run snap (90% +0.4% to +7.1%). That is 8.8 stops per 100 runs instead of 8.5. 353 linebacker-seasons.

| Beside it | Lift |
|---|---|
| **Stops, best tackle on (decides)** | **+3.6% (+0.4 to +7.1)** |
| Same game only | +6.5% (+0.6 to +12.7) |
| Only tackles in the top third | +8.2% (+2.4 to +14.2) |
| Tackle picked by tackles for loss | +5.5% (+1.9 to +9.1) |
| **The team's other regular tackle** | **+6.2% (+2.9 to +9.6)** |
| All tackles, not only stops | -1.0% (-3.1 to +1.2) |
| Tackles for loss | +1.5% (-8.4 to +12.4) |
| How often runs fail for the whole team | +5.5% (+4.0 to +7.0) |

- **It isn't clearly about having a *good* tackle.** An ordinary regular tackle comes with as much lift. Tackles are on the field more in run-stopping lineups, and those help everyone. The box count wasn't held fixed.
- **The linebacker isn't singled out.** The whole defense stops more runs with the tackle on, by about as much.
- **It is too small to be "a significant portion".** The range tops out at 7%.
- **Bolton:** 10.3 stops per 100 runs with Chris Jones (783 runs), 10.6 without (433), 2021-2024. No sign that Jones makes him. Raw counts, situations not held.
- **Dean, 2024:** 11.8 with Jalen Carter (280 runs), 13.0 without (54). Too few to read.
- **The test can see it:** a made-up 10% lift was called "held" 40 times of 40; no lift, "failed" 38 of 40.
- Rebuilt in separate code: +3.6% (+0.2 to +6.9), same 353. Code: [`h356.py`](h356.py).
