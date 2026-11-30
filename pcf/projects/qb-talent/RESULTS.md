# Results: QB true talent (`qb-talent`)

> Written by Claude when the build finished (the night of 29-30 November 2026). It waits for the CEO's spot-check and merge approval.

**Date:** 2026-11-30 · **Brief:** [BRIEF.md](BRIEF.md) · **Odds, written before any result:** [build/ODDS.md](build/ODDS.md) · **Technical calls:** [decision 0061](../../docs/decisions/0061-qb-talent-build.md) · **MLflow experiment:** `qb-talent`, run `8d3aa1042522416892448b6220ec5485` (the six saved histories) · **Champion:** none registered yet (it waits for the merge; decision 0061, call 41) · **Reports:** `build/*.txt`, gains per season in `build/gains_by_season.csv`

## In short

- **The simplest rung ships at both horizons.**
  - **Next season:** his pulled EPA per dropback times the second pull's slope removes 15.6% of the squared error (90% +5.6% to +24.7%) on 2016-2024 and 20.1% on 2010-2015. Nothing above it beats it: not his new team's context, not the credit split, not the rating at season end.
  - **In season:** pooling his last two seasons (δ 0.5) beside the opponent's pooled allowed rate beats the plain update. Next game +2.34% (+1.71 to +2.97), rest of season +2.88% (+1.05 to +4.74).
- **The play-by-play rating doesn't ship.** It ties the pooled rate on the next game (+0.55%) and loses on the rest of the season (−6.2%).
- **His value in points is real but larger than the market's move.** The closing spread moves 0.55 points per point of our value (0.45 to 0.67); the actual margin moves 0.80 (0.51 to 1.09).
- **H136 (designed runs apart) fails as worded:** designed runs a game are his (0.92 for stayers), but their efficiency isn't.

**Against the frame** ("FIP for quarterbacks": a short list he owns and a long list that's his fielders' and luck's):
- **The score failed, as the exploration already found.** The brief expected a score from the screened stats to beat his pulled EPA by about +3%. No combination did: the context, the credit split and the rating all tie.
  - The FIP analogy holds for *description* (the map sorts the stats as expected), not for *forecasting*: his own EPA per dropback, pulled, already carries what the stats he owns would add.
  - Baseball's FIP beats ERA because a pitcher's season has few balls in play. A QB's season has 500 dropbacks, and EPA's noise averages out faster than the fielders' share can be split off.
- **Movers carry less of EPA and CPOE than the frame expected,** at the 200 floor. CPOE keeps 32% (−9% to +76%) and EPA none (−3%), against "a third to a half".
  - At the 100 floor both keep about half, and 2006-2015's movers keep more of CPOE (69%) than 2016-2024's (12%). That's suggestive of a changing league, or of small samples (60 movers).
- **Matched, one line each:**
  - scrambles, depth and past-the-sticks repeat and follow him;
  - interceptions, YAC and drops sit in "matters but not his" (H129 held on 2006-2024);
  - sacks are mostly not his once he moves (kept 48%);
  - the room is small (rung 1 removes 16-20%).

**Scorecard:** [build/](build/) and the MLflow run · **Vault:** closed, not opened (its odds and pass rules are in ODDS.md and below) · **Versions tried:** 1 attempt logged (plus re-runs of next season and value after the roster fix, decision 0061, call 33)

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | **Next season:** rung 1 beats the league average clearly on both windows (+15.6%, +20.1%) and beats all 19 shuffled copies (their best +0.28%). **In season:** rung 2 beats rung 1 clearly on the next game (both windows) and the rest of the season (2016-2024; a tie on 2010-2015, −0.05% to +7.63%, not a reversal) |
| Calibration and range coverage | 80% ranges on 2016-2024. **Next season:** 82.6% (300+ dropbacks 83.4%, under 300 73.7%). **Next game:** 81.5%; the rating's 81.0%. **Rest of season:** 75.7%, too narrow (I244) |
| Leakage | All five pass (`build/leakage.txt`): the code scan; known-at (79 late roster rows now left out, call 33); future deletion at 8 cutoffs (154 games, 0 values moved); test labels (0 of 4 moved, 4 of 4 next seasons moved); the vault (no season after 2024) |
| Football sanity (CEO review date) | Below; waiting for the CEO |
| CEO spot-check (date) | Waiting; a suggestion is under "Open questions" |

## Hunch verdicts

Copied into [`projects/HUNCHES.md`](../HUNCHES.md). Closing a hunch is the CEO's: these are proposals.

| # | Hunch | Verdict (proposed) | Evidence, with its size |
|---|---|---|---|
| H136 | Separate runs and passes (the CEO's 60%) | **failed as worded** (proposed) | Separate pulls against one pull on all his plays: +0.87% (−0.53 to +2.11), a tie, on 2016-2024; +0.11% on 2010-2015. **Real?** In part: designed runs a game are his (stayers 0.92, split halves 0.92), but their EPA a carry shows no spread (split halves stepped up +0.11, −0.20 to +0.38, at 20+ carries; stayers −0.09). **Pays?** No: his pulled run rate is worse than the league's premium (−1.15%). The premium itself is +0.111 EPA a carry (20+-run seasons). Claude's odds: 15% as worded |
| H129 | High impact, no predictive power (closed held, 2026-11-27) | **re-read on 2006-2024: still held** | Interceptions: 22.5% of game EPA per dropback alone; stayers repeat 0.14 (+0.02 to +0.24), opponent-adjusted 0.15; movers −0.04. Kept in his rate, shown as luck (the history's `card = "luck"`) |

## Terms

- **Rung 2's pool:** this season's earlier dropbacks, last season's and the season before, weighted 1, δ, δ² (δ chosen each season; 0.5 in every test season), shrunk by k.
- **The opponent's pooled allowed rate:** the defense's EPA per dropback allowed in this season's earlier games, plus half of last season's, shrunk by kd dropbacks (kd chosen each season; 2000-8000 on the test seasons).
- **A backup start:** the starter (`team_game.qb_id`) isn't the usual starter (most dropbacks in the team's earlier games; in week 1, last season's main QB if he's on the first-game roster).
- **The value card:** the history's `card` column (his, luck, not his, teammates, defense, neither): how a stat is shown on his card.

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F180 | **Next season, his pulled EPA per dropback is the forecast.** Rung 1 removes 15.6% (+5.6 to +24.7) of next season's squared error, 2016-2024 (20.1% on 2010-2015). His team's context (+1.6%), the credit split (+2.2%), both together (+3.0%) and the season-end rating (+0.5%) all tie with it. It's carried unevenly: 2016, 2017 and 2019 are slightly negative, 2021 +43% | `next_season.txt`, gains by season | strong (ships) | QBs with 200+ dropbacks both seasons; 100+ reads the same |
| F181 | **In season, pool the last two seasons and read the opponent.** Rung 2 beats the season-only update by +2.34% (+1.71 to +2.97) on the next game, positive in 8 of 9 test seasons (2022 −0.8%), and +1.69% on 2010-2015. The pool alone gives +0.90%; the opponent's allowed rate adds the rest. For the rest of the season the gain (+2.88%) is all the pool's: the opponent adds nothing there | `in_season.txt` | strong (ships) | QB games with 15+ dropbacks |
| F182 | **The play-by-play rating chases recent games.** With its drifts chosen walk-forward from 2006 it ties rung 2 on the next game (+0.55%, −0.08 to +1.29) and loses on the rest of the season (−6.23%, −9.24 to −3.30). Its chosen drifts are smaller than the fifth look's (QB season 0.0005 against 0.005). Without the opponent it is worse than the pool | `in_season.txt` | strong | in season |
| F183 | **A QB's designed runs a game are his; their efficiency isn't.** Runs a game: stayers 0.92, movers 0.38 (kept 42%), split halves 0.92 stepped up. EPA a carry at 20+ carries: split halves +0.11 (−0.20 to +0.38), stayers −0.09 (61 pairs); stabilization's k diverges. The premium a designed run in 20+-run seasons is +0.111 EPA a carry (+0.106 on 2016-2024); seasons under 10 runs average −0.5 (broken plays) | `runs.txt` | strong | QB seasons, 2006-2024 |
| F184 | **His value in points:** an average usual starter is worth +2.05 points a game against a replacement (passing +1.99, running +0.06; 10th to 90th percentile −1.1 to +5.2); the best seasons +9.1 (Mahomes 2019). Replacement level from backups' pulled rates is −0.027 EPA a dropback, and **it's too kind**: the shipped forecast runs 0.074 EPA a dropback too high on backup starts (miss lenses) | `value.txt`, `talent/misses.parquet` | suggestive (an output; its level is a call) | team-games 2008-2024 |
| F185 | **The market moves about half a point per point of our value.** Within a team-season, the closing spread moves 0.55 (0.45 to 0.67) points per point of the starter-less-usual value difference on 2016-2024 (0.37 on 2008-2015); the actual margin moves 0.80 (0.51 to 1.09). The margin beyond the spread reads 0.22 (−0.00 to 0.43) over 2008-2024, a reading after the run (I241) | `value.txt` | suggestive | regular-season starter changes |
| F186 | **The map on 2006-2024:** scrambles (stayers 0.81, kept 103%), out of the pocket and throwaways (2022+) follow him; depth and past the sticks follow him and matter a little; PFR's bad throws follow him (kept 132%, 2018+) and move CPOE (29.6%). CPOE and EPA per dropback repeat for stayers (0.53, 0.43) but movers keep 32% and none at the 200 floor, about half at 100 (I198 failed as worded). Interceptions, YAC and drops: big, not his | `map.txt`; the `map` history | strong for the 2006+ stats; weak for FTN's (45 QBs) | QB seasons |
| F187 | **The style ability is consistent and unpaid.** It repeats 0.62 for stayers and 0.38 for movers, and its lists read right (2024's scramblers: Richardson, Jackson, Nix; pocket: Tagovailoa, Minshew, Rodgers). Beside each outcome's own baseline it adds nothing to next season's sack rate (+0.5%, tie), his rushing yards (−2.0%, worse) or his team's pass rate over expected (−1.5%, tie) | `style.txt` | strong (no pay) | QB seasons 2016-2024 |
| F188 | **Downstream, the shipped rate helps the yardstick's QB passing yards next game.** +1.09% (+0.23 to +1.85) beside participation, beating 19 copies (their best +0.31%); his part alone +0.70% (a tie). Rest of season: a tie. Beside team-efficiency's published offense rating, our starter difference adds nothing to the team's EPA per dropback (backup starts −1.4%, every game −0.2%) | `downstream.txt`, `downstream_team.txt` | suggestive (one board, small) | the yardstick's passing board; team-efficiency v1 |
| F189 | **The ranges are honest, except for the rest of the season.** 80% coverage: next season 82.6% (under 300 dropbacks 73.7%), next game 81.5%, the rating's next game 81.0%, rest of season 75.7%: the rest-of-season range leaves out the drift of his talent over the weeks left (I244) | `history.txt`, `next_season.txt`, `in_season.txt` | strong | all |

## The ladder

| Rung | Method | Result vs the rung below | Takeaway carried forward |
|---|---|---|---|
| **Next season** | | | |
| 1 | His pulled EPA × the second pull's slope | +15.6% against the league (+5.6 to +24.7); 19 of 19 copies | **Ships** |
| 2 | + his next team's context (receivers, line, run game, pace, schedule) | +1.57% (−2.39 to +5.47), tie; movers +0.7% (earlier seasons' movers +26%, I240) | The receivers' catch over expected carries the weight (+0.78) |
| 3 | The credit split (I196) | +2.22% (−0.86 to +5.12), tie | The inner walk picks the heaviest penalty: his ridge term ≈ his own rate |
| 4 | Rungs 2 and 3 | +2.96% (−1.80 to +7.61), tie | |
| 5 | The rating at season end (I224) | +0.49% (−8.38 to +7.96), tie; movers −16.1% | It carries his old team's offense; clear only on 2010-2015 at the 100 floor (+8.06%, a reading) |
| **In season** | | | |
| 1 | The first update (season-start value as k dropbacks of prior) | next game +4.55%, rest +16.56% against the league | |
| 2 | The pool (δ 0.5) + the opponent (I221) | next game +2.34% (+1.71 to +2.97); rest +2.88% (+1.05 to +4.74) | **Ships**; the opponent's shrink sits at the grid's edge (I243) |
| 3 | The rating with the opponent (I224) | next game +0.55% (−0.08 to +1.29), tie; rest −6.23%, worse | Doesn't ship; saved as a reading |

Trees weren't run: rung 4 didn't beat rung 1 (the brief's condition).

## Where it misses

The next-game forecast (rung 2), 2016-2024, QB games with 15+ dropbacks, with `pcf.validation.misses` (lens list 2026-11-15, method 2026-11-03), saved beside the talent history (`misses.parquet`; `build/misses.txt`, `python -m pcf.experts.qb_talent.run misses`). A first run from a scratch script flagged rookies (−0.039, −0.069 to −0.007, 512 games) as the fifth tag; the package's run, with another week resample, flags big favorites instead. The overall average miss is −0.011 EPA a dropback.

| Lens | Group | Rows | Average miss (actual − predicted) | 90% interval | Idea |
|---|---|---|---|---|---|
| team change (before) | QB changed in season, games 1-4 | 1,133 | −0.063 | −0.077 to −0.047 | I242 (N4, with I54, I68) |
| depth (before) | depth 2 | 532 | −0.059 | −0.081 to −0.038 | I242 |
| player change (before) | new to the team, weeks 1-4 | 243 | −0.062 | −0.096 to −0.031 | I240 |
| week (before) | 10-14 | 1,339 | −0.022 | −0.037 to −0.008 | |
| team points (after, diagnostic) | under 17 | 1,309 | −0.234 | −0.246 to −0.222 | |
| margin (after, diagnostic) | lost by 14+ | 862 | −0.248 | −0.263 to −0.233 | |
| flagged: backup QB start (before) | true | 765 | −0.074 | −0.101 to −0.048 | **I242** |
| flagged: a same-position teammate Out (before) | true | 256 | −0.066 | −0.115 to −0.022 | I242 (the same games) |
| flagged: new to the team (before) | true | 846 | −0.042 | −0.070 to −0.018 | I240 |
| flagged: a big favorite (before) | true | 295 | +0.039 | +0.003 to +0.077 | |
| flagged: cold or windy game (after) | true | 493 | −0.053 | −0.093 to −0.012 | (environment's tax, N12) |

**The pattern:** the forecast is too kind to QBs we know little about (backups, depth-2 QBs, newcomers; rookies in the first run), and a little harsh on big favorites. They're pulled toward the league average, and their true level is below it. I242 tests a lower prior for them.

## Football sanity

- **2025's priors** (input season 2024, 300+ dropbacks), EPA a dropback over the league, with 80% ranges:
  - **top:** Lamar Jackson +0.11 (−0.01 to +0.23), Josh Allen +0.09, Jared Goff +0.08, Baker Mayfield +0.06, Tua Tagovailoa +0.05, Brock Purdy, Jayden Daniels, Joe Burrow +0.04;
  - **bottom:** Will Levis −0.08, Gardner Minshew −0.06, Cooper Rush −0.05, Daniel Jones, Jameis Winston, Caleb Williams −0.04.
  - It reads right. Mahomes isn't in the top 8 after a down 2024 by EPA, which is what this rate sees.
- **The most valuable starter each season** (points a game): Brady 2016-2017, Mahomes 2018-2023 (best +9.1 in 2019), Josh Allen 2024.
- **Designed runs a game, 2024:** Hurts 6.0, Fields 5.6, Richardson 5.3, Jackson 4.8.
- **The style ability's lists** (F187) match reputation.
- **The least valuable starters, 2024 week 18:** Rattler −4.8 (a backup start), Bryce Young −3.5, Zappe −2.8.
- **Nothing defies football logic.** The one thing to flag is the replacement level, which is too kind (F184).

## The case against

- **Nine test seasons, about 26 QBs each, and one carries the next-season gain.** Rung 1's gain is +43% in 2021 and slightly negative in 2016, 2017 and 2019, so "+15.6%" is a lumpy average. The interval (+5.6 to +24.7) already shows it, and 2010-2015 agrees (+20.1%), but the 2025 season could easily land near 0.
- **The in-season gain is small and partly a shrink at a grid's edge.** The opponent's part chose kd = 8000 dropbacks (the edge) in most seasons, so its weight may be under-tuned (I243). The pool's δ is 0.5 every season, which is reassuring. But 2022 is negative (−0.8%), and 2024 is +0.1%: the gain may be fading as offenses converge.
- **The market check isn't a clean experiment.** Starter changes within a team-season come mostly from injuries, and an injured starter's team loses other things too (the line, the play-caller's trust). The spread's 0.55 against the margin's 0.80 could mean the market under-reacts to our points, or that our value is inflated by the same injuries that move the margin. Only the margin beyond the spread (0.22, −0.00 to 0.43) would show an edge, and it's a reading after the run, not pre-registered.
- **Value in points is only as good as replacement level,** and the miss lenses say ours is too kind (backups' forecasts run 0.074 a dropback high). A harsher replacement makes every starter worth more and the market's slope smaller still.
- **The usual-starter rule can misread a benching.** A planned switch (a rookie taking over) is counted as a backup start for weeks, until his dropbacks pass the old starter's.
- **The map's FTN rows are 45 QBs over three seasons:** their corners (the read, catchable, interception-worthy) are weak. The 2006+ stats carry the findings.
- **What would check it:** the 2025 vault (once, at the CEO's call), and the 2026 live season through the ledger.

## Pitfalls

- **The premium's sign flipped** until seasons with under 10 designed runs were dropped: they're broken plays (−0.5 a carry), not designed runs (call 17).
- **The roster has 79 rows stamped after their game,** and three reached the next-season context before `D.roster()` filtered them out (call 33). Every expert reading `player_game.roster` for "who was there" should filter by kickoff the same way.
- **A future-deletion window longer than a day can hold a team's two games.** The 7-day first try "moved" 58 values without any leak (call 32).
- **Grids that keep choosing their edge** (the ridge's penalty, the opponent's kd): extended once, they chose the new edge again.

## Not looked at

- **Trees:** not run, since rung 4 didn't beat rung 1 (the brief's condition).
- **The next-season board on the yardstick:** it doesn't exist. Only next game and rest of season were scored.
- **VOE's plus-minus and skill-over-expected's trait table beside the credit split:** not read. The credit split tied, so there was nothing to compare against.
- **Playoffs:** regular season only.

## Could be improved

1. **A harsher prior for QBs we know little about** (I242): backups, rookies and newcomers start below the league, not at it.
2. **The rest-of-season range** (I244): add his talent's drift over the weeks left.
3. **The opponent's shrink** (I243): a grid that doesn't stop at its edge, or the defense's rating from the play-by-play model alone.
4. **The context for movers only** (I240): it gained +26% for 2010-2015's 15 movers, +0.7% for 2016-2024's 36.

## Don't redo

- **The credit split as a next-season rung** (I196): with the heaviest penalty it re-reads his own rate.
- **The rating at season end as a next-season rung** (I224): movers −16%.
- **The style ability as a feature for sacks, rushing or pass rate** (I197).
- **His designed-run EPA a carry as his own rate:** use the league's premium (H136's re-test).
- **The rating's drifts fit on two seasons:** walk-forward picks smaller season drifts.

## Interface card

Also in this project's `interface` block in `registry.yaml`.

| | |
|---|---|
| **Inputs** | `play.pbp` (2006 on), `player_game.roster` (known by kickoff), `team_game` schedule, pregame (the closing spread, the starter), result and pace (live view); participation, FTN, NGS and PFR for the map and the style ability only (retrospective view); stabilization's k and second pull, fit here walk-forward (`pcf.validation.stabilize`) |
| **Outputs** | `outputs/qb-talent/<variant>/<run_id>/history.parquet`, run `8d3aa1042522416892448b6220ec5485`; mean, q10, q50, q90 (80% ranges). `talent`: talent_epa_per_dropback, next_game_epa_per_dropback (**rung 2, the shipped forecast**), rest_epa_per_dropback, keyed game_id, gsis_id. `rating`: rating_qb, rating_opponent_defense (a reading). `value`: value_points_game, value_points_rest_of_season, keyed game_id, team (gsis_id the starter), with pass_value, run_value, repl, repl_runs, premium, exp_db, backup, usual, usual_value. `next_season`: epa_per_dropback_next_season (**rung 1**), keyed gsis_id, season (target), with input_season, n_dropbacks. `traits`: designed_runs_per_game, run_value_per_game, interception_rate (card luck), style_ability. `map`: stayers_r, movers_r, share_kept, share_of_epa, share_of_cpoe by stat and floor, with corner, card, lo90, hi90 |
| **Level of detail** | QB-game (talent, rating), team-game (value), QB-season (next season, traits), stat (map) |
| **Interval** | before every game from 2007 (value from 2008); next season for targets 2010-2025 (2025 the priors) |
| **Cadence** | in_season (talent, rating, value); retrospective (next_season, traits, map) |
| **Known at** | in-season rows at their kickoff; retrospective rows 1 March after the input season |
| **How to use it** | His EPA per dropback is over the situation and over the league average, in EPA a dropback; for a team rating use `talent_epa_per_dropback` (his part only). Value is in points a game against a replacement, with the caveat that replacement is too kind (F184). Interceptions are luck on his card, but stay in his rate. Under 300 dropbacks, next season's range runs narrow (73.7%) |
| **Feeds** | team-efficiency and Elo (N4's I54, I68, I85), the crude forecaster's passing board (F188; a yardstick change, the CEO's call), player-opportunity, betting on backup starts (market's exploration, I241) |

## The vault (2025): kept closed

Its odds and pass rules were written before any result (ODDS.md):
- **Next season:** rung 1 beats the league average on 2025 (200+ dropbacks in 2024 and 2025), interval above 0. 85%, about +14% (0% to +28%).
- **Next game:** rung 2 beats rung 1 on 2025's games with 15+ dropbacks, interval above 0. 70%, +2% (0 to +4%).
- **The market check:** 2025's slope interval includes the test seasons' middle (0.55). 75%.

## The odds, scored against ODDS.md

The downstream bet on team-efficiency's misses (40%; size "a third of −0.024") failed and isn't sized in these units. The vault's bets wait.

| | Events | Result |
|---|---|---|
| Verdicts with a lean (odds not 50%) | 32 | **27 went the way the odds leaned.** The 5 against:<br>- the rating beats rung 2 next game (60%, a tie);<br>- the drifts land within a factor of 3 of the fifth look's (60%; the QB season drift is 10 times smaller);<br>- I198's movers keep half (65%);<br>- the pool alone is clear on the next game (40%, it was: +0.90%);<br>- the yardstick (45%, the shipped rate was clear)<br><br>The three at 50%: some rung above 1 ships (no), the rating's range in 75-85% (yes), I199's interval includes 1 (no) |
| 80% size ranges | 28 | **23 inside (82%).** Missed:<br>- the rating on the rest of season (−6.2%, against −1 to +2);<br>- replacement level (−0.027, against −0.15 to −0.03);<br>- I199's middle (0.55, against 0.6 to 1.1);<br>- the rating against the plain update on the next game (+2.88%, against +0.2 to +2);<br>- the shipped rate on the yardstick (+1.09%, against −0.1 to +0.8) |

The ranges landed 82%, close to 80%: W19's shapes did their job. Two of the five range misses and two of the five verdict misses are the rating's. It moved more than anything else, both ways: better than the plain update, worse than the pool.

## Ideas run and not run (W17)

- **Run:**
  - **I196:** killed, a tie.
  - **I197:** killed.
  - **I198:** killed as worded.
  - **I199:** graduated in part: clear of 0, but not 1.
  - **I221:** graduated; it ships as rung 2.
  - **I224:** killed as a shipped rung, kept as a reading.
  - **H136:** proposed failed.
  - **H129:** re-read, held.
- **Times (W18), from the reports' Started and Ended lines** (the last full run of each, local time, 29 November): next season 23:54 (re-run after the roster fix), in season 23:38, the map with I198 and H129 23:43-23:44, H136 23:40, I197 23:45, value with I199 23:54, downstream 23:46-23:48, the checks 23:52-23:54, the history 23:57-23:58.
- **Fitting ideas not run, each with its reason:**
  - **I51** (a probable starting QB): homed in player-opportunity (the CEO, 2026-11-28).
  - **I54, I68, I85** (the misses after a QB change): in night batch N4. They need this build's saved rating and value, which exist now. Their batch runs them together with I242.
  - **I120** (thrown touchdowns as a mixture): N3. It needs td-expert's walk, not this one.
  - **I99** (measure each player on the outcome nearest his job): N8. It's a composite across positions.
  - **I173** (a movers' pull): N2. It is stabilization v2's, and I240 joins it there.
  - **I226** (the league's drift in every long walk): N6. Our targets are centred by season, so a league drift can't show here.
  - **I227** (the opponent in every next-game player forecast): N5. It's for receivers and backs. Our QB result (the opponent adds +1.4 of rung 2's +2.3 points) is its evidence, and I243 joins it.
- **New ideas** (in IDEAS.md, with odds and homes):
  - **I240:** the context for movers only (N2).
  - **I241:** the margin beyond the spread on starter changes (market's exploration).
  - **I242:** a lower prior for QBs we know little about (N4).
  - **I243:** the opponent's shrink past its edge (N5).
  - **I244:** the rest-of-season range's drift (N6).
  - **I245:** the season-end rating for thin QBs (N4).

## Open questions for the CEO

1. **H136: do you close it failed?**
   - **Why it matters:** the history now shows designed runs a game as his, with his runs valued at the league's premium. His own efficiency a carry is not used.
   - **Claude's proposal:** failed as worded (real in part: the count is his; doesn't pay).
2. **Replacement level: a typical backup, or something harsher?**
   - **Why it matters:** it sets every value in points. Ours (−0.027 EPA a dropback, backups' pulled rates) is too kind, since backups play worse than their pulled rates say (F184).
   - **The options:** keep it; take backups' actual results; or define replacement as a street free agent (a product call: what "worth" means to the user).
3. **Should qb-talent's rate become a standard yardstick input** for passing yards?
   - **Why it matters:** it's clear next game (+1.09%) and beats 19 copies. It's a yardstick change, so it's your call, like I145.
4. **The rating: keep saving it as a reading for I54 and I68, or drop it?**
   - **Why it matters:** it ties on the next game and loses on the rest of the season, but it's the most natural "coherent story" (a rating that moves game by game) for a card or a dashboard.
5. **The vault: keep it closed** (Claude's default, as the task said), **or open it once** for next season and next game?
6. **Spot-check suggestion:** the market slope. The spread moves 0.55 per point of our value while the margin moves 0.80. Walking through the starter-change games (which teams, injuries or benchings, the spread's move against ours) would show whether the market under-reacts or our value is inflated. The alternative is the backup-start miss (−0.074).
