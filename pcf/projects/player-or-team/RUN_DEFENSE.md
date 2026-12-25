# Run defense, done right: the rules for the VOE and WAR sessions

Written 2026-12-25 by the strategy chat, before either session ran. Why: F1129 and [`IDEAS_REVIEW.md`](IDEAS_REVIEW.md).

## What the CEO said (2026-12-25)
"Bj reader and nick Bolton come to mind for best defender that don't get a sack. A good run defender disrupts the offense's blocking structure before the ball carrier even reaches the line of scrimmage. Because tackles for loss (TFLs) often rely on scheme or unblocked blitzes, evaluating run defense is better done through play-by-play film traits and situational efficiency metrics. Start a sonnet session for the corrected voe and another session for war."

- "Bj reader" is read as D.J. Reader.
- **We have no film.** Free data shows who was on the field, who tackled, the box count, and the result. So disruption is read from what happens to runs while he is out there.
- **Two halves.** VOE credits whoever made the play. WAR credits whoever was on the field when runs failed. The man who wrecks the blocking and lets a teammate tackle shows up mainly in the second.
- "Tackles for loss often rely on scheme or unblocked blitzes" is H355. **Its own test waits for the CEO's confidence. Neither session tests it.**

## Added later the same day
- **The opposite of Reader:** "Quinnen Williams is probably the opposite of dj reader" (the CEO): tackles for loss, but poor against the run. A look, like Reader and Bolton, not a gate. Added before any session result was read.
- Claude's question to the CEO spoke of tackles "in front of" Bolton. Reader has never been one of them: he played for Houston, Cincinnati and Detroit. Chris Jones has.
- The linebacker claim is H356 and waits for the CEO's confidence. Neither session tests it.

## The CEO on Williams, after the results (2026-12-25)
The CEO now reads Williams as **a good run defender on a bad run defense**, not Reader's opposite: "Williams is actually grading out as one of the best run-defending interior linemen in football", from PFF's grade and run stops for 2026 in Dallas. Those numbers are the CEO's. We don't have PFF's data and haven't checked them.

**The rule they draw:** "never assign a team-level run-defense penalty indiscriminately to every player on that unit." WAR's run-only rating is built to hold teammates and opponents fixed, but 39% to 41% of its spread still sits between teams (the WAR session), so it doesn't fully meet this yet.

Two claims from the same message are H357 (offenses run away from a strong tackle) and H358 (shooting gaps leaves a hole). Both wait for the CEO's confidence.

## What makes a linebacker, if not the tackles (the CEO, 2026-12-25)
| Driver | The CEO's sign of it | Credit | Here |
|---|---|---|---|
| Linebacker reads | "High solo stop rate in two-high safety shells (6-man boxes) where no extra defender is rolled down." | High LB credit | H359, with the box count (no shells on runs) |
| The play call | "Spikes in tackles for loss occurring specifically on 5+ man blitzes or defensive line stunt snaps." | Split: scheme / LB | Not testable: free data has no blitz or stunt on run plays |
| Safety help | "Tackles made 1-2 yards off the line on outside zone runs where a safety set the outside edge first." | (cut off in the message) | H360, with the box count (it doesn't say who came down) |

## Seen before these rules
| | Published | Runs only |
|---|---|---|
| Reader's run-defense rank among linemen (200+ run snaps, 7 seasons) | 16th to 56th percentile | 7th to 44th |
| Bolton's among linebackers (2021, 2022, 2024) | 57th to 86th | 87th to 100th |

WAR's 2024 board has Reader at the 46th percentile of linemen and Bolton at the 94th of linebackers. Swapping the runs-only value into WAR changes its weekly forecast by nothing (-0.000%). The runs-only value scores +4.56% on VOE's defense test, against +6.14% published. A front's stuff rate is its steadiest run measure (F413). Crediting stuffs beside tackles for loss tied, on the faulty credit (I451).

## Shared rules
- Seasons 2016-2024. **The 2025 vault stays closed.** Settings come from earlier seasons only. 90% ranges, resampling whole teams or players as the existing tests do.
- **Runs** are VOE's run plays (`pass == 0`). Report how many kneels, scrambles or QB sneaks are among them.
- **The run yardstick:** VOE's roster-change test, but forecasting the defense's next-season **run** result only. The main one is success rate allowed over what the down, distance and field position expect. EPA a run is second.
- **Main window 2019-2024; 2017-2018 is the check.** A gain that reverses there doesn't count.
- Reproduce the published number first, or stop that part. Plant a known effect before reading any null.
- **Reader and Bolton are a look, not a gate.** No version is chosen because it ranks them well.
- Nothing published changes. No edits to the shared logs; the strategy chat records the results.

## VOE (I1237, I1238)
| Version | Run-defense credit |
|---|---|
| V0 | As published (sacks included): the reference only, it can't ship |
| V1 | Tackles for loss on runs only: the plain fix |
| V2 | V1's credit, plus tackles on runs that failed for the offense by the down's standard (4 of 10 yards on first, half on second, all on third and fourth); each priced in points from earlier seasons |
| V3 | V1, plus V2's stops for defensive backs only, plus the pass-rush value for linemen and linebackers, weights from earlier seasons (I1237 as written) |
| V4 | V2, plus his presence: how much less often runs succeed over expected with him on the field than without him, same team and season, shrunk (I1238) |

**Decisions:** V3 against V0 on the published test (I1237). V4 against V1 on the run yardstick (I1238). **Which to propose:** V1, unless V2, V3 or V4 beats it on the run yardstick with its range above zero and no reversal. If several do, the simplest within noise of the best.

Also report for each version: repeats next season, movers and stayers, its link with the pass-rush value, and by position.

## WAR (I1239, I1240)
- **A run value for every defender:** the same shrunk plus-minus WAR uses, on run plays only, with the result as success over expected (main) or EPA (second). Teammates and the eleven he faced are in the fit. One season and three seasons; the shrinkage from earlier seasons.
- **I1239:** on the run yardstick, does it beat V1 (runs-only tackles for loss, summed the same way)?
- **I1240:** in WAR's weekly gate, does a run value beside the current rating lower the forecast's error? Then the same on the unit's next-game **run** success, as the second outcome.
- **The causal check:** when a regular front defender misses a game, do runs against his team succeed more, by about what his value says? Same team and season, with made-up absence dates as the placebo.
- **How well can it tell teammates apart?** Linemen who always play together can't be split. Report how much of the value is the team's, as F745 did.
- Redo WAR's weekly gate with the runs-only VOE value, in the session's own code.

## Claude's odds, before any test
| Idea | Odds | Middle (80% range) |
|---|---|---|
| I1237: V3 beats the published +6.14% | 20% | -0.5 points (-3 to +2) |
| I1238: V4 beats V1 on the run yardstick | 35% | +1 point (-1.5 to +4) |
| I1239: WAR's run value beats V1 on the run yardstick | 30% | +0.5 points (-2 to +3.5) |
| I1240: a run value lowers WAR's weekly error | 15% | +0.05% (-0.1 to +0.25) |
