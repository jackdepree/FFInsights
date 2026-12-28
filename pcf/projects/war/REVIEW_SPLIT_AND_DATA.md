# Review: separating WAR from VOE, their disagreements, and more data (2026-12-28)

Branches, neither merged: `claude/war-voe-disagreements-12978f` (f3d32ae1) and `claude/more-data-513735` (9f33c12f).

## Separating the models (I1593): failed its rule, and I think the loss is mostly thin data
- **The result stands:** without VOE the offense loses nothing; the defense forecast is 0.48% worse (90% 0.17 to 0.80).
- **What I found looking after the answer** ([`separation_recheck.py`](separation_recheck.py)):
  - **One season carries it.** By season: 2020 -0.26, 2021 -1.93, 2022 -0.10, 2023 -0.05, 2024 +0.16. Without 2021: -0.06 (-0.39 to +0.25).
  - **The cause is a weight learned from too few games.** The defense's forecast weighs the opposing offense by a number fitted on earlier seasons. Without VOE it starts too strong (-1.01 for 2020 and -0.86 for 2021, against -0.51 and -0.55 with VOE), then settles (-0.58, -0.55, -0.54 against -0.47, -0.46, -0.47).
  - **It isn't VOE's knowledge being lost.** With VOE's play counts corrected (below), the forecast is just as much worse (-0.54%), and dropping VOE costs nothing against that (+0.06, -0.03 to +0.16).
- **None of this passes the rule.** The rule failed as written, and these cuts were chosen after seeing it. Separating is now the CEO's call.

## A real fault: VOE's saved play counts are three-season totals
Confirmed from raw plays: for veterans since 2018 the saved count is typically 1.5 times this season's. WAR multiplies VOE's rate by it, so the board's VOE column is too big for veterans. VOE's own ratings aren't affected. It also fed my similarity numbers, now corrected in [`TWO_ANGLES.md`](TWO_ANGLES.md).

## The disagreements (I1594, I1595): accepted, the headline discounted
- **"99.7% explained" says little.** The session says so itself: switching the main design difference turns one model into most of the other.
- **What's solid:** defensive backs are where they split. 32% are flagged; luck alone would flag 26% at most. Elsewhere the models disagree less than two noisy ratings would.
- **Neither is right more often:** next season's success rate sides with WAR 50% (47 to 53) on 682 split players. Which one to trust can't be seen.
- **Leads, not findings:** linemen and linebackers WAR likes for their hits sided with WAR only 36% of the time (55 players, one cell of about 20).

## More data: accepted
- **1999-2015 settles 11 of 30** (6 yes, 5 no). 18 still can't be seen, 1 is unsettled. No answer reverses between eras.
- One "yes" rebuilt by me from raw plays with a plainer baseline: rushing touchdowns over expected carry 0.17 to next season (the session 0.20); older 0.14, newer 0.24.
- **Filled pressure:** barely better than counting hits (0.78 against 0.75 with the truth, quarterbacks). Its forecast couldn't be seen; 2006-2015 wasn't filled.
- **College:** neither question could be seen.

## Proposed for the CEO's older hunches (they close as proposed after the CEO's next reply unless they object)
| Hunch | Was | Proposed |
|---|---|---|
| H3 win probability says more than margin | unclear | **failed:** forecasts 0.18% worse (0.02 to 0.38) |
| H9 rock-paper-scissors circles | unclear, leaning failed | **failed:** 0.7 points more circles than chance (0.1 to 1.3), under the 2 that would matter |
| H268 several grains together | unclear, leaning held | **held, small:** +0.30% (0.21 to 0.40), up in 17 of 18 seasons |
| H355 tackles for loss are the scheme's | unclear, leaning failed | **held in part:** movers keep less of them, but the same goes for run stops |
