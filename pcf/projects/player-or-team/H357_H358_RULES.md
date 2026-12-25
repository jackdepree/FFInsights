# H357 and H358: what a strong inside tackle does to the run

Rules written 2026-12-25, after the CEO's 45% and 20% and before the tests. Claude: 40% and 25%.

**Both:** run plays 2017-2024, quarterback scrambles left out. Same team, same season, the tackle on the field against off it, 50+ runs each way. Down, distance, field position and the number of defenders in the box are taken out first (the box was not held in H356, and it should have been). Tackles are listed DT or NT, with 150+ run snaps this season. Ranges are 90%, resampling team-seasons.

## H357: offenses run away from a strong inside tackle
- **The tackle:** his team's best on WAR's run value from the season before, as in H356.
- **The number that decides:** the change in the share of runs that go around the end when he is on.
- **Held:** the range is above zero, and the change is bigger than for the team's other regular tackle. **Failed:** the range is all under +1 point. Above zero and all under +1 point: held, small, if it also beats the other tackle. **Unclear:** anything else.
- **Beside it:** top-third tackles only; the box not held; shotgun held too; runs up the middle or at guard.

## H358: shooting gaps leaves a hole behind
- **The tackle:** the top third of tackles on last season's tackles for loss a run snap (200+ run snaps that season).
- **The number that decides:** the change in the share of runs gaining 10+ yards when he is on.
- **Held:** the range is above zero, and the change is bigger than for the other two thirds. **Failed:** the range is all under +0.5 points. **Unclear:** anything else.
- **Beside it:** the other two thirds; runs stopped for no gain or a loss; yards a run; inside runs only.

**Can the tests see it?** Made-up runs on the real snaps: no change, and a planted change (+1 and +2 points for H357, +0.5 and +1 for H358).

**What the data can't show:** where the run was called to go, only where it went; which gap he shot; a cutback.

## Results (2026-12-25, after the rules above were committed)
**H357, failed** (closed 2026-12-25)**.** Runs go around the end a little *less* often with the best run-defending tackle on: -0.59 points (90% -1.26 to +0.08), from 24.7%. 218 tackle-seasons.

**H358, failed** (closed 2026-12-25)**.** Gap-shooters come with *fewer* runs of 10+ yards: -0.94 points (-1.61 to -0.28), from 11.9%. 114 tackle-seasons.

| Change with him on, points | Strong or gap-shooting tackle | The others |
|---|---|---|
| Runs around the end (H357) | -0.59 (-1.26 to +0.08) | -0.25 (-0.90 to +0.40), the other regular |
| Same, top-third tackles only | -1.04 (-1.96 to -0.11) | |
| Same, box not held | -0.53 (-1.10 to +0.06) | |
| Same, shotgun held too | -0.50 (-1.22 to +0.25) | |
| Up the middle or at guard | +0.45 (-0.29 to +1.21) | |
| Runs of 10+ (H358) | -0.94 (-1.61 to -0.28) | -0.76 (-1.17 to -0.35), the lower two thirds |
| Inside runs of 10+ | -1.76 (-2.64 to -0.91) | |
| No gain or a loss | +1.04 (+0.38 to +1.70) | +0.50 (-0.02 to +1.07) |
| Yards a run | -0.25 (-0.38 to -0.12) | -0.11 (-0.20 to -0.03) |

- **Gap-shooters aren't clearly better than other regulars at preventing long runs:** the gap between the groups is -0.18 (-0.95 to +0.59). Any regular tackle on the field comes with fewer. Some of that is regulars against backups, and the linemates who come on with them.
- **What this can't rule out:** a hole on the plays where he shoots the gap and misses. We only see his snaps as a whole.
- **Quinnen Williams, Jets, 2019-2024** (raw counts): 22.9% of runs went around the end with him on (1,387 runs), 21.4% without (1,245). Long runs 9.9% against 10.8%. The first leans the CEO's way, but it is inside the noise. Dallas isn't in our seasons.
- **Can the tests see it?** H357: a made-up +2 points was called held 30 of 30 times, +1 point 22 of 30. H358 is weaker: +1 point held 23 of 30, +0.5 only 14 of 30.
- Rebuilt in separate code: H357 -0.43 (-0.97 to +0.10), H358 -1.31 (-1.84 to -0.77). Same rows, same verdicts. Code: [`h357_h358.py`](h357_h358.py).
