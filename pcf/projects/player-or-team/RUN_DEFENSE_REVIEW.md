# Run defense, reviewed: the VOE and WAR sessions

2026-12-25, the strategy chat. Rules: [`RUN_DEFENSE.md`](RUN_DEFENSE.md). The work is on `claude/voe-run-defense-ef8ee0` (33fcc91a) and `claude/war-run-value-f1757b` (cda271ea), neither merged. My separate rebuild: [`run_defense_rebuild.py`](run_defense_rebuild.py).

## In short
- **The mistake is fixed on a branch.** VOE's run defense counts run plays only.
- **None of the four ideas held.** Stops, presence, pass rush and WAR's run-only rating all failed to beat plain tackles for loss on runs.
- **The tests are weak.** They miss effects planted on purpose, so this says "not shown", not "wrong".
- **The CEO's idea does pick out Reader.** Ratings built on what happens while he's on the field put him high; tackles for loss put him low. One player isn't evidence.

## The four ideas
| Idea | Result (2019-2024) | Rebuilt | Verdict |
|---|---|---|---|
| I1237: V3 beats the published +6.14% | -2.60 (-5.43 to +0.42) | -2.60 | Failed |
| I1238: V4 (stops and presence) beats V1 on next season's run defense | -1.07 (-4.48 to +3.00) | -1.24 (-5.11 to +2.75) | Failed |
| I1239: WAR's run value beats V1 on the same test | -6.66 (-21.51 to +7.02) | -7.10 (-18.24 to +3.55) | Failed |
| I1240: a run value lowers WAR's weekly error | -0.03% (-0.22 to +0.16) | -0.03%, from the session's values | Failed |

I1239's size comes mostly from one season: 2019's forecast had only 64 team-seasons to learn from. From 2020 on it's -0.94 (-8.16 to +6.17), a tie.

## What the fixed value is worth
| | Published (V0) | Fixed (V1) |
|---|---|---|
| VOE's defense test | +6.14% (+2.27 to +10.19) | +4.56% (+1.15 to +7.96) |
| Next season's run defense | +4.90% (+2.22 to +7.30) | +2.90% (-0.26 to +5.33) |
| Repeats next season | 0.54 | 0.27 |

**The faulty value forecasts better.** Sacks do say something about next year's run defense. But a number called "run defense" shouldn't be half sacks, and the version that added pass rush openly (V3) didn't win either. V1 is right, not better.

## Player looks (percentile in his position group; they pick nothing)
| | Tackles for loss on runs (V1) | With him on the field (V4) | WAR's run value |
|---|---|---|---|
| Reader, 7 seasons | 7 to 44 | 45 to 99 | 62 to 99 |
| Bolton, 3 seasons | 87 to 100 | 80 to 99 | 46 to 70 |
| Quinnen Williams, 5 seasons | 55 to 88 | 19 to 99 | 48 to 97 |

- Williams is high in 2020-2021 and average by 2023-2024 on WAR's run value. It doesn't call him poor.
- **Chris Jones** (mine only, WAR's method): 4th to 39th in 2016-2023, 68th in 2024. Seen while H356 was open, so it's noted there.
- WAR's value uses three seasons at a time, so neighbouring years aren't separate evidence.

## A second, small mistake
VOE's roster sum counts a team's snaps by play number, and play numbers repeat across games (`rct.roster_sum`; also `voe/run.py` and `n9.py`). It counts a median 912 snaps instead of 1,023. **It barely matters:** defense +6.14% to +6.21%, offense +11.85% to +11.94%. Fix it in the same version.

## Checked
- V1, V2, V4 and WAR's run value were rebuilt in my own code. Player values agree with the sessions' at 0.98 to 0.997.
- The sessions' methods were committed before their results. Their tests pass (19 and 5).
- **Not rebuilt:** V3's values and the causal check (a regular misses a game: +1.56, -0.22 to +3.18, can't say). I1240 and the V3 test were rerun from the sessions' saved values.

## The CEO's decision
2026-12-25: "I approve the fix for voe run defense." The VOE branch is merged into `pcf/retro-15` (8f0bc010). The code now makes V1 by default. **The published table is still the old one** until VOE is run again, and WAR still reads VOE's first table. Nothing from the WAR branch goes into WAR.
