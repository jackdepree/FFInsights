# The rules for H347 to H350

2026-12-25, before anything is measured. The claims are in [`KICKOFF.md`](KICKOFF.md) and [`HUNCHES.md`](../HUNCHES.md). Definitions, players, floors, centring and resampling are [`picks/METHOD.md`](picks/METHOD.md)'s, unless changed here. 2016-2024 only; 2025 is never opened. A change after step 1 below is written here with its date and reason.

**Shared:** every number is centred on position and season, then put in standard deviations. Weights are from a linear regression. Intervals are 90%, from 2,000 draws of whole players. **Held:** as each test says. **Failed:** the interval's top is below zero, or below 0.05 standard deviations when the planted check shows a real effect of 0.10 would have been found at least 80% of the time. **Unclear:** the rest.

## H347: cushion is the scheme's and the alignment's (CEO 40%)
**Movers, WR and TE.** His cushion on the new team, from (a) his own cushion last season, (b) the new team's *other* receivers' cushion this season, weighted by targets, his own targets left out. The same for separation.
**Held if both are clear:** on cushion, (b)'s weight is above (a)'s; and that gap is larger on cushion than on separation.
**Beside:**
- (b) measured the season *before* he arrived, which can't be moved by him or by shared opponents.
- The zone and man coverage he faced, and target depth. **We have no free data on where he lined up,** so target depth only hints at alignment.
- His old *separation* forecasting his new cushion: the other way to read "rather than separation".
- Both weights corrected for noise: a team average is steadier than one man's number, which favours (b). Say if the call depends on it.

## H348: a rusher's tackles are big plays that nearly happened (CEO 30%)
**Rushers, back-to-back seasons, 2018-2024.** *Big plays:* sacks plus tackles for loss that aren't sacks, per defensive snap. *Other tackles:* every other tackle, per defensive snap; *near* if the play gained 0 to 2 yards, *far* if more. Next season's big plays from this season's big plays, pressure rate and other tackles.
**Held if both are clear:** other tackles add; and near tackles add more than far ones.
**Beside:** the plainer reading, that tackles just happen more often. Thin his tackles at random until they're as rare as sacks, and see how well they then carry to a new team (100 thinnings). Also run and pass plays apart, and linemen and edge apart.

## H349: target share tells next season's receptions per pass play (CEO 20%)
**WR and TE, back-to-back seasons, same team or not.** *Receptions per pass play:* catches per dropback he was on the field for. *Target share:* his targets over his team's, in games he played. Floor: 200+ dropbacks on the field in both seasons, **not** a target floor, since that would pick players by the very thing being tested.
**Held if** target share has a weight clear above zero beyond his own past receptions per pass play.
**Beside:** the plain correlation, against the one from his own past (the everyday reading of "predicts"); the gain in squared error, each season forecast from the others; targets per pass play in the base, which asks if the *share* adds anything beyond being thrown to; running backs; movers.

## H350: QB hit rate tells next season's sack rate (CEO 20%)
**Rushers, back-to-back seasons, 2018-2024.** Both per pass-play snap. Hits include sacks; with past sacks in the regression, the weight on hits is the same as for hits without sacks. Report the sacks-out version so nobody has to take that on trust.
**Held if** hit rate has a weight clear above zero beyond his own past sack rate.
**Beside:** the plain correlations; the gain in squared error, each season forecast from the others; pressure rate in the base; linemen and edge apart, since F49 found that outside linebackers' pressures mostly say who rushes; team defenses.

## What was seen before
F1121 and F1123 (cushion, target share, sacks, tackles for loss and tackles on a new team); N10b (cushion "leans team"); F112 (linemen's pressures forecast next season's sacks) and F49 (outside linebackers' mostly don't, among rushers). F112 makes H350 likely for linemen. None of the four tests themselves has been run.

## Checks before the real numbers
- **Planted:** on the real players and sample sizes, with each stat's real noise, plant nothing, 0.10 and 0.20. How often is each test fooled (about 5%), and how often does it find it?
- **Shuffled:** the tested column swapped among players of the same position and season gives weights near zero.
- **Known number:** the mover correlations for cushion (0.11) and tackles (0.41) come out as before.

## The order
1. Definitions and code committed; counts only.
2. Checks run and committed.
3. The real numbers, once. Then the report.

**Four tests:** with none true, about one in five chances of at least one lucky "held". Every result is reported.

**A forecast isn't a cause.** H348 says *why* tackles carry. Passing both parts would fit the CEO's story, not prove it.
