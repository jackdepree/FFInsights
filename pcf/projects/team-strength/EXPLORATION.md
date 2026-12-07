# team-strength: the exploration

> **Status:** explored 2026-12-02 (the CEO: "Yes, all three", with the market's closing spread as the benchmark). Discovery only, regular seasons 2006-2024; the 2025 vault untouched. Four looks in `explore/`, each a script with its output. Every script re-runs to the same output, checked twice; the first reruns differed (ties in snaps and row order), and both were pinned before the outputs were kept. The pass rules were written in `BRIEF.md` and committed (58ff60a) before any test.
>
> **GO by the rule** (there's signal: top-down forecasts each horizon well above a flat line). **But the CEO's frame holds in its plainest form: top-down wins everywhere, and nothing we have adds to the market.** Verdicts: H168 held; H166, H167, H169, H170 (by its rule) and H171 failed, closed by the CEO as proposed (2026-12-02: "3 yes you may close those hunches as proposed"). I432 killed.
>
> **The CEO's direction (2026-12-02):** "1a": a limits look before the build is parked (power, drop-one, a play-level mixed model and a small neural network; `limits_look.py`, below). On VOE: "2 yes we will eventually re-open the voe expert". This exploration found the missing piece decision 0071 asks for (receivers, backs and coverage), and VOE reopens later, not now.

**What we expect** is in `BRIEF.md` (election forecasting). Only what went against it is explained in detail below.

## Against the frame

1. **Bottom-up is much weaker than expected,** not a near-tie.
   - On next game's margin (2021-2024, the seasons every part covers), it misses by 13.39 points a game against top-down's 13.00. That's 6.5% worse than Elo (90% −10.1% to −3.0%).
   - The ladder didn't help. Matchup interactions lost 1.9% to the plain bottom-up (−3.4 to −0.4), and trees lost 11.8% (−16.0 to −7.8).
   - Reaching back to 2020 without line-play's run rating gives the same picture: bottom-up −10.5% against the market, top-down −4.0%.
   - **Why:** the parts we have (the QB's value, the line's pass and run ratings, the front's pass and run ratings) leave out receivers, backs, coverage and special teams. **That's the gap the CEO named: without VOE, the bottom-up view is missing players.**
2. **The combination doesn't beat top-down.** It loses 1.7% on 2021-2024 (−3.5 to +0.2), and 0.65% on 2020-2024 without the run rating (−2.0 to +0.7). The frame expected a +0.5% gain.
3. **The state-space model lost to Elo by 1.5%** (−2.5 to −0.6) on 2016-2024. The frame expected a tie.
   - It uses margins only. Elo also adjusts for the starting QB.
   - Its tuned settings: a game's noise sd 15.8 points, a weekly drift sd 1.0, an offseason pull of 0.65 and an offseason sd of 4.0.
   - The first grid hit its edges; the widened grid is in `second_look.py`, and its results are within 0.01 points of the first.
4. **Top-down's four unit ratings add nothing beside Elo** (+0.15%, −0.53 to +0.85). Elo already holds them, as team-efficiency's R18 found.

**What matched the frame, one line each:**
- **The market beats everything:** Elo by 4.2% (2016-2024), the combination by 6.2%.
- **Nothing adds to the market:** Elo, top-down, bottom-up and the combination all tie or lose beside the closing spread, and none beats its 19 shuffled copies.
- **The change flags come closest** (+0.52% beside top-down, a tie).

## The noise ceiling

- **The margin is mostly noise before kickoff.**
  - The market misses by 12.77 points a game (root mean square), against the margin's own spread of 14.21. So the closing spread explains 19% of the margin. Elo explains about 16%.
  - In hindsight, a game's own EPA margin explains 89% of its margin. The room is in the game, not in what's known before it.
- **How much each unit repeats within a season** (split halves, odd against even games, then stepped up to a whole season):

| Unit | Repeats |
|---|---|
| Offensive passing | 0.71 |
| Defensive passing | 0.48 |
| Offensive rushing | 0.43 |
| Defensive rushing | 0.41 |

  Passing offense is the most real; rushing on both sides and pass defense are about half noise.
- **Fitting noise:** the trees are the same over 5 seeds (no subsampling), and ridge and the Kalman filter have no seed.

## The hunches (proposed verdicts; the CEO closes them)

| # | Hunch | You / Claude | Result | Proposed |
|---|---|---|---|---|
| H166 | Top-down and bottom-up together beat either alone on next game's margin | 75% / 50% | Both against top-down −1.69% (90% −3.50 to +0.23); against bottom-up +4.14% (+1.80 to +6.50). On 2020-2024 without the run rating: −0.65% (−2.02 to +0.71) | **failed** (real? no; pays? no) |
| H167 | The parts add up to the whole (Claude's reading) | 30% / 25% | Top-down on bottom-up: slope 0.79 (0.75 to 0.84), just under 0.8; the sum explains 52% of top-down's spread (Claude's range 50-85%). Adding top-down to bottom-up clearly helps: +4.14% | **failed** on both parts: the parts are about four-fifths of the whole, and the rest predicts |
| H168 | When the views disagree, top-down is closer | 40% / 60% | On the 500 of 1,087 games where they differ by 3+ points: top-down misses by 13.02, bottom-up by 13.76; top-down +10.5% (+5.1 to +15.5). At 2+ points +8.6%, at 4+ points +12.8% | **held** |
| H169 | A game's noisiness can weight its update | 10% / 20% | Tuned on 2010-2015, the per-game noise (the variance of the game's EPA margin if its plays were resampled) got a weight of zero, so the model is plain's: +0.00% | **failed** |
| H170 | Known changes move the named unit | 90% / 70% | See below: 2 of the 4 named changes clearly move their unit, and none the wrong way | **failed by its rule** (real in part; doesn't pay) |
| H171 | One game moves the rating little, unless it was convincing | "Pretty confident" / 30% | Big updates only when the EPA and score margins agree and both are 10+ points (38% of games): −0.16% against plain (−0.38 to +0.06); −0.21% against I432 (−0.43 to +0.01) | **failed** |
| I432 | (H171's plain twin) the EPA margin as a second reading every game | Claude 30% | +0.05% (−0.03 to +0.12). The tuned noise on the EPA reading was large (sd 57 points), so the tuning nearly turned it off | **killed** |

**H170 in detail** (EPA a play, the unit's actual less team-efficiency's forecast, 2016-2024; 4,734 team-games):

| Change | Its unit, as the CEO said | Shift | Clear? |
|---|---|---|---|
| A backup QB starts (16% of team-games) | Offensive passing, lower | −0.095 (−0.114 to −0.075) | **Yes** |
| A new head coach, first 4 games (5%) | The defense allows more (all plays; F380) | +0.018 (−0.004 to +0.040) | No. Pass defense alone, as a side: +0.037 (+0.009 to +0.064), clear |
| A starting offensive lineman out (16%) | Offensive rushing, lower | −0.014 (−0.030 to +0.000) | No, just. The left tackle alone: −0.021 (−0.050 to +0.007). As a side, **passing drops more:** −0.039 (−0.058 to −0.020) |
| A starting corner or safety out (12%) | Pass defense allows more | +0.031 (+0.008 to +0.054) | **Yes**. Run defense too, as a side: +0.024 |

- **The dose is strong where it's rare.**
  - With 2 or more offensive line starters out (38 team-games), the run game drops 0.040 EPA a play.
  - With 2 or more defensive back starters out (31 team-games), pass defense allows 0.109 more.
- **Pays?**
  - The flags beside top-down's margin forecast: +0.52% (−0.23 to +1.27). The backup flag alone: +0.68% (−0.01 to +1.37), just short.
  - Beside the market: −0.11%, beating 3 of 19 copies. The market already prices them.
  - Claude's side bet (a non-QB starter beyond his unit's average of who plays, 25%) wasn't tested: these unit ratings are team-efficiency's, not an average of who plays.

## The other horizons (a report)

**The rest of the season** (the mean margin of a team's remaining games):

| From | Top-down misses by (2016-2024) | Bottom-up against top-down (2021-2024) | Both against top-down |
|---|---|---|---|
| Game 6 | 5.5 points a game | −18.1% (−35.4 to −4.6) | −11.3% (−19.2 to −4.4) |
| Game 10 | 5.9 points a game | −9.0% (−24.8 to +3.6) | −1.2% (−10.2 to +7.0) |

**Next season's win share:**

| Seasons | Team-seasons | Top-down against a flat .500 | Bottom-up against top-down | Both against top-down |
|---|---|---|---|---|
| 2021-2024 (with line-play's run rating) | 128 | +13.4% (+0.7 to +24.6) | +1.0% (−10.8 to +11.2), a tie | −3.8% (−10.5 to +2.3) |
| 2019-2024 (without it) | 192 | +17.8% | −6.1% (−15.0 to +1.7) | −2.8% (−6.1 to +0.5) |

- Bottom-up ties top-down only here. It's the one place it knows something top-down doesn't: the week-1 starting QB.
- There's no free history of win-total lines, so this horizon has no market benchmark.

## The window and the data (technical calls, for veto)

1. **Inputs:** every expert input is read from its pinned walk-forward history (registry `history_runs`), as of before kickoff.
   - Elo's margin (run 21082e26);
   - team-efficiency's unit ratings (0d6fc9fb);
   - qb-talent's value and next season (cfa68589);
   - line-play's and dline-play's in-season and between-seasons histories (bfc3af4e, e460feda).
   - `PCF_DATA_DIR` points at the main checkout's data. The worktree has none.
2. **Seasons:**
   - top-down: 2016-2024 (Elo's history);
   - bottom-up: 2021-2024, since line-play's run rating starts in 2021. The checks without it run 2020-2024 (next game) and 2019-2024 (next season).
3. **Fits:** ridge, leave-one-season-out (discovery). The state-space model is tuned on 2010-2015 and scored on 2016-2024, frozen.
4. **Matchup interactions** (bottom-up rung 2):
   - each line's pass rating × the opposing front's pass rating;
   - each line's run rating × the opposing front's run rating;
   - each QB's value × the opposing front's pass rating;
   - each offense's matchup pressure × its own QB's value.
5. **The state-space model:**
   - 32 team ratings and one home-field level;
   - weekly drift, an offseason pull and an offseason variance;
   - all of a week's games are forecast before any update;
   - team codes are joined across moves (OAK→LV, SD→LAC, STL→LA).
   - H169's game noise is the variance of the game's EPA margin if its plays were resampled: the plays-shuffle the CEO described, in closed form.
6. **H170's flags:**
   - **Starters:** the top 5 linemen, or top 4 corners and safeties, by snaps over the team's previous 3 games.
   - **Out:** listed Out or Doubtful on the game's injury report.
   - **The left tackle:** the depth chart's LT1 in the previous game. The roster table's position field has no LT; the first run found none, and the depth chart was used instead.
   - **A new head coach:** this season's coach isn't the coach of the team's last game of the season before.
   - **A backup:** qb-talent's backup flag.

## Backlog read (the exploration's first step)

The ideas homed in `team-strength` are build ideas:
- I41, I54 and I247: shifts already graduated;
- I380-I382 and I384: change-shift forms;
- I411: one shift table;
- I419: the second-season coach;
- I420: roster aging.

H170's flags are the first slice of I411's table. None was run here beyond that. I432 was homed in the exploration and is closed above.

## What this means for the build (Claude's reading; the CEO decides the direction)

- **Top-down is the team rating.** Elo carries the next-game margin, and the four unit ratings add nothing beside it on the margin. But they're what the game simulator needs to split a margin into passing and rushing, so they're outputs, not inputs.
- **The known changes are where any gain is:**
  - the backup QB;
  - two or more starters out on the line or in the secondary;
  - a new coach's pass defense.

  That's I411's shift table plus the change ideas homed here.
- **Bottom-up waits for its missing players.** This is the CEO's VOE condition. What's missing is the receivers, backs and coverage: the parts the decision 0071 path would reopen VOE for.
- **The market stays ahead.** Team strength is an input for the simulator and the products, not an edge on the spread.

## The limits look (2026-12-02, the CEO's "1a")

The pass rules are in `BRIEF.md`, "The limits look", committed (6e7a3f8) before anything ran. The scripts are `explore/fifth_look.py` (power, drop-one, each unit's forecast) and `explore/sixth_look.py` (the mixed model, I433, the network), with their outputs beside them.

### The bets

| Bet | Claude's odds (before) | Result | Verdict |
|---|---|---|---|
| A part hurts bottom-up | 35% | Dropping the front's run rating (dline-play) **helps**, +0.84% (90% +0.49 to +1.20). Dropping the backup flag: +0.39% (−0.06 to +0.84), a tie. The QB carries bottom-up: without it, −6.84% | **Held** |
| I433: interactions are real at the play level | 55% (2 or more of 3 clear) | 0 of 3 are clear: line pass × front pass −0.0029 EPA a play (90% −0.0115 to +0.0048); line run × front run −0.0034 (−0.0104 to +0.0036); QB × front pass +0.0020 (−0.0081 to +0.0116). Pays: +0.39% beside the mixed model (−0.21 to +1.01), a tie | **Killed** |
| The play-level model beats Elo | 30%; about +0.3% (80% −1.5% to +1.5%) | −2.42% (90% −3.85 to −1.09); it loses in 7 of 9 seasons. Elo + mixed against Elo: +0.16%, a tie. Beside the market: −0.05%, beating 14 of 19 copies | **Failed** (below my 80% range) |
| The network beats the mixed model | 20%; about −0.5% (80% −3% to +1%) | −8.34% (90% −10.26 to −6.46) | **Failed** (below my 80% range) |

### The power check: how small a gain we can see

| Level | Rows | Smallest gain seen 16 times in 20 | In points a game |
|---|---|---|---|
| Next game's margin | 2,367 games | 1.00% | about 1.3 |
| A unit's EPA a pass in a game | 4,734 team-games | 0.50% | about 0.65 |
| A pass's EPA | 190,984 passes | 0.05% (the smallest tried) | about 1.1, but see below |

- **The margin can't see small gains.** Everything bottom-up's parts could add sits under 1%, which our margin test misses most of the time. The unit level is twice as sensitive.
- **The play level sees everything, and it still found nothing.** A play-level effect that is the same for all of a team's passes in a game shows up even at 0.05%. The interactions were tested there and none is clear. **So the matchup interactions aren't hidden by noise; they're small or absent.** That closes the CEO's question about whether the noisy target hid them.
- **Caveat:** the play-level row's "points a game" isn't comparable to the others. A play-level gain is measured against a play's huge noise, so 0.05% there is a large effect per game.

### Each unit's own forecast (2021-2024)

| Unit | Top-down explains | Bottom-up's parts against top-down | Both against top-down |
|---|---|---|---|
| Passing | 6.6% of a game's EPA a pass | +1.19% (−0.18 to +2.47) | **+1.70% (+0.74 to +2.61), clear** |
| Rushing | 2.5% of a game's EPA a run | −2.34% (−3.40 to −1.25) | −0.43% (−0.68 to −0.18) |

- **Passing is where the parts know something.** The QB's value and the line's pass rating add to team-efficiency's pass ratings at the unit level, even though nothing adds on the margin.
- **The defense rows are the same numbers.** Every game is counted from both sides, so "pass defense allowed" is the opponent's "offensive passing", row for row. The script printed four lines, but there are only two results. (A flaw in how the script set it up; the two are not independent.)

### The play-level model (the CEO's mixed effects)

- **The setup:** 425,443 plays (2012-2024) and 173 passers, with effects for offense and defense, each split into pass and run, and for the passer. Refit every week, tuned on 2014-2015 (ridge 400, last season's weight 0.3).
- **Two deviations from the brief (stated):**
  - the situation baseline used down, distance and field position only, not score or home;
  - training reached back to 2012 so the 2016 refits had two seasons behind them.
- **It explains 0.23% of a play's EPA.** It loses to Elo by 2.4%. The play detail doesn't make up for what Elo knows from the scoreboard (scores, the QB adjustment, a tuned regression to the mean).

### The network

- **The setup:** 4-number embeddings for offense × type, defense × type and the passer, plus the situation, into a 32-unit layer. Refit every 4 weeks, untuned (stated).
- **It loses to the same-schedule mixed model by 8.3%.** It's the trees' story again: more flexibility on a noisy target fits noise.

### What the limits look says (Claude's reading)

1. **The constraint is the data, not the method.** Mixed effects, interactions and a network all lose or tie. The power check says the interactions would have been seen if they were there.
2. **One upstream input hurts:** dline-play's run rating, in bottom-up. It's a candidate for dline-play's next build, not this one.
3. **Passing is the one unit where bottom-up adds.** When VOE reopens with receivers and coverage, passing is where to look first.

## Parked (2026-12-02, the CEO: "1a")

`team-strength` is parked. Top-down (Elo, with team-efficiency's unit ratings as outputs) is the team view the simulator reads for now.

**What would unpark it** (any one of these):
- **VOE reopens** with receivers, backs and coverage values (decision 0071). Bottom-up then gets the players it's missing; test passing first.
- **The game simulator needs one team view** it can't get from Elo plus team-efficiency, for example ranges on a team's strength.
- **dline-play's run rating is fixed** and the drop-one check is rerun.
- **The change-shift ideas homed here** (I41, I54, I247, I380-I382, I384, I411, I419, I420) are called for. They stay homed here and run when it unparks. The exploration found the known changes are the one place a gain might be: the backup QB, two or more starters out on the line or in the secondary, and a new coach's pass defense.

## The reopened round (2026-12-07): VOE in team-strength

> The CEO, 2026-12-07: "Unpark team-strength too", then H189-H192 and the interactions push (I594), and "Use all three methods please". Pass rules: `BRIEF.md`, "Pass rules for the reopened round" (committed a01bbf9 before any run). Scripts and outputs: `explore/voe_game.py`, `seventh_look.py` (I459, H189, H190, next season's wins), `eighth_look.py` (H191, H192), `ninth_look.py` (I594), each with its `.txt`.

**The frame:** next game's home margin, regular seasons, walk-forward (each test season 2019-2024 fit only on the seasons before it), ridge, 90% intervals from resampled season-weeks. Scores are the percentage of squared error removed; a gain is good.

**VOE on a game, as built:** each player on this week's roster gets last season's VOE value per chance for each job, times his share of his team's snaps over his previous 3 appearances (a new signing carries his old team's share). Players listed Out or Doubtful are dropped. Summed by job for each side. VOE's values from its own code on all plays match its history exactly (the eighth look's plain sums reproduce the seventh look's +1.73%).

**Technical calls (stated, for veto):**
- **line-play's run rating is missing in 2018-2020 and the matchup pressure in 2018-2019** (whole seasons). To keep the pass rules' 2019-2024 frame, those are filled at the league mean. A strict check where every part is read (tests 2022-2024, fit from 2021) is reported beside it.
- **A missing player's backup counts as average (0).** The pass rule said "less their usual backups'"; VOE's values are against average, and re-allocating snaps to backups needs availability's who-plays, which isn't joined here. This biases H191's missing value toward zero, not away from it.
- **Way 1's matchups enter as products, not differences.** A difference of two sums is already inside the sums' linear fit, so only a product can be an interaction.

### The results

| # | Holds if | Result (2019-2024 unless said) | Proposed verdict |
|---|---|---|---|
| I459 | Bottom-up plus VOE's job sums beats bottom-up alone | **+1.73% (+0.42 to +3.03), clear.** By season +0.09, +3.85, +4.30, −0.02, −0.16, +1.99%. Strict check (every part read, 2022-2024): −0.15% (−2.55 to +2.20) | **Graduates, flagged small** (Claude's idea; closed by Claude) |
| H189 | Bottom-up with VOE beats top-down | **−5.73% (−8.30 to −3.29), clearly worse.** Bottom-up alone was −7.59%, so VOE closes a quarter of the gap. Every season negative (−13.1% to −2.3%). Strict check −6.82% | **Failed** (proposed; the CEO closes it) |
| H190 | Defense's VOE adds more than offense's | Offense's drop-one gain +0.92% (−0.01 to +1.91); defense's +0.64% (−0.15 to +1.41); **defense less offense −0.28% (−1.55 to +0.89)** | **Failed** (proposed): a tie, leaning offense |
| H191 | The VOE value missing this week adds beside Elo and the change flags | **−1.22% (−2.16 to −0.34), clearly worse.** Summed over jobs −0.24% (tie). On the 20% of games with the most missing, −4.71% | **Failed** (proposed) |
| H192 | VOE binned by down, play type or win chance beats the plain sums | Down +0.35% (+0.03 to +0.67), but only in 2019-2020 (+1.2% each), about zero since. Play type **−0.52% (−1.08 to −0.01)**. Win chance −0.07%. All three together **−1.38% (−2.39 to −0.32)** | **Failed** (proposed): one of three charters clears, in the two seasons where bottom-up's line ratings are filled in, and none since |
| I594, way 1 | A named matchup clearly adds **and** beats its 19 shuffled copies | 3 of 12 clear: line × pass rush +0.52% (beats 12 of 19 copies), the same in divisional games +0.51% (17 of 19), backs-plus-line × run defense +0.63% (18 of 19). None beats all 19 | Not met |
| I594, way 2 | A factorization machine beats the sums | Rank 2 −0.11%; rank 3 −0.32%; all 12 pairs −0.09%. All ties | Not met |
| I594, way 3 | The trees' top 3 pairs (found on 2017-2020) clearly add on 2021-2024 | Together −0.57% (−1.28 to +0.12); each alone −0.04% to −0.41%. The trees themselves −0.17% | Not met |
| I594 | Any way holds | None does | **Killed** (Claude's idea; closed by Claude) |

**Reported, not pass rules:**
- **VOE beside top-down:** −0.53% (−1.47 to +0.36), a tie. VOE's part of bottom-up beside the market: −0.12%, beats 5 of 19 copies.
- **Every job, coverage and line included, beside bottom-up:** +1.66% (−0.22 to +3.40), no better than the shipped five. **The QB's VOE hurts:** dropping it from the all-jobs fit helps by 0.54% (+0.21 to +0.89), since qb-talent's value already covers the QB. The backs' VOE adds the most (+0.72%, −0.13 to +1.63).
- **Next season's win total** (team-seasons 2019-2024): Elo and last season's wins miss by 2.86 wins; adding VOE's week-1 sums, 2.81. **+3.0% (−1.6 to +7.6), a tie.**
- **The change flags beside Elo**, walk-forward: −0.59% (−1.76 to +0.66). The first round's LOSO read was no better.

### What it means (Claude's reading)

1. **VOE fixes part of bottom-up, not team-strength.** It adds to the parts (+1.7%), but the parts still lose to the scoreboard by 5.7%, and beside Elo VOE adds nothing. The first round's verdict stands: **top-down is the team view.** What we expected (−3% against Elo) was too kind.
2. **The +1.7% leans on the seasons where bottom-up is missing pieces.** Its biggest seasons are 2020-2021; in 2022-2024, with every part read, it ties. So VOE may be standing in for line-play's missing run rating more than adding new players' worth. That's why it graduates flagged small.
3. **A lineup that's missing value doesn't move the margin the way the value says.** H191's clear loss is the surprise. Two readings: the market and coaches adjust (a missing starter's snaps go to a backup who is close to average), or our missing-value count is noisy (the snap shares behind it come from his last 3 appearances). Either way, the injury report's value isn't a free gain.
4. **Interactions tie again,** all three ways: P2's pattern holds for VOE too. The run matchup came closest (18 of 19 copies), but the copies themselves gain up to +0.70%, so adding two product columns has a high noise floor here.

### Not run in this round (still homed here)

The change-shift ideas (I380, I381, I382, I384, I411) and retro 7's dreams (I419, I420) weren't part of this round's pass rules. They stay homed in team-strength, unrun.

### Closed and parked again (2026-12-07)

The CEO, 2026-12-07: "Close all hunches as failed. Park team-strength again."

- **H189-H192 closed failed.** I459 graduated flagged small and I594 killed (Claude's calls). Findings F585-F588.
- **Top-down (Elo, with team-efficiency's unit ratings) stays the team view** the simulator reads.

**What would unpark it now** (any one):
- **The game simulator needs one team view** it can't get from Elo plus team-efficiency, for example ranges on a team's strength.
- **The change-shift ideas are called for** (I41, I54, I247, I380-I382, I384, I411, I419, I420). They stay homed here, unrun.
- **A lineup source that knows who actually plays** (inactives, snap re-allocation to backups) arrives. F587 says the injury report's value doesn't move the margin as counted; a better count of who replaces whom is the one way it might.
- **dline-play's run rating is fixed**, closing bottom-up's last known hole (F418). VOE's +1.73% may be standing in for it.
