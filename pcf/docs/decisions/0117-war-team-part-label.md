# 0117: the team's part is a label beside WAR's board, not an adjustment

2026-12-26. `pcf.experts.war.team_part` writes `board_2024_v2.csv` (version 1's board plus the team share of the stat nearest what WAR rates at that position) and `team_part_2024.csv` (every measured share). No value changes, no share is multiplied into a value, and `board_2024.csv` is left as it is. A WAR rerun doesn't refresh version 2; run `python -m pcf.experts.war.team_part` after it.
