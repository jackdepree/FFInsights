# N30: the strategy chat's review

2026-12-24. Reviewed: branch `claude/n30-absences-64b631` at f11e93da (not merged). Its report is `N30.md` there. The method was committed (5c503be7) and the smallest visible sizes (95fb07e3) before any result (32996a7a). The code for H335 and H336 was read; the result files match the report.

| Hunch | Report | Review |
|---|---|---|
| H333, stars who lean on teammates | couldn't see it | Agreed for rushers. The offense part can be seen and hasn't been read: run it, rule below |
| H335, slump raises injury risk | failed; timing is worth nothing | **Failed by its rule, but the shuffle test was unfair to the hunch** |
| H336, good lineman out | failed narrowly | Agreed |

## H335: the shuffle test counted slumps that came after the injury
Shuffling weeks inside a season mixes slumps from before the injury with slumps from after it. I rebuilt the test from the raw injury report ([`n30_review_slump.py`](n30_review_slump.py); a simpler version: more players, only listed injuries, no 3-game clean spell):

| Which 3 games | More injuries per step of slump (90%) | Within the same team-season |
|---|---|---|
| The 3 before the injury (the hunch) | +6.8% (+2.2 to +11.5) | +2.3% (-2.7 to +7.4) |
| 3 games that include the injury game | +15% to +17% | +12% to +16% |
| The 3 right after it | +7.8% (+2.2 to +13.3) | +3.1% (-2.9 to +9.1) |

**The strong link is with the game he's hurt in,** most likely because a team plays worse once he's gone. Those games were in the shuffled weeks, so the shuffled +2.7% is too high and "timing is worth nothing" goes too far.

**The verdict doesn't change.** The written test needed an interval clear of zero and got -0.2% to +5.9%. My looser version is clear of zero, but it lets in players already hurt, and inside a team's own season it isn't clear. A small effect is possible; anything above about 6% isn't.

**F1090 shouldn't be logged as worded** ("all of it between team-seasons"). F1091 stands, as a discovery.

## H336
Screens are the one part with something in it. The older seasons' stand-in, throws behind the line, shows nothing. I1197 (screens rise again in a new season) has no home, so it isn't opened.

## H333, the second run: the offense links
Written before any gap was read. The choice was made from noise alone.
- **The links:** a receiver or back when his QB is out, a receiver when another top receiver is out, a back when a lineman is out. Same stars, windows and rates as N30's method.
- **Held if** leaners lose more than full stars, pooled over the three links, 90% interval clear of zero (by player). Each link is reported alone and decides nothing.
- Fake dates and the planted 15% as in the method. Smallest visible: 8.9% of the usual rate.
- **Pass rushers stay "couldn't see it"**, so any verdict on H333 covers offense only.
- **I1196** (Claude's idea with the same test): 25% that it holds. Middle -2% of the usual rate (80% -9 to +4).

### Result, the same day (branch at 9b4094c7)
**Failed.** The rule was committed (20846440) before the gap was read. Fake dates cleared zero 10% of the time and a planted 15% was found 92% of the time.

| With the teammate out | Change, % of usual rate (90%) |
|---|---|
| Leaners | -2.6 (-8.7 to +3.4) |
| Full stars | -5.1 (-8.9 to -1.8) |
| **Gap (the test)** | **+2.5 (-4.2 to +9.7)** |

No single link shows leaners losing more. A lean of up to about 4% is still possible, and "leaner" rests on our own value ranking, so a noisy ranking would hide a real gap.
