# H361 to H363 (gravity, clear-outs, blocking), and scrambles in WAR's QB rating

Rules written 2026-12-25, after the CEO's 30%, 15% and 35% and before the tests. Claude: 30%, 20%, 20%; I832 30%.

**All three hunches:** 2017-2024 (roles come from the season before), the receiver on the field against off it, same team and season. Down, distance, field position and personnel are taken out by regression, so no snaps are thrown away (H360's lesson). Ranges are 90%, by team-season.

## H361: a star receiver makes his teammates better
- **The star:** among the team's receivers and tight ends with 150+ pass snaps this season, the one with the most receiving yards a pass snap last season (200+ pass snaps then).
- **The number that decides:** the change in points a target **to his teammates** with him on, the same teammate and the same quarterback. 30+ teammate targets each way.
- **Held:** the range is above zero, and the change is bigger than for the team's next receiver by the same measure. **Failed:** the range is all under +0.03 points a target. **Unclear:** anything else.
- **Beside it:** stars in the league's top third; teammate not held; running plays. The open-target rate is not run: it is charted from 2022 only.

## H362: clear-out routes help the throws underneath
- **The clear-out man:** a wide receiver in the top third of the league for depth of target last season and the bottom half for targets a pass snap (200+ pass snaps then, 150+ now).
- **The number that decides:** the change in points a target on teammates' throws under 15 yards downfield with him on, same teammate and quarterback.
- **Held:** above zero, and bigger than for the other wide receivers. **Failed:** all under +0.03. **Unclear:** anything else.

## H363: a receiver's blocking is a real skill
- **Each wide receiver's gap:** yards a run with him on less with him off, runs outside the guards (off tackle or around the end), scrambles out, 30+ each way in a season.
- **The number that decides:** does that gap repeat next season? Correlation, weighted by plays, resampling players.
- **Held:** above zero. **Failed:** all under +0.10. **Unclear:** anything else.
- **Beside it:** receivers who changed teams; and receivers their coaches use to block: the top third for run snaps against pass snaps **last season**, on against off, in yards and in runs of 10+. Screens are left out: too few with him off.

**Looks, deciding nothing:** Sutton and Doubs (H361, H362); Nacua and Jennings (H363).

**Can the tests see it?** H361 and H362: real targets with their results shuffled, plus a lift of 0, +0.03 and +0.06. H363: shuffled runs with a planted receiver skill (spread 0.25 and 0.5 yards a run).

## I832: scrambles in WAR's quarterback rating
- **The hole:** WAR rates a quarterback on dropbacks where he is named the passer. On a scramble he is named the runner, so about 1,100 plays a season (+0.37 points each in 2023) are missing.
- **The number that decides:** the changed projection's partial link with offense's next game, beside the last value, season to date, VOE and WAR as shipped, 2017-2024. Range above zero: held.
- **Beside it:** weekly error with the new rating swapped in; designed quarterback runs added too.

---

# Results (2026-12-25)

## The hunches (verdicts proposed; the CEO closes them)
| Hunch | The number that decides | Compared with | Separate code | By the rules |
|---|---|---|---|---|
| **H361, gravity** | +0.003 points a target for teammates (-0.016 to +0.022), 226 star-seasons | The next receiver: +0.006 | -0.001 (-0.019 to +0.016) | **Failed** |
| **H362, clear-outs** | +0.009 on throws under 15 yards (-0.017 to +0.035), 110 seasons | Other wide receivers: +0.007 | +0.011 (-0.013 to +0.035) | **Unclear**, leaning failed |
| **H363, blocking** | The gap repeats -0.01 (-0.07 to +0.05), 704 pairs | Changed teams: +0.01 (-0.11 to +0.13) | -0.005 | **Failed** |

- **H361 is a solid no.** The test caught a planted +0.03 in 10 of 12 tries. Top-third stars read -0.001, the top tenth +0.006, and running plays +0.006 (-0.005 to +0.017).
- **H362's test is weaker.** It caught a planted +0.03 in 5 of 12 tries and +0.06 in all 12.
- **H363's test sees only a big skill.** Planted with a spread of 0.5 yards a run it was found 10 of 10 times; at 0.25 yards, 3 of 10. A small real skill could be missed.
- **Receivers whose coaches use them to block** (top third for run snaps last season): +0.11 yards an outside run with them on (-0.01 to +0.24); the rest -0.01. It leans the CEO's way and doesn't clear zero.
- On-off can't rule out that defenses pay for a star's gravity some other way, or that the snaps he misses differ in ways the play-by-play doesn't show.

**The CEO's four names, one man each, so mostly noise** (their ranges rest on two to four seasons and can't be trusted):
| Player | With him on | Clear-out man by the rule? |
|---|---|---|
| Sutton | Teammates +0.13 a target; throws under 15 yards -0.08 | 2019 and 2022 |
| Doubs | Teammates -0.16 a target; throws under 15 yards -0.06 | Never |
| Nacua | Outside runs +0.6 yards (134 runs without him) | |
| Jennings | Outside runs -1.6 yards (5.25 against 5.64 before situation is taken out) | |

## Scrambles in WAR (I832)
| Quarterback rating | Beside WAR as shipped, link with offense's next game | Against 19 random copies | Weekly error removed |
|---|---|---|---|
| **Scrambles added (decides)** | +0.016 (-0.015 to +0.054) | Beats 13 | +0.08% (-0.05 to +0.21) |
| Scrambles and designed runs added | +0.042 (+0.011 to +0.071) | Beats 18 | +0.17% (-0.04 to +0.39) |

- **Scrambles alone: not shown.** I832 closes.
- **All his runs: a real lead, not a result.** It was the side reading, it doesn't beat every copy, and the weekly error is a tie. It is above zero in each season from 2019 to 2024, and flat in 2017 and 2018. Logged as I1242; nothing changes in WAR.
- The new ratings repeat a little less from season to season (0.45 and 0.43 against 0.49, 193 pairs).

Code: [`receivers_onoff.py`](receivers_onoff.py), [`receivers_onoff_check.py`](receivers_onoff_check.py).
