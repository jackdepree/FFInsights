# Version 1's sacks against the CEO's times

2026-12-29, by the strategy chat, after version 1 was frozen (`65256eeb`). A look, with no odds written first. The CEO's times were never used in tuning.

| Seconds from the snap | Mean | 10th to 90th percentile | Under 2.5 s | 4 s or more |
|---|---|---|---|---|
| **The CEO's eye,** 46 sacks by the 2024 Commanders | 3.41 (80%: 3.22 to 3.61) | 2.4 to 4.7 | 13% | 15% |
| **Version 1,** finer step, same mix of rushers | 2.93 (30 kept settings: 2.82 to 3.10) | 2.0 to 3.8 | 20% | 8% |
| 73 sacks with a charted time, 2023-2024 | 3.30 | 2.1 to 5.5 | | |

- **Version 1's sacks come about half a second too early,** and none of its 30 settings reaches the CEO's range. It fits the other complaint: blocked rushers push linemen back too fast.
- **More rushers got home sooner in real life:** 3.6 s with four (23 sacks), 3.4 with five (16), 3.0 with six (5).

Left out: the 0.56 s time (unsure) and a direct snap to a running back. **Limits:** one defense, one pair of eyes, first hands against version 1's arm's reach. The charted times helped set version 1's hold clock and lean on unusual sacks, so they are not a fair test of it.

Run: `python compare_v1.py <play lab explore folder>` with `PCF_DATA_DIR` set (about 6 minutes, four workers).
