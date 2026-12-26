# H347 to H350: definitions, sources and code

2026-12-25. Written and committed before any weight or correlation of the four tests was computed. It fills in [`../RULES_H347_H350.md`](../RULES_H347_H350.md). Code: [`links_build.py`](links_build.py) (rows), [`links_stats.py`](links_stats.py) (weights and calls), [`links_checks.py`](links_checks.py), [`links_run.py`](links_run.py). Loading, main team, "games he played", position groups, floors, centring, draws (2,000 of whole players, seed 20261225) come from [`../picks/`](../picks/METHOD.md), imported, not edited.

## Shared
- **Data:** built tables, regular season, 2016-2024; a later season stops the build.
- **Centred** on position group and season (the mean over that season's players above the floor), then each column in a regression is divided by its standard deviation **over that regression's rows**. A weight is "standard deviations of next season per one standard deviation of the predictor". The scale is set once, on the real rows, not again in each draw.
- **A second season** is centred with its own position group; if it has none, with the first season's.
- **Interval:** 90%, 5th to 95th percentile. A player's rows are drawn together.
- **Failed** also needs a top below +0.05 to count only where the planted check finds a real 0.10 at least 80% of the time, per part.
- **A hunch with two parts:** held only if both parts are held; failed if either part is failed; else unclear.

## H347: cushion
- **Rows:** WR and TE who changed main team, 30+ targets in both seasons (the picks list's floor), with cushion and separation in both.
- **His own (a):** his target-weighted Next Gen Stats cushion, old team, season s.
- **The new team's others (b):** the new team's other WR and TE in season s+1. Each of their weekly rows has its position's season mean taken off first, then they are averaged weighted by targets. His own rows are left out. All of that team's games count, also ones he missed. Running backs are left out: they line up too differently.
- **Outcome:** his cushion on the new team in s+1. Separation the same way.
- **Part 1:** (b)'s weight minus (a)'s, on cushion. **Part 2:** that gap on cushion minus that gap on separation, same draws.
- **Before he arrived:** (b) built from the new team's season s.
- **Coverage:** share of man among his on-field dropbacks charted man or zone, season s+1 (2018 on). **Depth:** his air yards per target in s+1. Both centred on his new position and season. The weights with them are shown beside the weights without them on the same rows.
- **Noise correction:** each of (a) and (b) is rebuilt from odd weeks and from even weeks; their correlation across the rows, stepped up to a full season (2r / (1 + r)), is its reliability. Corrected weights are (R − diag(1 − reliability))⁻¹ r. Shown per observed and per true standard deviation. The reliabilities are held fixed across draws.

## H348: tackles
- **Rows:** the picks list's rushers (interior line and edge, 150+ pass-play snaps both seasons, outside linebackers who rushed in the first), back-to-back 2018-2024, movers and stayers.
- **Big plays:** (sacks, a half sack 0.5, + tackles for loss on plays that aren't sacks) per defensive snap.
- **Other tackles:** every solo or assisted tackle on a run or pass play where he got neither a sack nor a tackle for loss, per defensive snap. Sack plays are out altogether.
- **Near:** the play gained 2 yards or less. **Far:** 3 or more. **Change, 2026-12-25, before any number:** the rules say near is 0 to 2 yards; about 2% of other tackles lost yards but carried no tackle-for-loss credit (mostly shared ones). They are counted as near, so near and far add up to "other".
- **Pressure rate:** PFR pressures per pass-play snap.
- **Part 1:** next big plays from big plays, pressure rate, other tackles: the weight on other. **Part 2:** other split into near and far: near's weight minus far's.
- **Thinning:** each player-season's count of all tackles (the picks "tackles", which carried 0.41) is thinned binomially with his group's sacks over tackles, 100 times; each time the mover correlation is taken. Other tackles, sacks, tackles for loss and big plays unthinned are shown on the same moves.
- **Run and pass:** a pass play is a dropback (scrambles included); everything else is a run.
- **Added here, before any number:** near minus far per single tackle, since far tackles are more common and more spread out than near ones.

## H349: target share
- **Rows:** WR and TE, back-to-back, 200+ dropbacks on the field (main team) in both seasons. **No target floor:** a player with no targets is in, with share 0. Same team or not.
- **Receptions per pass play:** catches on dropbacks he was on the field for, over those dropbacks. **Target share:** his targets over his team's, in games he played. **Targets per pass play:** targets on those dropbacks over them.
- **Regression:** next receptions per pass play on his past one and past target share: the share's weight.
- **Season by season:** for each pair of seasons, both regressions are fit on the other pairs and forecast it; the gain is the share of squared error removed.
- **Running backs:** the same, positions RB and FB, centred among themselves.

## H350: hits and sacks
- **Rows:** as H348.
- **Sack rate:** sacks (half 0.5) per pass-play snap. **Hit rate:** plays on which he got a QB hit or a sack or half sack, per pass-play snap. **Change, 2026-12-25, before any number:** the rules say hits include sacks, but play-by-play gives no hit credit on about 6% of sacks, so a sack is counted as a hit by construction. The picks version (hit credit only) is shown beside.
- **Hits without sacks:** hit credit on a play where he got no sack or half sack. In standard deviations its weight differs from the deciding one by the two columns' spread; in raw units a sack counted as a full hit keeps the identity the rules describe, except for half sacks.
- **Team defenses:** hit and sack rate per dropback faced, any player, 2018-2024 back-to-back, centred on season; whole teams are drawn.

## The planted check
Real players, rows and predictors (so each stat keeps its real noise and they go together as they do), made-up outcomes: fixed weights on the untested predictors (see `MODELS` in [`links_checks.py`](links_checks.py)), the tested one 0, 0.10 or 0.20, and errors partly (20%) shared by a player's rows, with H347's cushion and separation errors correlated as past cushion and separation are. 1,000 made-up leagues each. H348's two parts are also planted each on their own; those are the "found" rates its calls use. The same errors are used at every size.

## Shuffled and known number
- **Shuffled:** the tested column swapped between rows of the same position group (H347: the new one) and season, never his own, 500 times.
- **Known number:** cushion and tackles mover correlations by the picks code: 0.11 and 0.41.
