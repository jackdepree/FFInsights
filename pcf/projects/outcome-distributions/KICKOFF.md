# Kickoff: outcome distributions (`outcome-distributions`)

**Date:** 2026-12-21 · **Picked by the CEO** (2026-12-21: "let us do outcome-distributions next"; retro 13's pitch M) · **Registry:** `idea` · **Layer:** 2 (a composite) · **Cadence:** in_season

## The question

For every player and stat that PCF forecasts next week, what is the **whole range of outcomes**, not just the middle: the floor, the ceiling, the chance of a dud and the chance of a boom? And do those ranges **hold**: do 80% ranges catch 80% of outcomes, for every kind of player and week? Today every expert makes its own ranges, mostly from its own past misses. Retro 13's P40 says Claude's ranges and the betting board's run narrow, and fantasy-projections v1 skipped this expert as a dependency.

## The usual way

Professionals get distributions three ways:
- **Monte Carlo simulation** of the game, by play or by drive: draw the team's plays, each player's share and each play's result many times, and read the spread of totals. This gives teammate correlations for free (a QB and his WR1 boom together).
- **Distributional regression:** fit the quantiles or a parametric shape (normal, gamma, negative binomial for counts, zero-inflated for players who may not get the ball) directly on past outcomes, with inputs for the player and the game. NGBoost and quantile forests are the machine-learning versions.
- **Reading the market:** prop lines give the median, and their prices (where we have them) give the spread. DFS sites publish floor and ceiling percentiles.

Ranges are judged by **calibration** (does the 80% range catch 80%, in every slice) and by **sharpness** (narrower is better once calibrated). The range score does both at once.

## Two analogies

1. **Weather ensembles.** A forecast office runs its model 50 times from slightly different starting points and reads the spread. A raw ensemble is too confident, so they calibrate it on past misses (the rank histogram: did the truth land in the middle of the ensemble as often as it should?). An ensemble also shows *which* days are uncertain, not only how uncertain the average day is.
2. **Portfolio risk.** Each player is an asset. A risk desk models each asset's volatility (which clusters: a wild week is followed by wild weeks), the fat tails (rare big days carry the totals), and the correlation between assets (teammates move together, opponents against). Value-at-risk is a floor; the expected shortfall below it is how bad a dud is.

## The data menu (W30)

Plain facts, no ideas.

| Source | What it has | Years | Level | Known before kickoff? |
|---|---|---|---|---|
| **The experts' walk-forward histories** (`history_runs` in the registry) | Each built expert's forecast for every past row, made from earlier data only; many already carry q10, q50, q90 (crude-forecaster, player-opportunity, td-expert, availability, war, stabilization's rates) | 2016-2024 (2019-2024 for some); 2025 vault closed | player-game, team-game, player-season | yes, by construction |
| **fantasy-projections' ranges** (exploration) | Walk-forward residual quantiles by position and volume tier; 80% coverage 82% | 2022-2024 | player-game | yes |
| **nflverse weekly stats** (`player_stats`) | Every player's actual stat line: passing, rushing, receiving, TDs, fumbles, 2-pt, fantasy points | 1999-2024 (2025 vault) | player-game | no (outcomes) |
| **Play-by-play** | Every play's yards, EPA, success, touchdown, players involved | 1999-2024 | play | no (outcomes); summaries of past plays yes |
| **Participation and snaps** | Who was on the field; snap shares | snaps 2012 on; on-field 2016 on | player-game, play | past weeks yes |
| **Injury reports and availability** | Status, practice, the health-state chain (F72) | 2009 on | player-week | yes (Friday) |
| **ECR** | Rank, best, worst and the experts' spread (`ecr_sd`) | weekly 2021 on; Saturday 2022-2024 | player-week | yes |
| **Game lines** (ESPN, nflverse) | Open and closing spread and total | nflverse 1999 on; ESPN open/close 2022 on | game | the opener yes; the close at kickoff |
| **Player props** (ESPN, The Odds API) | Open and current prop lines; ESPN has **no prices**, The Odds API has prices (FanDuel, anytime TD) | ESPN 2022 on (deep from 2024); The Odds API from 2026-10-28 | player-game | yes |
| **Findings on spread** | Poisson works for 1+ TDs, not 2+ (F67); rest-of-season TDs wider than Poisson (F70); rate ranges hold once scaled on earlier misses (F117, F127) | | | |

**What free data can't see:** the price on most props before 2026-10-28, so a market *distribution* (not just a median) exists only for this season; teammate correlations from the market (no same-game-parlay prices); practice reports' detail beyond the status; anything inside the game as it happens (live prediction is a non-goal).

**Depends on, unbuilt:** `game-simulator` (the registry lists it as a dependency). A v1 can skip it, as fantasy-projections v1 skipped this expert, or be the first piece of it.

## Ids

This project's ids start at **H277** and **I1014** (above `pcf/fantasy-projections`' H276 and I1013, W36).

## Claude's ideas

The CEO asked for these before giving hunches (2026-12-21: "Start with your ideas and then I will add my hunches"), so the hunches that follow were given with them in view. The retro should know that.

**What the record says first: changing a player's width has mostly failed.**
- His own past spread and role: -1.75% (I996, on `pcf/fantasy-projections`); archetypes failed too (H271).
- Boom-or-bust repeats for backs and receivers but didn't improve the range (H55).
- A wild week doesn't widen the next one for team or rushing yards (F932, night batch D13, on `claude/d13-sonnet-b-613143`, not merged).
- Weather doesn't change a total's width (F156).
- Position-and-tier ranges already hold 82%.

So most of these ideas look at what one player's width can't show: players together, doubtful roles, the shape and the far tail.

| # | Idea | Odds | Expected (80% range), range score unless said |
|---|---|---|---|
| I1014 | **Teammates tied together** (analogy 2): draw a QB and his receivers jointly, from how their past misses moved together, instead of one at a time | 80% | +2.0% (80% +0.3% to +4.5%) |
| I1015 | **Opponents tied together:** both QBs (and a QB with the other side's top receiver) boom in the same games, beyond what the game total already says | 45% | +0.3% (80% -0.3% to +1.0%) |
| I1016 | **A blend of scenarios where his role is in doubt:** full role, part role or out, each with its own range, weighted by its chance, instead of one wide range | 45% | +1.0% on those rows (80% -0.8% to +3.0%) |
| I1017 | **Touchdown-dependent players have a different shape:** at the same projection, more points from expected touchdowns means a lower floor and a higher ceiling | 50% | +0.4% (80% -0.1% to +1.0%) |
| I1018 | **A smooth curve for the far tail** (the 95th and 99th percentiles, which DFS and best ball pay for), as flood engineers do for rare floods, instead of counting the few past booms | 35% | +0.4% of the tail score (80% -0.8% to +1.8%) |
| I1019 | **Simulated stat lines:** ranges built from drawn volume, then yards, then touchdowns, against ranges read off past misses | 30% | -0.2% on points (80% -1.5% to +0.8%) |
| I1020 | **The spread moves the shape, not only the middle:** at the same projection, a back on a big underdog has a lower floor, and passing on that side a higher ceiling | 30% | +0.15% (80% -0.1% to +0.6%) |

How each is tested is in [`IDEAS.md`](../IDEAS.md).

**Already homed elsewhere, not repeated here:** the experts' disagreement as a sign of a wide range (H269's pays test, the fantasy-projections build); a passer's own usual miss size (I983, from D13, 50%).

**Tempting but bad:** a boom-or-bust rating per player that widens his range. It repeats, so it looks right, but the tests above say it adds nothing once his position and volume are in.

## The CEO's hunches (2026-12-21)

Given after Claude's ideas. Word for word, with the full tests, in [`HUNCHES.md`](../HUNCHES.md).

| # | Claim | In the CEO's words | CEO | Claude |
|---|---|---|---|---|
| H277 | Roles and archetypes help say who has a high ceiling and who has a high floor | "I am 30% confident that roles and archetypes will contribute to predicting which players are most likely to have high ceilings and high floors." | 30% | 20% |
| H278 | Some roles on a team move opposite ways: when one is high, the other is low | "I am 40% confident that some roles will have inverse relationships between them, as one has a high ceiling or volume the other will have a low ceiling and low volume." | 40% | 75% |
| H279 | Some receivers stay steady because the game script hedges them: a touchdown when the team wins, extra yards when it trails | "I am 15% confident that some receivers will have a stable ceiling and floor even when considering the fact that a touchdown adds so many points, this could be the case when a rusher has consistently high volume and the team success spills over to him through a touchdown but when the team fails they then throw the ball so many times in order to catch up in the game and then he will observe higher yardage without a touchdown." | 15% | 10% |
| H280 | A dominant day by a team's own defense gives its running back more work | "I am 60% confident that an overwhelming performance by one's own defense with strengthen the running back's volume." | 60% | 85% |
| H281 | Some offense-and-defense role pairings change how spread out a player's outcomes are without changing his average | "I am 15% confident that there are interaction effects between offensive and defensive roles that predict the spread and variance of outcomes without actually predicting the observed outcome, simply just the floor and ceiling." | 15% | 7% |
| H282 | How an offense's own pieces combine explains ceilings and floors | "I am 35% confident that there are interaction effects within an offense that explain ceilings and floors." | 35% | 20% |
| H283 | Clean each past week with the other side of the offense: predict the run game from the passing, and use the miss to set next week's floor and ceiling | "I am 25% confident that using confounding information to de-noise or estimate the average for a given week will help to shrink the ceiling and floor projections for the upcoming week; what I mean to say is that if we use passing efficiency to predict the volume and efficiency of the same team's running game then we can measure the margin between the expected performance and observed to then predict the future week's ceiling and floor." | 25% | 20% |

**Plain twins and side bets (Claude's ideas):**

| # | Idea | Odds |
|---|---|---|
| I1021 | **H279's plain twin: any receiver's points can be hedged by the game script** (no high-volume back needed): how his past points moved with the final margin sets his width | 15%. Middle 0.0% (80% -0.3% to +0.4%) |
| I1022 | **H280's forecast twin: the defense's strength before kickoff lifts the back's volume** beyond the spread: his carries' q50 and q90 | 20%. Middle +0.1% (80% -0.1% to +0.5%) |
| I1023 | **H281's plain twin: the opposing defense's mix of roles changes the width at all,** without pairing | 12%. Middle 0.0% (80% -0.2% to +0.3%) |
| I1024 | **H282's plain twin: teammates' roles, simply added, change a player's floor and ceiling** | 25%. Middle +0.1% (80% -0.2% to +0.5%) |

**H279, clarified before any test** (the CEO, 2026-12-21): "H279 test both but I meant that the receiver is steady because his efficiency gains when his team plays well but his volume gains when his team plays poorly." Claude's odds on it move from 10% to 20%. The back's version is I1027.

## What we expect

**A weather office's flood desk.** The fantasy-projections model is the daily forecast: it says how much rain to expect. This expert doesn't redo that forecast. It says how bad the bad days get, and which rivers rise together.

- **It reads** fantasy-projections' middle, position-and-tier ranges, the role table and the game lines. **It feeds** start/sit, DFS and best ball, the props board and later the game simulator.
- **One river's range is hard to improve.** Position and volume already hold 82%, so H277, H279, H281, H282 and H283 should come in small or tied.
- **Rivers rising together is where the gain should be:** H278 and I1014, a real tie worth a few percent on pairs and nothing on single players.
- **H280 should be plainly true and mostly priced:** a dominant defense means carries, but the spread already knows which defenses are good.

## What the project is judged on

The CEO, 2026-12-21: "I think the main two tests should be to contribute to beating ecr and to optimize dfs and best ball."

| # | Main test | Claude's odds |
|---|---|---|
| I1025 | **Main test 1: better ranges help beat ECR.** The winning shapes from this exploration, put on fantasy-projections' forecasts, improve them against the ECR bar. Half-PPR range score, 2022-2024, on fantasy-projections' yardstick rows, for its ECR-free track (R1) and its ECR track (the I992 blend), split into q10, q50 and q90. The ECR bar gets the same new ranges, so it isn't beaten only for having plain ones | 30% that either track gains with the interval clear against the bar with the same ranges. Middle +0.1% (80% -0.3% to +0.5%) |
| I1026 | **Main test 2: tied draws build better DFS and best-ball lineups** than independent draws. Lineups picked for their chance of a top score, tied against independent, same players, prices and single-player ranges. No free salary history, so a player's price comes from his ECR rank (a stand-in). Scored on how often the picked lineup clears the bar the top 1% of random valid lineups reached, and on the range score of lineup totals | 45% that picked lineups clear the bar more often, interval above zero. Middle +10% relative (80% -10% to +45%) |

**One limit, stated up front:** ECR ranks players one at a time, so tying teammates together (H278, I1014, I1015) can't help main test 1. Only the single-player hunches and ideas can. Ties serve main test 2.

**Two stand-ins in main test 2.** We hold no DFS salaries or contest results, so prices come from ECR ranks, and the bar comes from random valid lineups, not real opponents. It can show that one way of building lineups beats another. It can't show a profit.

## The exploration plan (go given by the CEO, 2026-12-21)

A Sonnet 5.6 session, on its own branch. Report in `EXPLORATION.md`, scripts in `explore/`. The 2025 vault stays closed. Every fit uses earlier weeks or seasons only. Yardstick rows, seasons (2022-2024) and intervals (90%, resampling weeks) are fantasy-projections'.

1. **Reproduce the starting point:** R1, the blend and the ECR bar at their reported range scores, with 80% coverage by position and tier. Stop and report if they don't match.
2. **The noise ceiling.** How much of the range score could any change of width or shape win: a hindsight width by player, and the fit noise. Then the same for pairs: the most that tying could win.
3. **Ties (serve DFS):** H278, I1014, I1015.
4. **Script:** H280 with its causal design, I1022, then H279, I1021, I1027.
5. **Shapes:** I1017, I1018, I1020, I1016, I1019.
6. **Roles and combinations:** H277, H281 with I1023, H282 with I1024.
7. **Cleaned history:** H283.
8. **The two main tests,** I1025 and I1026, using only the pieces that passed. Pieces are chosen on 2022-2023 and the main tests are reported on 2024 alone as well as on all three seasons, since choosing and scoring on the same weeks flatters the result.

**Rules for every test:** a planted effect first (W37); 19 shuffled copies; the gain per season; coverage 75-85% beside any range-score gain; the obvious input beside each new one. H282's combinations and H281's pairings are named in the file before they are run, and the number tried is reported.

New ideas start at I1028, hunches at H284, findings above every open branch.

## The strategy chat's review of the exploration (2026-12-21)

The exploration is on `claude/od-explore-41bfcf` (`EXPLORATION.md` there), not merged. The code was read: fits use earlier weeks only, ties leave each player's own range unchanged, the lineup rules were committed before scoring, and H283's re-planted check changed the plant, not the test. The proposed verdicts stand. Two things the report undersells:

1. **R1's tie with ECR leaned on the bar's coarse ranges.** With the old ranges, R1 was +1.39% on the floor (q10) but -0.58% on the middle (q50) and -0.36% on the ceiling (-0.16% overall, a tie). Give both the smooth ranges and R1 is -0.79% (-1.33 to -0.31): behind, not tied. This bears on `fantasy-projections`: its ECR-free track ships if it *matches* ECR, and the answer now depends on which ranges the bar carries. The build's other gains (the opener, the net) aren't in this R1. The CEO decides the bar.
2. **The lineup test barely offered stacks.** Of the 20,000 random lineups a week, 16% held a QB with one of his receivers, 1.0% a QB with two or more, and 2.2% a stack plus an opponent (every fourth week checked). Tying can't pick stacks that aren't there. So I1026 is untested in the form that matters, not a lean against ties. I1030 should build stacks on purpose, and find its planted effect first.

Also: H279's "no receiver keeps it" rests on slopes from a few games per half, with no planted check on the repeat itself, so a small personal trait isn't ruled out ("unclear" is right). H280's clean number is +0.9 carries after halftime; the +2.3 includes the first half, when the defense and the carries happen together.

## The CEO's decisions after the exploration (2026-12-22)

1. **The ECR bar is the strongest one:** "We should try to beat the strongest version of ecr." Every ECR comparison gives ECR's forecast the best ranges we have, the same as ours. `fantasy-projections`' brief is amended to match.
2. **A second round on DFS:** "Yes run a short second round of dfs."
3. **Ranges for lesser-known players:** "Yes better ranges for lesser-known players if worth shipping." Claude's proposed test for "worth shipping", for the brief: a clear gain below the top 30 on seasons the split wasn't chosen on (I1031), 80% ranges holding 75-85%, and no loss in the top 30.
4. **The CEO's stacking habit:** "I tend to stack a qb with their tight end." It's a habit, not a claim, so it isn't a hunch row. The contest type wasn't answered, so both are scored: big tournaments (top 1%) first, head-to-head (beating the middle lineup) second.
5. H277-H283 are closed as proposed.

## Round two: the DFS plan (2026-12-22)

**The question:** does knowing that teammates boom together lead to better lineups, once stacks are really on offer? Round one couldn't say: few stacks in the pool, 20 picks a week scored hit or miss, and a planted effect it missed.

**Rules for every step:** 2022-2024 only, the vault stays closed, walk-forward fits, ties and price stand-in as in round one, no new data source. 90% intervals resample weeks. Every rule below is written into `EXPLORATION.md` and committed before any real score is read.

1. **Matched swaps (I1055), the main test.** Take a lineup holding a QB and one of his receivers. Swap that receiver for one of the same position from another game, with the nearest price and projection. Everything else stays. Score both on the chance of landing in the week's top 1%, and on beating the week's middle lineup. Many lineups a week, averaged within the week. Mean points must come out level, or the match is bad.
2. **Power first.** Before the real answer is read: plant a shared team passing shock of a stated size in the real scores and find it; find nothing with shuffled teammates. Report the smallest effect the test can see. If it can't see +15% relative, say so and widen the target (top 5%) before reading the real result, not after.
3. **What stacks offer (I1057).** With power shown: one receiver, two receivers, and a stack plus an opposing receiver, each against its own matched swap.
4. **Does our model pick better lineups (I1030, I1026)?** A pool built on purpose: a quarter each of no stack, QB plus one, QB plus two, and a stack plus an opponent, the same valid-lineup rules. Pick by tied draws and by independent draws; score each pick's percentile and top-1% rate against a field that isn't the picking pool. Report against a plain rule too: always stack the QB with his best receiver, then pick by projection. **A tie goes to the plain rule.**
5. **Best ball, small:** the same swap on rosters (a QB with his teammate against an unrelated one), scored by the best weekly lineup.
6. **Held back: tight end against WR1 (I1056).** Don't run it or print its split until the strategy chat says the CEO's confidence is in. Pool the positions in steps 1-5.

**Time box:** one session. **Done means:** a "Round two" section in `EXPLORATION.md` with results per season, the power check, the case against and a go or no-go for a lineup tool in v1; idea rows closed or updated; everything committed on the session's branch, not merged or pushed.

## The CEO's decisions after round two (2026-12-22)

1. **The plain stacking tool ships in v1:** "Include the simple stacking tool for version 1." Stack the QB with his best receiver, then pick by projection. No tied draws. It's described as a tournament tool, with no claim that it beats a projection list.
2. **Save DFS salaries weekly, if a free source exists:** "Yes, if you can find a free source, we should probably start saving DFS salaries each week. I don't think we need to save too many." Any source still needs the CEO's sign-off first.
3. **A salary model for past weeks:** "we can always like make a simple lasso to predict the salaries on any given week, and then we can base it off of that." It fits on the salaries we collect and fills in the weeks we don't have. It replaces round one's price curve when it beats it on held-out weeks.
4. **How the CEO stacks:** a QB expected to have a good day (a bad defense) or a low salary, with his own tight end, "usually a cheap one because not every team has a star tight end". Not yet a hunch: the CEO's confidence is being asked for. The claim to test would be that cheap tight ends carry the stack's gain.
5. H285 is closed as held.

## Free DFS salary sources, checked 2026-12-22 (none signed off yet)

| Source | What it has | Allowed? |
|---|---|---|
| **DraftKings' own feed** (`api.draftkings.com`, no key) | This week's salaries | **No.** Its daily fantasy terms (updated 2026-06-30) bar automated means "to obtain, collect or access any information on the Website ... for any purpose". Not built |
| **FanDuel** | This week's salaries | Its trust page bars unauthorized scripts; the terms weren't read in full. Treated as no |
| **RotoGuru** (`rotoguru1.com`, DraftKings, FanDuel and Yahoo) | Past salaries by player and week. Sampled for DraftKings: week 5 of 2014, 2018, 2020 and 2021 return about 370-440 players each; 2022 to 2026 return nothing | A one-time research download fits rule b. The site is copyrighted, so the data stays out of git. No terms page was read. **Needs the CEO's sign-off** |
| Saving a week's salaries by hand from the contest site | Current weeks | No script involved, but rule b bars recurring manual downloads, so it needs the CEO's exception |

**What this allows:** the CEO's salary lasso can be fit on real 2019-2021 salaries (projection, ECR rank where we have it, last week's salary, position) and tested on held-out weeks. It then stands in for salaries in 2022-2024. Its weak point is that it can't see how DraftKings' pricing has changed since 2021; a few recent weeks would check that.

## Salaries: the CEO's sign-off (2026-12-22)

- **RotoGuru, one-time download:** "Yes, use Roto Guru as a one-time download." Fetched in full 2026-12-22 (every week of 2014-2021; the site dropped the first run, so it was resumed at one page every 4 seconds; treat a salary of 0 or blank as missing) by `explore/fetch_rotoguru.py` into `data/raw/rotoguru/` (gitignored, never published).
- **Recent salaries, saved by hand for a few weeks:** "Yeah, I can save a DraftKings salary for a little bit." The CEO's exception to rule b's "no recurring manual downloads", for a few weeks only. The file is `data/dfs_salaries/draftkings_salaries.xlsx` (gitignored). It checks the salary model against today's prices.
- New hunches H286 (cheap tight ends, 35%) and H287 (the QB's good day; confidence asked for).
