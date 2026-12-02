# game-replay: the exploration

> **Status:** explored 2026-12-01 (the CEO: "yes, please start the exploration with those methods"), discovery only, regular seasons 2006-2024 (the 2025 vault untouched). Four looks in `explore/` (scripts and their outputs; every script re-runs to the same output, checked twice). **GO by the rule, but the expert's own claim failed:** the replayed score doesn't forecast better than the real one. The CEO closed the five hunches as proposed on 2026-12-01 and chose the direction: the game simulator's engine (`BRIEF.md`).

**What we expect** is in `BRIEF.md` (expected goals, for football). Only what went against it is explained in detail below.

## The window and the data (technical calls, for veto)

1. **Games:** regular season, 2006-2024, 4,927 games (9,854 team-games). Forecasts of next game start in 2008 (2006-2007 are the burn-in for the last 8): 4,415 games.
2. **Luck items** (the first look), each swapped for the league's rate in its season and valued in points:
   - **fumbles** on runs and passes: lost against the league's loss rate (48%), valued at the league's mean EPA of a lost fumble minus a kept one (−4.1 points);
   - **field goals:** made against a logistic on distance fit per season, × 3; **extra points** against the season's rate, × 1; **two-point tries** against the season's rate, × 2;
   - **fourth-down tries:** converted against the league's rate by distance band, valued at the band's EPA gap between converting and failing;
   - **return touchdowns** (kick, punt, interception and fumble returns) against the league's mean a team-game, × 5 (a touchdown's 7 less a drive's 2).
   - **The earned margin** = the real margin − (the team's luck − the opponent's). **The EPA margin** = the team's offensive EPA total − the opponent's.
3. **The replay** (the second look, exploratory): each game is replayed 1,000 times, drive by drive.
   - Every drive starts where it really started. Drives that ended at the half keep their real points (9% of drives; the clock isn't simulated).
   - Each snap is drawn from the team's own snaps in that game in the same bucket (early downs or third and fourth; 3 yards to go or fewer, or more; outside or inside the red zone), mixed with the league's snaps in the bucket at n/(n+5). Accepted penalties bring their yards and automatic first downs; a penalty with no snap replays the down.
   - In the red zone a gain is a share of the distance to the goal (a 3-yard score from the 3 is a score from the 15).
   - A fumble is lost at the league's rate; an interception is kept (partly skill). On fourth down, the league's go, kick or punt frequencies for the distance and field position; a field goal is made at the league's rate for its distance; a touchdown is worth 7.
   - **Calibrated** on 2019 before the full run (replayed 21.9 drive points a team-game, real 22.0) after two fixes found in that check: red-zone yards scaled to the distance left, and penalties replaying the down. Over 2006-2024: replayed 21.6, real 21.5.
   - Return and defensive scores are left out of both sides (they cancel at league rates).
   - A sensitivity run with little league mixing (n/(n+0.5)) is in `second_look_k0.5.txt`.
4. **Within the game** (the third look): EPA from runs and passes, from one side's view (its offense's EPA plus, the opponent's offense's minus: "the EPA margin a play").
   - **H159:** the first and second quarters, one row a game (the home side's view), after the closing spread and both teams' last-8 EPA margins (and Elo's forecast, 2016 on).
   - **H160:** every drive start with three drives left in the game; the side is the team that gets the ball; the outcome is its EPA margin a play over that drive and the next two. Expectation: its spread, its form in the game so far (turnover plays left out, so the big turnover itself isn't form), the score, the time left, score × time. A big turnover is an interception or lost fumble that moved nflverse's win chance by 10+ points (used only to pick the plays). The placebo: random drive starts, the same count.
   - **H161:** each team-game's second-half minus first-half EPA margin a play, win chance between 5% and 95% only, with the halftime score, the spread and the first half taken out; head coaches from nflverse's game rows.
5. **Fourth downs** (the fourth look): neutral situations only (the score within 16, more than 5 minutes left), 55,835 decisions. Each choice's value is fit on the other seasons (leave one season out), in cells of yards to go (1, 2-3, 4-6, 7-10, 11+) × 10-yard field bins, a choice counted only with 20+ plays in its cell.
   - **Version A:** the go value is the cell's mean EPA of the tries. Teams go when they expect to convert, so it's selected and leans toward going.
   - **Version B (the verdicts use it):** the go value is the third-down conversion rate in the cell (every team tries on third down, so it isn't selected) × the tries' value when they convert, plus the rest × their value when they fail.
   - Values are in expected points (nflverse's EPA, in-sample before 2020). Near a tied game one point is worth about 3 points of win chance (a rule of thumb, used only to convert the size).
6. **Forecasts:** next game's home margin from each team's previous 8 games (across seasons, pulled toward 0 by 4 games), leave-one-season-out linear fits. Elo is its walk-forward margin history (registry run 21082e26, 2016-2024).
7. **Intervals** are 90%, from 2000 resamples of season-weeks (forecasts, H159, H160) or of pairs (H161, H162's repeats). Gains are percent of the base's squared error. "Above zero" means the interval's low end is above zero.

## The noise ceiling (first)

| Measure | Value |
|---|---|
| A team's true level in a season (a game's covariance with its season's other games) | 12.4% of a team-game's squared margin (about twice that for a matchup, with the opponent's) |
| Next game's home margin, removed by: the real margin's last 8 | 12.4% |
| … Elo (2016-2024) | 15.9% |
| … the closing spread | 18.9% |
| Split-half r (odd against even weeks), team-season margin | 0.49 (earned 0.51, EPA margin 0.50, replayed 0.48) |
| Season to season r | 0.42 (earned 0.44, EPA margin 0.42, replayed 0.38) |
| The replay's own noise (two independent sets of 1,000, 2010 and 2020) | r 0.9986; the replayed margins differ by 0.55 points (sd) |

- **The luck items swing a game's margin by 6.5 points** (sd; the real margin's is 14.9): fourth-down tries 4.0, return touchdowns 3.1, fumbles 3.0, field goals 2.1, two-point tries 0.6, extra points 0.4.
- **Fumble recoveries are pure luck** (split-half r −0.08, season to season 0.04). The others repeat a little: field goals 0.14 season to season, extra points 0.13, return touchdowns 0.14 (kickers and return teams), fourth-down conversions 0.01.
- **The real margin is already close to earned:** r with the EPA margin 0.987, with the earned margin 0.90, with the replayed margin 0.82.

## The hunches (closed by the CEO, 2026-12-01, as proposed: "And yes, you can close all those as you propose them")

| # | The claim | CEO | Claude | Verdict | Real? | Pays? |
|---|---|---|---|---|---|---|
| H158 | The final score is partly luck, and a replayed score forecasts the next game better than the real one | 75% | 65% | **Failed** | Partly | No |
| H159 | A team's first quarter is associated with its second, beyond its rating | 60% | 70% | **Held, small** (a tie on 2016-2024) | Yes, small | Not tested |
| H160 | A big turnover changes how the teams play afterwards | 65% | 25% | **Failed** | No | Not tested |
| H161 | Some teams play better in the second half, and it repeats with the same coach | 60% | 20% | **Failed** | No | No |
| H162 | Some coaches' calls are better than their results show | 70% real, 35% measurable | 55%, 50% | **Held** (real and measurable, on fourth downs) | Yes | No |

**H158, failed.** The score is partly luck (the first half of the claim is true: 6.5 points of a game's margin), but taking the luck out makes the next-game forecast worse, not better:
- the earned margin against the real margin: **−0.93%** (90% −1.56% to −0.28%); 2020-2024 alone −1.63%;
- the replayed margin against the real margin: **−1.44%** (−2.34% to −0.53%); with little league mixing −1.02% (−1.80% to −0.23%);
- the EPA margin against the real margin: −0.18% (−0.32% to −0.03%);
- only fumbles taken out (the one pure-luck item): −0.14% (−0.44% to +0.15%), a tie;
- beside the real margin, the replayed one adds +0.17% (−0.08% to +0.42%), a tie;
- **pays:** beside Elo the earned margin ties (−0.06%), the replayed margin ties (+0.11%, −0.20% to +0.42%); beside the closing spread the earned margin loses a hair (−0.03%, −0.05% to −0.01%) and the replay ties (−0.03%).
- Claude's size (+1.5%, 80% −0.5% to +4%) missed: the result is below the range.

**H159, held, small.** The first quarter's EPA margin a play and the second's: raw r +0.085; beyond the spread and both teams' last 8, **partial r +0.035** (90% +0.010 to +0.060), the same in 2006-2014 and 2015-2024.
- **It's the seasons, not Elo:** on 2016-2024 the partial r is +0.015 (−0.024 to +0.051) with Elo and the same without it, a tie. The association sits in the earlier seasons (2006-2015 +0.054; 2016-2024 +0.014; 2015 alone is large).
- Taking the score at the end of the first quarter out of the second leaves +0.014.
- **In plain units:** a first quarter 0.10 EPA a play better than expected is followed by a second quarter 0.003 better. Most of the raw association is the teams' ratings.
- Claude's size (r 0.08, 80% 0.02 to 0.15): inside the range, below its middle.

**H160, failed.** After a big turnover the gaining side's next three drives match expectation: **+0.000 EPA a play** (90% −0.008 to +0.008). The placebo is the same (−0.001). Raw, the gaining side does a little better than after other drive starts (+0.009), but it had played worse before the turnover (form −0.043 against +0.001): the expectation explains the rest. Claude's size (+0.02, 80% −0.03 to +0.06): inside the range.

**H161, failed.** A team's second-half edge (the score, the spread and the first half out) doesn't repeat even within a season: **split-half r +0.005**. Season to season it's +0.070 with the same head coach (−0.025 to +0.159) and +0.022 after a change; the gap +0.048 (−0.117 to +0.225). Pays: −0.06% beside Elo (−0.14% to +0.02%). Claude's size (r 0.05, 80% −0.08 to +0.15): inside.

**H162, held (real and measurable, on fourth downs); doesn't pay.**
- **Real:** a head coach's fourth-down value given up a decision repeats season to season, **r +0.37** (90% +0.30 to +0.43), 465 coach-season pairs; **+0.43** (+0.36 to +0.49) once the situation mix is out (a coach whose team faces more fourth-and-shorts has more chances to give up value); a game +0.32 (+0.25 to +0.39); odd against even weeks +0.18.
- **Measurable:** version B's best choice agrees on **98.3%** of decisions when fit on odd seasons and on even seasons (the rule: 80%+). Version A (selected) agrees on 75.3%, which is why B is the method.
- **What it says:** coaches take the model's choice 74.5% of the time and give up 0.84 points a game on average. On fourth and 1 the model goes every time and coaches go 50%; on 2-3 yards, 58% against 15%; on 4-6 yards, 12% against 6%.
- **Size:** the repeatable gap between the best and worst quarters of coaches is about **0.45 points a game** (about 1.4 points of win chance near a tie). Claude's sizes: r 0.3 (0.1 to 0.5), inside; the gap 0.5 win-chance points (0.1 to 1.5), inside at its top.
- **Pays: no.** A team's value given up over its last 8, beside Elo on next game's margin: −0.12% (−0.22% to −0.02%).
- **Most of it is aggressiveness:** value given up correlates −0.36 with going for it more than the cell expects, and aggressiveness repeats 0.66 (the known trait). Coaches who go more give up less.
- Other calls (first-down passes, deep shots) weren't tested; they stay with the parked `play-caller` expert.

## Against the frame (expected goals, for football)

**What matched, one line each:**
- the luck items swing a game's margin by several points (6.5, the frame said 4-6);
- the earned margin adds nothing beside Elo, and the spread holds the rest;
- momentum and halftime adjustments are about zero once form and the score are out;
- coaches' fourth-down choices repeat (0.66) more than the value they give up (0.37).

**What went against it:**
1. **The earned margin is worse than the real margin, not a little better.** In soccer, expected goals beat goals as a forecast because a match has two or three goals: one bounce is a third of the score. A football game has about 45 points over about 11 drives a team, so the score already averages much of the luck away, like a basketball score. Two more reasons:
   - the luck items aren't all luck: field goals, extra points and return touchdowns repeat a little (0.13-0.14 season to season), so removing them removes some kicking and return skill;
   - **the replay adds its own noise:** it re-draws the game's plays, so its margin is the real game's plays plus sampling noise, and over 8 games that noise costs more than the luck it removes. Its cone is wide (the margin's sd 12.5 points) and the real drive points land inside its 10th-90th percentile 97.6% of the time (80% if calibrated), because it's drawn from the same game's own plays.
2. **The first quarter and the second share less than expected** (0.035, not 0.08), and less in recent seasons (0.014 on 2016-2024): most of what they share is the teams' ratings.

## The backlog (ideas that fit this data)

- **I88** (aggressiveness as a read of strength, night batch N7) fits the fourth look's go rate over expected: aggressiveness repeats 0.66. The test (weeks 1-4 against the offense's later EPA beyond team-efficiency) needs team-efficiency's forecast and stays in N7; the fourth look's tables are what it would read.
- **No other open idea** fits the luck, replay or within-game data.

**New ideas from this exploration** (Claude's; odds before any test; each homed):
- **I263:** the replay as the simulator's pre-game engine, its cone calibrated out of sample (45% it covers 75-85% after a width scale; home: the `game-simulator` build).
- **I264:** kicking and returns over expected, by kicker and return unit, as kicker-dst's inputs (60% a kicker's make rate over expected repeats 0.2+; home: the `kicker-dst` build).
- **I265:** a coach's fourth-down habit moves his games' total beyond the closing total (20%, about +0.1%; home: night batch N7, moved to N7b at retro 7).

## The case against

- **The forecast is a last-8 mean.** A team rating that weights recent games or pulls harder (Elo, team-efficiency) might use the earned margin better than a flat 8-game window. Beside Elo it ties, which is the stronger test.
- **The luck values are rough.** Each item is valued at a league mean (a lost fumble −4.1 points wherever it happens), not at the game state it happened in. A play-level win-chance value might separate luck better.
- **The replay's assumptions:** drives start where they really started (so a lucky turnover's field position stays), the clock isn't simulated, plays are independent within a bucket, and buckets mix situations. A finer replay might forecast better; it would also need more of the league's plays (more shrinkage).
- **H159 depends on the seasons:** above zero over 2006-2024, but a tie on 2016-2024 (with or without Elo); the earlier seasons carry it.
- **H160's big turnovers are picked with nflverse's win chance,** which is in-sample before 2020. It only picks the plays, but it could pick differently from an out-of-sample model.
- **H162's values:** expected points, not win chance; neutral situations only; a coarse cell grid; the go value from third-down rates assumes a fourth-down try converts like a third-down play at the same distance. Version A's disagreement shows how much the method matters.

## Go / no-go

**GO by the rule** (signal exists: H159 small, H162 real and measurable, a calibrated replay engine). **But the expert's own claim failed:** the replayed or earned score is not a better rating input than the real score, beside a rating or the market. As a forecaster, game-replay has no room the real margin doesn't already take.

What it could still be, for the CEO's call:
1. **The game simulator's engine:** the replay, run before kickoff from each team's recent plays against the opponent's, gives the cone of score paths (the kickoff's forward script). Its cone needs calibrating out of sample (I263).
2. **A fourth-down decision record:** coaches' value given up is real and measurable, but doesn't pay on the margin. It's a descriptor (the story of a game: "the coach left 2 points on the field"), and a policy for the simulator (each coach's own fourth-down choices).
3. **A post-game description,** not a forecaster: each game's luck items and replay cone, for reports and the dashboard.
4. **Park it** and close the hunches.
