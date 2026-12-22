# Retro 14's dreams, as they will be tested

Rewritten after the blind read (`scores.md`), before any test. `opus.md` holds the first versions.

## I1070 · Smooth ranges for a back's workload: closed

The fix already exists (F492); the open job is putting it in the shipped code.

## I1071 · lens a · Efficiency earns work on defense too

- **Claim:** A pass rusher's pressures per dropback, shrunk and pooled over three seasons, raise the forecast of his share of defensive snaps next season, as pooled efficiency did for receivers' and backs' work (F885).
- **Data:** Participation (dropbacks on the field), PFR pressures, snap counts and contracts, 2018-2024. Defensive linemen and outside linebackers with 150+ dropbacks on the field last season; test seasons 2021-2024, walk-forward. No snaps next season counts as a share of 0.
- **Pass rule:** Squared error of next-season snap share, beside last season's share, sacks, age, draft pick, position, a team-change flag and guaranteed money from deals signed in an earlier year: 90% interval by player above zero and a gain of 0.5% or more. Second outcome: next-season sacks per game.
- **Null and planted check:** 19 copies with the pressure rate shuffled among players of the same position and last-season snap-share fifth. Planted: +3 points of next-season share per standard deviation of the rate; must come back within 1 point.
- **Odds:** 40%. Middle +0.7% of squared error (80% -0.4% to +2.2%)
- **Home:** D14

## I1072 · Late games on dead teams teach us less: closed

Too few games to see an effect, even if it is real.

## I1073 · lens b · A missing cornerback moves the ball, he doesn't cost yards

- **Claim:** A missing starting defensive back didn't raise passing yards allowed (I942). Instead the offense throws to a different place: the opposing wide receivers' share of targets rises, at the expense of tight ends and backs.
- **Data:** Snap counts, weekly rosters' game-day inactives and play-by-play, 2019-2024 (inactives aren't marked before 2019). A starting cornerback is one with 70%+ of snaps in each of his last four games; injured reserve counts as out for his first two missed games.
- **Pass rule:** Opposing wide receivers' target share over expected (their own active receivers' last-8 shares and the defense's last-8 share allowed) is higher with a starting cornerback out, 90% interval by defense-season above zero. Second outcome: opposing wide receivers' yards on the yardstick.
- **Null and planted check:** 19 copies moving each absence to another game of the same defense and season. Planted: +1 point of wide receiver share in absence games; must come back within 0.5, or the test is closed as unable to see it.
- **Odds:** 30%. Middle +0.5 points of share (80% -0.5 to +1.6)
- **Home:** D14

## I1074 · lens c · The coach's nerve is the kicker's workload

- **Claim:** A head coach's fourth-down go rate over expected, which stays with him (F385), adds to the closing total when forecasting how many field goals his kicker tries next game.
- **Data:** Play-by-play, schedules (coaches, closing lines), 2010-2024. Go rate over expected on fourth downs in field goal range only (opponent's 38 or closer), from earlier games, pulled toward the league.
- **Pass rule:** Poisson error of next-game field goal attempts, beside the closing team total, the spread and the kicker's last-8 attempts, walk-forward 2016-2024: 90% interval by game above zero and a gain of 0.1% or more. Second outcome: the kicker's fantasy points.
- **Null and planted check:** 19 copies giving each coach another coach's rate from the same season. Planted: -0.06 attempts a game per standard deviation of the rate; must come back within 0.03.
- **Odds:** 40%. Middle +0.2% of Poisson error (80% -0.1% to +0.7%)
- **Home:** kicker-dst's build

## I1075 · lens d · Siblings: two receivers, one quarterback

- **Claim:** Geneticists compare siblings because they share a home. Two receivers with the same quarterback in the same season share his arm, so a receiver's catches over expected minus his teammates' is a cleaner read of his own skill than the raw number.
- **Data:** PCF's walk-forward completion expectation, 2016-2024. Wide receivers with 40+ targets in both seasons whose main quarterback changed, whether or not they moved, with a teammate at 40+ from the same quarterback the first season. Movers are a subgroup, reported only.
- **Pass rule:** The sibling difference forecasts next season's catches over expected better than his raw number and his plain catch rate do, each shrunk by its own constant (squared error, 90% interval by player above zero). Second outcome: next-season yards per target.
- **Null and planted check:** 19 copies taking the teammates' average from a random other team that season. Planted in simulated catches on the real targets: a receiver skill of 3 points and a quarterback effect of 3 points; the sibling difference must win there, or the test is closed as unable to see it.
- **Odds:** 25%. Middle +0.4% of squared error (80% -1.5% to +2.5%)
- **Home:** D14

## I1076 · lens e · Is target share his, or was it promised to him?

- **Claim:** We say target share belongs to the receiver because movers keep it (F1). But a team signs a receiver for a planned role: pay his past doesn't explain says something more about the share he'll get.
- **Data:** Play-by-play, rosters and OverTheCap contracts, 2016-2024. Receivers and tight ends with 40+ targets who changed teams on a new contract signed that year with the new team (extensions and traded players on old deals are left out).
- **Pass rule:** Regress his new pay on his old share, age, position and old yards per target; the leftover is pay his past doesn't explain. F1 needs a second half if the leftover adds to old share in forecasting his new share: 90% interval by player above zero. Second outcome: target depth, which should not move.
- **Null and planted check:** 19 copies shuffling the leftover among movers of the same position. Planted: +2 points of new share per standard deviation of leftover pay; must come back within 1.
- **Odds:** 45%. Middle +1.2 points of share per standard deviation (80% -0.3 to +3.0)
- **Home:** D14

## I1077 · lens f · The opening script is the play-caller's signature

- **Claim:** Coaches script their first plays. How much better an offense does on its first two drives than on the rest of the game repeats, and it goes with the head coach rather than staying with the team.
- **Data:** Play-by-play, 1999-2024, over a situation expectation fit on earlier seasons. Coaches with 4+ seasons as head coach; each coach's seasons split into odd and even.
- **Pass rule:** Opening edge (first two drives minus the rest) in a coach's odd seasons forecasts his even seasons, 90% interval by coach above zero, beside the same split for his team's other coaches. Second outcome: the opening drives' own EPA next season beside the team's rating.
- **Null and planted check:** 19 copies choosing two random drives a game as the opening ones. Planted: a coach effect with a spread of 0.03 EPA a play on opening drives; the split halves must rise above every copy, or the test is closed as unable to see it.
- **Odds:** 10%. Middle r 0.05 (80% -0.15 to +0.25)
- **Home:** D14

## I1078 · lens g · Two sites price the same man

- **Claim:** DraftKings and FanDuel set salaries separately. Where they disagree on a player, after allowing for their different scoring, the gap says something neither price says alone: FanDuel's price adds to DraftKings' own when forecasting his points.
- **Data:** RotoGuru salaries for both sites, 2014-2021 (0 or blank is missing), nflverse player stats and closing lines. Quarterbacks, backs, receivers and tight ends priced on both sites.
- **Pass rule:** Squared error of DraftKings points, FanDuel's salary added to DraftKings' salary, his last-8 DraftKings points and the closing team total, by position, walk-forward 2016-2021: 90% interval by player above zero and a gain of 0.2% or more. Second outcome: the same beside our fantasy projection, 2020-2021.
- **Null and planted check:** 19 copies swapping FanDuel salaries among players of the same position, week and DraftKings price band. Planted: +0.4 DraftKings points per $500 of the scaled gap; must come back within 0.2.
- **Odds:** 45%. Middle +0.3% of squared error (80% 0% to +0.9%)
- **Home:** outcome-distributions' build
