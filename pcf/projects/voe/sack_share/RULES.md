# Who owns a sack: the rules (2026-12-29)

Written and committed **before any outcome was compared, any effect planted or the fault flag's values looked at**. Tests: I1670, H408, H409, H412, H418, whether a split carries, and two designs of Claude's (I1740, I1741).

## What has been seen
- F20, F33, F40, F42, F45 (sacks follow the quarterback more than the line; a lineman keeps little of his sack rate), `../pass_share/SACKS.md`, and the pass-split work.
- Row counts from `build.py`: 180,610 dropbacks and 11,271 sacks, 2016-2024 regular season; sacks by season, formation, pocket and pressure flag; 122 line units, 109 play callers (41 with 200+ dropbacks on 2+ teams), 365 passers.
- **"Clean" can't be read.** Every 2023-2024 sack outside the pocket is flagged pressured (621 of 621), and the flag is blank in 2022. H412's "clean" part is a closed path on these flags.
- Not looked at: any sack rate by owner, the values of `is_qb_fault_sack`.

## Words
- **Dropback:** `qb_dropback`, no spikes, kneels or two-point tries; the man is the passer, or on a scramble the runner.
- **Outcome:** sack (0 or 1) less the chance from the situation (down, distance, field, score, time and formation), a tree model fit on 2016-2024. It describes; nothing is forecast from it.
- **Line unit:** the same unit while at least 3 of the 5 most-used linemen were among last season's 5.
- **Play caller:** the offensive coordinator the team opened with (head coach where none is listed). Free data doesn't say who calls. Beside it: the head coach as caller.
- **Share:** of the lasting differences that follow a man or unit across seasons, the part that is the quarterback's, the line unit's, the caller's. A fourth term, the team in that one season, belongs to nobody and is printed beside.

## The fit (tests 1 to 3)
- **Three owners (primary):** sack = situation + quarterback + line unit + caller + team-season + noise, each a random effect, spreads by REML (this is the small-sample correction). Fit on cells of quarterback, team, season (and formation).
- **Plain version beside (I1670):** quarterback against "team side" (line unit and caller as one pair): the raw movers fit (plug-in), and the same with the leave-one-out correction (Kline, Saggio and Sølvsten, Econometrica 2020).
- Beside: head coach as caller; a lasting team term added.

## Planted first
- The real link is shuffled away: whole team-games of residuals are dealt to other slots. Then lasting effects are added.
- **Sizes.** Lasting variance of the three together: 2.0 points of squared sack rate (standard deviations of 1.0 point for the quarterback at half, taken from F20's repeat of 0.36). Team-season: 0.5. A halved and a doubled total are printed beside and decide nothing.
- **H412's size** (added 2026-12-29, before anything was planted): a sack outside the pocket is rare (839 in 61,019 dropbacks, 1.4%, against 6.2% for all sacks), so its total is scaled by the rate: 2.0 x 1.4 / 6.2 = 0.45, the team-season 0.11.
- **Planted shares** (quarterback / line / caller), Claude's middles:

| Test | Planted | Null for false alarms | Found means |
|---|---|---|---|
| I1670, all sacks | 50 / 35 / 15 | nothing planted | all three shares come back within 0.10 of the truth, and the average within 0.07 |
| H408, shotgun | 40 / 45 / 15 | 42.5 / 42.5 / 15 | line less quarterback **and** line less caller above the bar |
| H408, the CEO's own | 30 / 60 / 10 (beside) | as above | as above |
| H409, under center against shotgun | line 50 against 45 (quarterback 35, caller 15) | line 45 in both | line under center less line in shotgun above the bar |
| H412, sacks outside the pocket, 2022-2024 | 75 / 17 / 8 | 46 / 46 / 8 | quarterback less line **and** quarterback less caller above the bar |

- **The bar** for a difference is the 90th percentile of the 200 null draws (one false alarm in ten). **Found** is the share of 200 planted draws above it. **Under 60%: "can't see it", and the real answer is not opened.**
- **Ranges** (80%) on an opened share: the real estimate less the spread of its errors over the planted draws.
- H412's outcome is a sack outside the pocket per dropback, so a passer who often leaves it carries that.

## Second round: added 2026-12-29, after the first planted checks, before any real answer
The first round's planted checks all fell short: I1670 54% (needs 60%), H408 14%, H409 16%, H412 57%. **Those stay closed.** The charter says to look for a better test; these two ask less of the same data. They were chosen knowing the planted results and nothing about the real link, and are reported as second choices.

| Test | Asks | Planted (quarterback / line / caller) | Null | Found means |
|---|---|---|---|---|
| S1, the quarterback's share of all sacks | only the number VOE needs; line and caller stay unsplit ("team side") | 50 / 35 / 15 | nothing planted | the quarterback's share within 0.10 of the truth in 60% of draws |
| S2, H412: is the quarterback more than half outside the pocket | more than line and caller together, so more than either | 75 / 17 / 8 | 50 / 40 / 10 | share less 0.5 above the null's 90th percentile in 60% |

- Each is planted for three fits: the three-owner REML, a two-owner REML (quarterback against team side), and the two-owner movers fit with the leave-one-out correction. **The first that passes, in that order, is the one opened;** the others that pass are printed beside.
- S2 decides H412 only one way: **held** if shown above half; else unclear.

## Verdicts
- **H408** held if the line's share is shown to be the largest; failed if another owner's is shown larger than the line's by the same bar; else unclear. Proposed wording leans on formation only: **"quick" can't be timed.** The 60/30/10 figures are read only against the range.
- **H409** held if the line's share under center is shown larger than from shotgun; failed if shown smaller; else unclear.
- **H412** held if the quarterback's share is shown largest; failed if another's is shown larger; else unclear. "Clean" is not tested.
- A test under 60% is written **"can't see it"** and proposed as unclear.
- **I1670** closes: the shares if found, and whether formation adds (H409's difference, and the carry test).

## H418, a count
The share of 2022-2024 sacks with `is_qb_fault_sack` true, over all sacks with the flag, with an 80% range from resampling quarterbacks. **Held if the share is 30% to 45%**, failed outside. By season and by quarterback (50+ sacks) beside. It says what charters judge, not what is true, and **it is used for nothing in tests 1 to 3 or in carry.**

## Does it carry
- **A quarterback's value per dropback:** half of each targeted pass's value, all of an untargeted throw's, and s of a sack's (VOE version 4's pieces, unshrunk; scrambles are in VOE's rushing job and left out).
- **Splits:** plain (s = 1); one split (s = the fitted quarterback share from I1670 if found, else 0.5); by formation (the two fitted shares if found, else 0.40 shotgun, 0.35 under center); the CEO's (0.30 shotgun, 0.10 under center, and 0.85 outside the pocket in 2022-2024, shown with and without the pocket). "After four seconds" and the free rusher can't be seen.
- **Measures,** as for the pass: correlation from team to team (150+ dropbacks each side), and odd against even games (150+ in the season). Each split's correlation less the plain rule's, 80% range from resampling quarterbacks. **Team to team counts first.**
- **Planted:** sacks redrawn from the situation chance plus lasting effects at I1670's planted shares, sack values dealt at random; the passing part stays real. 200 draws; found = the range clear of zero on the side the planted world gives on average. **Under 60%: the real comparison is not opened.**
- **The check that must be passed to mean anything:** the whole curve from s = 0 (sacks dropped) to s = 1 is printed beside. If s = 0 carries as well as a split, carry is rewarding less noise and **can't choose a share**.
- A split "carries better" only with its range above zero on team to team.

## Claude's two designs
| Id | Design | Odds (before any run) |
|---|---|---|
| I1740 | **Same answer everywhere** (invariant prediction; Peters, Bühlmann and Meinshausen, JRSS B 2016). Forecast a season's sack rate from the passer's, the line unit's and the caller's rates in earlier seasons, fit apart in 2017-2019, 2020-2022, 2023-2024, and after a change of team or not. A driver passes if its slope is above zero in every one and no two differ by more than chance. **Plain version:** one pooled fit. Planted first at I1670's shares: found = the quarterback's slope passes while a planted owner of zero does not | the quarterback's is the only one that holds everywhere: 45%; the planted check passes: 40%. Quarterback slope 0.45 (80% 0.2 to 0.7), line 0.15 (-0.1 to 0.4), caller 0.05 (-0.15 to 0.3) |
| I1741 | **One swap at a time.** Team-season sack rates a year apart, sorted by what changed (main passer, line unit, caller). The squared change beyond that of pairs where nothing changed is that owner's spread (noise removed by each season's own count), with no model of who is good. **Plain version:** the raw squared changes. Planted first at I1670's shares: found = the quarterback's excess above the bar | the quarterback's swap shows the largest excess: 70%; found in the planted check: 45%. Quarterback's share 0.65 (80% 0.3 to 1.0) |

## Odds before any run (Claude)
| Claim | Odds |
|---|---|
| I1670's three shares come back (planted) | 30% |
| H408's planted check passes / H409's / H412's | 15% / 5% / 25% |
| Any split is shown to carry better from team to team | 15% |
| The next VOE version should change the sack rule | 20% |

The rows' own odds (H408, H409, H412, H418, I1670) stand as written there.

## After the runs
`check.py` rebuilds the deciding numbers from the raw tables with separate code. `RESULTS.md`, then the rows. VOE's code is not touched.
