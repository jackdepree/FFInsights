# referee-crews: exploration (2026-12-07)

> **GO by the rule, but nothing pays.** There is signal: a crew's flag rate repeats a little (r 0.26 season to season), its offensive-holding rate more (0.32; 0.56 within a season), and its raw rate adds about 1% to a forecast of its next game's flags. **But nothing a crew does moves the game:** no crew rate adds to next game's total, yards a play, team yards or receivers' yards, and teams don't visibly react to the calls within a game. Proposed verdicts: H183-H188 all failed (H185 real within a season, H184 and H188 the CEO's sign but not clear). I414, I585 and I593 killed.

Scripts: [`explore/first_look.py`](explore/first_look.py) (the data, the noise ceiling, I414's repeat, H185, H186), [`explore/second_look.py`](explore/second_look.py) (H183, I593, H184, with placebos), [`explore/third_look.py`](explore/third_look.py) (H187, H188, I414's pay, I585, way 3, the yardstick). Each has its `.txt` output. Pass rules were committed before any run (BRIEF.md, ffefd37). Discovery only; the 2025 vault wasn't read.

## Against the frame (W16: "a crew is like the weather")

The frame expected crews to be real and small, mostly ties on the game, and no reactions within a game. **Two things went against it:**
1. **Smaller than the weather.** The weather pays a little on totals (environment). A crew pays nothing: five of the eleven category rates *hurt* next game's total or yards a play, and none helps.
2. **Crews aren't assigned like coin flips.** Crews with high flag rates work games with lower expected totals (−0.28 points per sd of the crew's rate on Elo's total, −0.44 on environment's) and bigger mismatches. Way 3 needs crew assignment to be unrelated to the game, so it fails its balance rule for the overall flag rate (below).

What matched, in one line each: a crew's rate repeats about 0.26-0.35 (expected 0.3-0.5, just under); reactions within a game are null; crew inputs tie or lose on the yardstick.

## The data

- 2,743 games, 2015-2024. 33 referees by the schedules' name (28 in the officials file, which splits some by id). One game has no crew.
- 12.5 flagged plays a game (sd 4.2). League shifts: 13.2-13.7 a game in 2015-2019, 11.1-11.7 in 2020-2023, 12.8 in 2024. **Every crew rate is taken against its season's mean first:** before that, the season shifts passed for crew habits (split halves 0.44, against 0.22 after).
- A game's flags by kind: offensive holding 2.4, false start 2.2, personal fouls 1.9, offside 1.2, DPI 1.0, defensive holding 0.8, roughing 0.4, OPI 0.3; flags on runs 2.0; on passes 20+ yards downfield 0.1.

## The noise ceiling

How much of a game's flags belongs to its crew (way 1, against each season's mean):

| Rate | Split halves in a season (stepped up) | Season to season |
|---|---|---|
| All flags | 0.22 (0.35) | **+0.26** (90% +0.04 to +0.42) |
| Offensive holding | 0.39 (0.56) | +0.32 (+0.10 to +0.49) |
| Roughing the passer | 0.14 (0.25) | +0.36 (+0.14 to +0.53) |
| Flags on runs | 0.17 (0.29) | +0.19 (−0.00 to +0.37) |
| Defensive holding | 0.11 (0.19) | +0.22 (−0.00 to +0.40) |
| DPI, personal fouls, false start, offside, deep passes | −0.02 to 0.09 | −0.08 to +0.14, all across zero |

- **Hindsight:** a crew's own season mean (this game left out) removes **−3.5%** of a game's flags beyond the two teams' season rates. Even a hindsight crew term doesn't help once the teams are known, because each team's season rate already holds the crews it met.
- **The room is small.** The crew is a weak, partly real trait. Whatever it does to the game has to come through about one flag a game.

## The hunches

| # | The claim | The CEO / Claude | Result | Proposed verdict |
|---|---|---|---|---|
| H183 | After two DPIs a defense plays more zone | 20% / 15% | +0.40 points of zone (90% −1.84 to +2.74), 310 defense-games. The placebos land in the same band (a 2nd defensive holding −1.22, a 2nd offside +2.12). After the 1st DPI: −0.19 | **failed** |
| H184 | After roughing the passer, the QB throws faster | 10% / 10% | −0.018 s (−0.050 to +0.016), 796 offense-games: the CEO's sign, not clear. Placebos +0.023 s (offside) and +0.004 s (holding) | **failed** (the sign right, real unclear) |
| H185 | A team's flags a drive over its referees' average repeat better | 30% / 25% | Season to season (the rule): offense +0.014 of r (−0.003 to +0.031), defense −0.003 (−0.019 to +0.011). Within a season: split halves +0.022 and +0.021, both clear. Way 2's team terms repeat 0.10 (offense) and 0.25 (defense) | **failed by its rule; real within a season** |
| H186 | Crew flags over expected beat raw on the next game's flags | 30% / 40% | Over expected is *worse*: −0.38% (−0.69 to −0.07). The two correlate 0.98, since a crew meets nearly every team; the raw rate adds +1.06% (−0.01 to +2.10) beside the teams | **failed** |
| H187 | Category rates show mixed effects on next game's total and yards a play, beside Elo | 25% / 15% | None of 11 categories helps on either target; 5 clearly hurt (false start −0.36%, offside −0.51%, offensive holding −0.18%, runs −0.24% on the total; OPI −0.44% on yards a play). All together by a lasso inside the walk: +0.17% (−0.42 to +0.79) and +0.03% | **failed** ("mixed" only in that some hurt and none help) |
| H188 | Crews that call fewer personal fouls go with stronger defensive games | 30% / 20% | +0.008 yards a play per sd of the crew's personal-foul rate (−0.018 to +0.033), the CEO's sign, not clear; EPA a play +0.001. Way 3 (balanced, F 11.1): +0.09 yards a play per personal foul the crew causes (−0.19 to +0.41) | **failed** |

**Claude's side notes:**
- **H184's sign** is the one the CEO named, and it's larger than both placebos, but well inside noise. With about 100 roughing calls a season, a real effect of 0.02 s would need about four times the data.
- **H185 within a season:** removing the crews does steady a team's rate inside a season (about +0.02 of r). Across seasons it doesn't, because offense's flag rate doesn't carry over at all (r −0.00); defense's does (+0.35).

## The ideas

- **I414 (a crew owns a game's penalties), killed.** It repeats at r 0.26 (+0.04 to +0.42), under its 0.3 bar (Claude had 75% on 0.3+: wrong). It doesn't pay: −0.11% on the total; +0.054% on team yards, under the shuffled copies' best (+0.058%).
- **I585 (more flags, fewer catches), killed.** On the receiving board: −0.000%.
- **I593 (H183's plain twin: each DPI shifts the coverage), killed.** −0.05 points of zone per DPI (−0.89 to +0.68).

## Way 3: the crew as a natural experiment

- **Balance, the overall flag rate: fails.** A crew's to-date flag rate goes with lower expected totals (−0.28 points per sd on Elo's total, −0.42 to −0.12; −0.44 on environment's) and bigger expected margins (+0.14). Prime time doesn't differ (−0.004). So **by the brief's rule, way 3 is uninformative for the overall rate**. The intervals resample weeks, not crews. With only 17 crews a season, crew-clustered intervals would be wider and might cover zero, so this may be chance. The other possible cause is the league's own assignment.
- **Balance, the personal-foul rate: passes** (all three intervals cover zero). First stage F 11.1, just over the bar. The two-stage estimates cover zero for the total (+2.1 points per caused personal foul, −2.6 to +8.0), yards a play and EPA. Its intervals are wide, as expected from a weak instrument.
- **What it adds:** confirmation that H188's null isn't hidden by "bad teams draw flags". Even taken as caused, the crew's personal fouls don't move the game's offense.

## The yardstick (score_input, 19 shuffled copies)

| Board | flags_crew | pf_crew | hold_off_crew |
|---|---|---|---|
| Team yards, next game | +0.054% (−0.006 to +0.115), copies' best +0.058% | +0.018%, copies +0.530% | +0.071% (+0.013 to +0.133), copies +0.089% |
| Receiving yards, next game | −0.000% | −0.004% | −0.002% |

None counts. Offensive holding on team yards clears zero but not the copies.

## The case against this exploration

- **The crew's rate is a to-date rate** (this season and last at half weight, shrunk with 16 games). A better prior (several seasons, crew changes tracked by name) could lift the repeat a little. It can't turn −0.1% into a gain on totals: the hindsight ceiling is already below zero.
- **"Longer plays" used a stand-in:** passes 20+ yards downfield. Play length isn't in free data before kickoff, and time to throw arrives only after the season.
- **The within-game tests rest on a situation model** (boosted trees, fit on earlier seasons). A defense's plan for an opponent can't be seen. The placebos guard against a general "any flag" effect, not against that.
- **22 single tests on the game targets:** one would clear by chance. None helped; five hurt clearly, which says the crew rates add noise, not that crews lower totals.
- **Crew-clustered intervals** weren't used for balance (see way 3), so the balance failure itself is uncertain.

## Go / no-go

**GO by the rule** (there's signal: crews' rates repeat, holding and roughing most, and the raw rate adds about 1% to a forecast of the next game's flags). **But nothing pays downstream.** The obvious-input check is already met: the two teams' own rates carry almost everything a crew adds. **What to do with it is the CEO's call** ("some experts can be useful for telling a coherent story"). Claude's read: park it like `dline-run`. Its single live use would be a small flags-a-game input to `game-simulator` (the raw crew rate, +1%), if the simulator ever forecasts penalties.

## The findings (written to FINDINGS.md as F580-F584 when the CEO closed the hunches, 2026-12-07; the project parked)

- A crew's flag rate is partly its own: season to season r 0.26, offensive holding 0.32, roughing 0.36, against its season's mean. DPI, personal fouls, false start and offside are mostly noise. (I414, H185)
- A crew adds nothing to next game's total, yards a play, team yards or receivers' yards beside Elo and environment. Most category rates hurt. (H187, H188, I414, I585)
- Teams don't change coverage after DPIs, or time to throw after a roughing call, beyond placebo calls. (H183, H184, I593)
- Crews with high flag rates work lower-total, more lopsided games (weeks resampled; crews not). (way 3's balance check)
