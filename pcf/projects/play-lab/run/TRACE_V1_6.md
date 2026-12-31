# Why zone cutbacks went from 38% to 2% (traced 2026-12-30, before the v1.6 rules; no gate run)

500 inside-zone plays per line, same luck (seed 8206). "Cut" = crossed the line more than 1.5 yd to the back side.

**Old settings from version 1.4, put back one at a time into 1.5** (check: all old on seed 8205 gives 37%, as 1.4 did)

| Put back | Cut | Front side |
|---|---|---|
| nothing (1.5) | 2% | 82% |
| handoff at 1.2 s | 7% | 75% |
| back 8 yd deep | 16% | 65% |
| quarterback 1.5 yd deep | 2% | 82% |
| **early linebackers off** | **36%** | **40%** |
| linebackers' block-beating number | 2% | 82% |
| everything | 38% | 34% |

**One cause: the early step.** Which part of it, changed one at a time:

| Early step changed to | Cut |
|---|---|
| no sideways movement | 2% |
| stops at 2.5, 3.0, 3.5 yd instead of 1.5 | 3%, 4%, 7% |
| 2 yd/s instead of 3 | 8% |
| starts later | 3% |
| **before the handoff, react to the back as in 1.4** | **35%** |
| **keep it, but a linebacker who sees the back shades toward where he is heading** | **33%** (front 44%) |

Before the handoff, 1.5's linebackers only copy the linemen and never read the back. So they stay at home, in the
cutback lane. 1.4's chased the back's track and left it open.

**The second look was not it.** The back looks 4.7 times before the line in 1.5 and 4.6 with the old settings.
