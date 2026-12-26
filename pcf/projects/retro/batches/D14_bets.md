# Night batch D14: bets and pass rules (committed before any scored run)

Nine dreams from retros 13 and 14, run by Sonnet 5.6 on 2026-12-26. Odds, middles and 80% ranges are
the dreams' own, unchanged. The rows for all nine read the same on `main` and on `pcf/retro-15`.

**For all nine:** regular season, seasons to 2024 (2025 is sealed). Every fitted transform is fit on
earlier seasons only. Intervals are 90%. A tie goes to the simpler side. Scripts are `d14_*.py` here;
their `power` mode (signal destroyed or faked, then planted) has been run and is committed with this
file; their `run` mode has not.

**What the power checks say first.** Most of these dreams asked for an effect too small for their
sample. Only I1076 (and, for large effects, I921) can reliably see its stated middle. So several
rules carry an "unclear" outcome, and "unclear" or "failed" below often means "not seen", not "absent".

| idea | author, odds | middle (80%) | power at the middle |
|---|---|---|---|
| I900 QB style splits | Opus r13, 45% | r drop 0.12 (-0.05 to +0.30) | 20% |
| I903 new-coach bump is regression | Opus r13, 65% | true bump +0.01 EPA (-0.03 to +0.05) | held 40%, failed 16% |
| I904 F844 breaks on forced QB changes | Opus r13, 30% | forced r +0.48 (+0.30 to +0.62) | breaks 22%, stands 12% |
| I921 backup's team covers | Haiku r13, 15% | +1 point of cover (-1 to +3) | 20% |
| I1071 pressure rate earns snaps | Opus r14, 40% | +0.7% sq. error (-0.4 to +2.2) | under 30% |
| I1073 missing CB moves targets | Opus r14, 30% | +0.5 points of share (-0.5 to +1.6) | 31% |
| I1075 sibling difference | Opus r14, 25% | +0.4% (-1.5 to +2.5) | about 5% |
| I1076 promised target share | Opus r14, 45% | +1.2 points a sd (-0.3 to +3.0) | 86% |
| I1077 opening script is the coach's | Opus r14, 10% | r 0.05 (-0.15 to +0.25) | 38% at a 0.03 EPA spread |

## I900: a QB's traits with a new offensive coordinator
- **Claim:** QB kept, OC changed: throw depth loses its season-to-season carry, sacks per dropback keep it.
- **Data:** play-by-play and staff table, 2006-2024. Pairs of seasons, same team, head coach and main QB, 250+ dropbacks in both (268 pairs, 75 new OC). Traits centred by season.
- **Pass rule:** held if the depth-r drop (OC kept minus changed) has its 90% interval above 0 **and** the sack-r drop is under half the depth drop. Failed if the depth drop is 0 or less, or the interval's top is under 0.12. Else unclear.
- **Changed from the dream** (drop of 0.15+ and sack drop under 0.05): the 0.15 bar sits above the dream's own middle (a true 0.12 passes 17%), and a fixed 0.05 is far inside the noise of a sack-r difference.
- **Null:** 19 copies shuffling the OC-change label within season.
- **Planted:** depth drop 0.00 / 0.12 / 0.25 with real labels destroyed, 200 draws: recovered -0.01 / +0.11 / +0.27 (sd about 0.11-0.12); held 2% / 20% / 68%. The dream's "find 0.1+ in 18 of 20" cannot be met at this sd by any test of this sample.
- **Unclear if:** the interval spans both 0 and 0.12.

## I903: the bump after a mid-season firing
- **Claim:** it is mostly regression to the mean.
- **Data:** schedules and play-by-play, 1999-2024: first in-season change, 4+ games before, old coach never back (41 cases; the dream expected about 60). Controls: the 5 unchanged team-seasons at the same game number nearest on last-4 net EPA and win rate.
- **Pass rule:** held if |fired gain minus control gain| is 0.02 EPA a play or less and the controls' gain is above 0 (interval). Failed if the difference is above 0.02 with its interval above 0. Else unclear. ("Failed" is the dream's missing other side, added.)
- **Second outcome:** cover margin after the change, against nflverse `spread_line` (near the closing line, known at kickoff), and minus controls'.
- **Null:** 19 copies with random unchanged teams as controls. **Sensitivity:** cases weighted by games after.
- **Planted:** true bump 0.00 / 0.01 / 0.04 on pseudo-firings, 200 draws: recovered +0.004 / +0.014 / +0.044 (sd 0.032). Held 50% / 40% / 18%, failed 10% / 16% / 46%. So a "held" is weak support: it happens about one time in five with a bump of +0.04.
- **Which finding it attacks:** no settled FINDINGS row claims a mid-season bump; the report says what the result means for the rows on coach changes.

## I904: F844 through forced QB changes
- **Claim (the attack):** the new-QB drop in pass rate over expected is the plan's, not the QB's; on forced changes it goes away.
- **Data:** neutral pass rate over expected (walk-forward), same head coach, 2009-2024. Groups: same main QB (254 pairs), forced (old QB hurt for 8+ games of the new season: 16; the dream expected about 40), chosen (107).
- **Pass rule:** breaks if same-QB r minus forced r is 0.10 or less **and** forced minus chosen has its interval above 0. Stands if same minus forced has its interval above 0. Else unclear.
- **Changed from the dream** (the same two conditions read on point estimates): with 16 forced pairs that says "breaks" 28% of the time when F844 is wholly the QB's. Read as: "below the chosen group's r is not" means the chosen group sits below the forced group.
- **Null:** 19 copies shuffling the forced label among new-QB pairs.
- **Planted** (simulated at the real sizes): forced r 0.35 / 0.48 / 0.59: breaks 9% / 22% / 37%, stands 30% / 12% / 5%. A QB-owned lean (sd 3 points) planted in the real series widens the same-QB minus new-QB gap by +0.16 (forced) and +0.21 (chosen).
- **Sensitivity:** OC kept too.

## I921: the backup's team covers
- **Claim:** the spread is priced too light on a backup starter.
- **Data:** 2009-2024 (injury reports start in 2009; the dream said 2006). Regular starter: most starts so far this season, else last season's. Backup start: someone else is listed and the regular is "Out" on the injury report, or reserve / inactive (2016 on). Games with both sides on backups dropped. 557 starts. Line: nflverse `spread_line`, near closing, known at kickoff.
- **Pass rule:** **held** (the claim) if the backup team's cover margin has its interval above 0 and it covers more than 50%. **Pays** (reported beside it) is the dream's own rule: 54.5%+ on 300+ games with the 80% low end above 52.4%.
- **Changed from the dream:** its single rule is a betting bar; the claim is only "covers more than the line says". Its planted 1-point edge passes its rule 4% of the time.
- **Null:** 19 copies of as many random team-games a season.
- **Planted:** cover sd 13.2 points. Nothing: held 6%, pays 0%. +1 point of cover: 20% / 4%. +4.5 points: 90% / 78%.

## I1071: pressure rate and next season's snaps
- **Claim:** a pass rusher's pressures per dropback, shrunk and pooled over three seasons, improve the forecast of his next-season share of defensive snaps.
- **Data:** PFR pressures (2018 on) and dropbacks on the field from participation. DE, DT, NT, DL, OLB with 150+ dropbacks; features 2018-2023, targets scored 2021-2024, each fit on earlier seasons. 1,464 player-seasons. A player with no next season has share 0.
- **Base (the obvious inputs):** snap share, sacks a game, age and age squared, log draft pick, position, changed team, guaranteed money on his latest contract.
- **Pass rule:** the rate removes 0.5%+ of the base's squared error and the interval (by player) is above 0. Also reported: the rate's coefficient with its interval, in sample.
- **Null:** 19 copies shuffling the rate within position and snap-share fifth. **Second outcome:** next-season sacks a game.
- **Planted** (100 draws): +0 points a sd: passes 0%; +1.25: passes 3% (gain +0.06%); +3.0: passes 39% (gain +1.27%). Coefficients come back exactly. The stated middle (+0.7%) needs an effect this rule passes perhaps one time in five.

## I1073: a missing cornerback moves the ball
- **Claim:** with a starting cornerback out, opposing wide receivers get a larger share of targets.
- **Data:** snap counts, rosters, play-by-play, 2019-2024. Starter: roster depth position CB, 70%+ of defensive snaps in each of his team's last four games, same season; out = no defensive snap; counted for his first two missed games only. 3,198 team-games, 308 facing such a defense. Expected WR share: fit on earlier seasons from the active receivers' last-8 shares and the defense's last-8 WR share allowed.
- **Changed from the dream:** "out" is read from snap counts, not the inactives list (same games, one source). 2014-2024 is the second check.
- **Pass rule:** held if the corner-out minus other games' share over expected has its interval (by defense-season) above 0. Failed if the interval's top is under +0.5 points. Else unclear.
- **Null:** 19 copies moving each absence to another game of the same defense-season. **Second outcome:** WR yards over expected.
- **Planted:** +0 / +0.5 / +1.0 / +1.5 points: passes 5% / 31% / 57% / 86% (2019-2024). The +1 plant comes back +1.00 on average and within 0.5 in 57% of draws. The dream's "within 0.5 or closed as unable" passes on average recovery, which is how it is read here.

## I1075: the sibling difference
- **Claim:** a receiver's catches over expected minus his teammates' is a cleaner read of his skill than the raw number.
- **Data:** play-by-play with our catch probability, WRs 2007-2024, 40+ targets in two seasons with a different main QB in the second, and a teammate with 40+ from the same QB in the first. Each predictor shrunk, with the line fit on earlier pairs; targets 2016-2024 (455 pairs, 256 scored).
- **Pass rule:** the sibling difference forecasts next season's catches over expected better than **both** the raw number and the plain catch rate (interval by receiver above 0 for each).
- **Null:** 19 copies taking the teammates' average from another team that season. **Second outcome:** yards a target. **Earlier check:** targets 2012-2015.
- **Planted:** the dream's (skill 3 points, QB 3): passes 2%, sibling over raw -2.0%; QB 6: passes 5%. Subtracting the teammates adds more of their noise than it removes of the QB's effect. By the dream's own rule it is "unable to see it"; the real run is still reported.

## I1076: pay the past doesn't explain
- **Claim:** unexplained pay on a mover's new contract adds to his old target share in forecasting his new one.
- **Data:** WR and TE with 40+ targets who changed teams on a contract dated that year with the new team, moves 2016-2024 (197). Pay line: log pay over the previous year's top-50 average, on old share, age, age squared, TE, yards a target, fit on contracts of earlier years only. Old and new share: mean per game played.
- **Pass rule:** the coefficient on the leftover (per sd), beside old share, has its interval (by player) above 0. Failed if the interval's top is under 1.2 points. Else unclear.
- **Null:** 19 copies shuffling the leftover among movers of the same position. **Second outcome:** target depth (should not move). **Sensitivities:** age, position and yards a target in the second line too; non-players counted as share 0; walk-forward squared error.
- **Planted:** +0 / +1.2 / +2.0 / +3.0 points a sd: passes 2% / 86% / 100% / 100%; all recovered exactly.
- **Limit:** contracts carry a year, not a signing date, so a deal signed in-season after a trade cannot be told from a spring signing.

## I1077: the opening script
- **Claim:** a head coach's edge on his first two drives (minus the rest of the game) repeats and goes with him.
- **Data:** play-by-play 2000-2024 over a down, distance and field-position expectation fit on earlier seasons. Coaches with 4+ seasons, split into their odd and even seasons.
- **Pass rule:** held if the odd-season edge's slope on even seasons, beside the same teams' other coaches, has its interval above 0. Failed if the split-half r's interval tops out under 0.25. Else unclear.
- **Null:** 19 copies calling two random drives a game the opening ones. **Second outcome:** next season's opening EPA beside the team's whole-season EPA.
- **Planted** (40 draws): nothing: passes 2%; coach spread 0.03 EPA: passes 38% (r +0.15), above all 19 copies in 1 of 10. By the dream's planted rule this test cannot reliably see a 0.03 effect.
