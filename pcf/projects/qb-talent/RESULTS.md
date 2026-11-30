# Results: QB true talent (`qb-talent`)

> Written by Claude when the build finished (the night of 29-30 November 2026). **Updated 2026-11-30 with the CEO's answers and spot-check, which changed what ships (v2, below).** It waits for the CEO's merge approval.

**Date:** 2026-11-30 · **Brief:** [BRIEF.md](BRIEF.md) · **Odds, written before any result:** [build/ODDS.md](build/ODDS.md) · **Technical calls:** [decision 0061](../../docs/decisions/0061-qb-talent-build.md) · **MLflow experiment:** `qb-talent`, run `cfa68589a8f64f238f565524d81c34f5` (v2, the six saved histories; v1's run `8d3aa1042522416892448b6220ec5485` is the one the spot-check read) · **Champion:** none registered yet (it waits for the merge; decision 0061, call 41) · **Reports:** `build/*.txt`, gains per season in `build/gains_by_season.csv`

## In short

- **The CEO's spot-check changed what ships (v2, 2026-11-30).** On backup starts the shipped next-game forecast ran 0.086 EPA a dropback too high (721 games, 2016-2024): below zero in 9 of 9 seasons and on 2010-2015 (−0.056), and no shuffled copy of the tag reaches it.
  - **v2's next-game forecast** adds a walk-forward backup-start offset (the earlier seasons' mean miss on backup starts, about −0.07). It gains +1.26% (+0.78 to +1.85) on every QB game, positive in 9 of 9 test seasons, and +0.62% (+0.06 to +1.24) on 2010-2015.
  - **v2's replacement level** is backup starts' actual EPA a dropback, averaged over earlier seasons (−0.095 in 2024, against v1's −0.026), as the CEO allowed ("we can use a generalized value for replacement level"). An average usual starter is now worth +4.63 points a game, not +2.05.
- **The simplest rung ships at both horizons.**
  - **Next season:** his pulled EPA per dropback times the second pull's slope removes 15.6% of the squared error (90% +5.6% to +24.7%) on 2016-2024 and 20.1% on 2010-2015. Nothing above it beats it: not his new team's context, not the credit split, not the rating at season end.
  - **In season:** pooling his last two seasons (δ 0.5) beside the opponent's pooled allowed rate beats the plain update. Next game +2.34% (+1.71 to +2.97), rest of season +2.88% (+1.05 to +4.74). v2 adds the backup-start offset to the next game.
- **The play-by-play rating doesn't ship.** It ties the pooled rate on the next game (+0.55%) and loses on the rest of the season (−6.2%).
- **His value in points is real, and the market moves about two thirds of it.** With v2, the closing spread moves 0.65 points per point of our value (0.58 to 0.72) and the actual margin 0.77 (0.58 to 0.96). v1's 0.55 against 0.80 was mostly our forecast being too kind to backups, not the market under-reacting: the margin beyond the spread is now 0.00 (−0.16 to 0.15) over 2008-2024.
- **H136 (designed runs apart) failed** (the CEO closed it, 2026-11-30): designed runs a game are his (0.92 for stayers), but their efficiency isn't.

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

**Scorecard:** [build/](build/) and the MLflow run · **Vault:** closed, not opened (its odds and pass rules are in ODDS.md and below) · **Versions tried:** 2 attempts logged (v1 on 29 November, plus re-runs of next season and value after the roster fix, decision 0061, call 33; v2 after the spot-check, calls 43-45)

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | **Next season:** rung 1 beats the league average clearly on both windows (+15.6%, +20.1%) and beats all 19 shuffled copies (their best +0.28%). **In season:** rung 2 beats rung 1 clearly on the next game (both windows) and the rest of the season (2016-2024; a tie on 2010-2015, −0.05% to +7.63%, not a reversal). **v2's offset** beats rung 2 on the next game on both windows (+1.26%, +0.62%), 9 of 9 test seasons positive |
| Calibration and range coverage | 80% ranges on 2016-2024. **Next season:** 82.6% (300+ dropbacks 83.4%, under 300 73.7%). **Next game:** 81.5% (v1 and v2 alike); the rating's 81.0%. **Backup starts' average miss:** −0.086 in v1, −0.014 (−0.032 to +0.004) in v2. **Rest of season:** 75.7%, too narrow (I244) |
| Leakage | All five pass (`build/leakage.txt`, re-run on v2's code 2026-11-30: 16 files, 48 named reads): the code scan; known-at (79 late roster rows now left out, call 33); future deletion at 8 cutoffs (154 games, 0 values moved); test labels (0 of 4 moved, 4 of 4 next seasons moved); the vault (no season after 2024) |
| Football sanity (CEO review date) | Below; waiting for the CEO |
| CEO spot-check (date) | **2026-11-30, the backup-start miss** (the CEO: "spot check the backup-start miss please."): **real, and it changes what ships** (v2; "The spot-check" below, `build/spotcheck_backup.txt`) |

## Hunch verdicts

Copied into [`projects/HUNCHES.md`](../HUNCHES.md). Closing a hunch is the CEO's: H136 was closed failed on 2026-11-30 ("yes close h136 as failed").

| # | Hunch | Verdict (proposed) | Evidence, with its size |
|---|---|---|---|
| H136 | Separate runs and passes (the CEO's 60%) | **failed** (closed by the CEO, 2026-11-30, as proposed) | Separate pulls against one pull on all his plays: +0.87% (−0.53 to +2.11), a tie, on 2016-2024; +0.11% on 2010-2015. **Real?** In part: designed runs a game are his (stayers 0.92, split halves 0.92), but their EPA a carry shows no spread (split halves stepped up +0.11, −0.20 to +0.38, at 20+ carries; stayers −0.09). **Pays?** No: his pulled run rate is worse than the league's premium (−1.15%). The premium itself is +0.111 EPA a carry (20+-run seasons). Claude's odds: 15% as worded |
| H129 | High impact, no predictive power (closed held, 2026-11-27) | **re-read on 2006-2024: still held** | Interceptions: 22.5% of game EPA per dropback alone; stayers repeat 0.14 (+0.02 to +0.24), opponent-adjusted 0.15; movers −0.04. Kept in his rate, shown as luck (the history's `card = "luck"`) |

## Terms

- **Rung 2's pool:** this season's earlier dropbacks, last season's and the season before, weighted 1, δ, δ² (δ chosen each season; 0.5 in every test season), shrunk by k.
- **The opponent's pooled allowed rate:** the defense's EPA per dropback allowed in this season's earlier games, plus half of last season's, shrunk by kd dropbacks (kd chosen each season; 2000-8000 on the test seasons).
- **A backup start:** the starter (`team_game.qb_id`) isn't the usual starter (most dropbacks in the team's earlier games; in week 1, last season's main QB if he's on the first-game roster).
- **The backup-start offset (v2):** in a backup start, the starter's next-game forecast adds the mean miss of the forecast on backup starts in earlier seasons (2007 on, 15+ dropbacks): one number a season, about −0.07 EPA a dropback.
- **Replacement level (v2):** backup starters' actual EPA a dropback in backup starts of earlier seasons (2007 on, 15+ dropbacks, dropback-weighted): one generalized number a season, never the individual backup. v1's was their mean pre-game forecast.
- **The value card:** the history's `card` column (his, luck, not his, teammates, defense, neither): how a stat is shown on his card.

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F180 | **Next season, his pulled EPA per dropback is the forecast.** Rung 1 removes 15.6% (+5.6 to +24.7) of next season's squared error, 2016-2024 (20.1% on 2010-2015). His team's context (+1.6%), the credit split (+2.2%), both together (+3.0%) and the season-end rating (+0.5%) all tie with it. It's carried unevenly: 2016, 2017 and 2019 are slightly negative, 2021 +43% | `next_season.txt`, gains by season | strong (ships) | QBs with 200+ dropbacks both seasons; 100+ reads the same |
| F181 | **In season, pool the last two seasons and read the opponent.** Rung 2 beats the season-only update by +2.34% (+1.71 to +2.97) on the next game, positive in 8 of 9 test seasons (2022 −0.8%), and +1.69% on 2010-2015. The pool alone gives +0.90%; the opponent's allowed rate adds the rest. For the rest of the season the gain (+2.88%) is all the pool's: the opponent adds nothing there. **v2 (the spot-check):** a walk-forward backup-start offset on the next game adds +1.26% (+0.78 to +1.85) on every QB game (+7.72% on backup starts), 9 of 9 test seasons positive (2023 +0.6%, 2024 +0.3%, the smallest), and +0.62% (+0.06 to +1.24) on 2010-2015 | `in_season.txt`, `spotcheck_backup.txt` | strong (ships) | QB games with 15+ dropbacks |
| F182 | **The play-by-play rating chases recent games.** With its drifts chosen walk-forward from 2006 it ties rung 2 on the next game (+0.55%, −0.08 to +1.29) and loses on the rest of the season (−6.23%, −9.24 to −3.30). Its chosen drifts are smaller than the fifth look's (QB season 0.0005 against 0.005). Without the opponent it is worse than the pool | `in_season.txt` | strong | in season |
| F183 | **A QB's designed runs a game are his; their efficiency isn't.** Runs a game: stayers 0.92, movers 0.38 (kept 42%), split halves 0.92 stepped up. EPA a carry at 20+ carries: split halves +0.11 (−0.20 to +0.38), stayers −0.09 (61 pairs); stabilization's k diverges. The premium a designed run in 20+-run seasons is +0.111 EPA a carry (+0.106 on 2016-2024); seasons under 10 runs average −0.5 (broken plays) | `runs.txt` | strong | QB seasons, 2006-2024 |
| F184 | **His value in points (v2):** an average usual starter is worth +4.63 points a game against a replacement (passing +4.56, running +0.06; 10th to 90th percentile +1.4 to +7.8); the best seasons +11.9 (Mahomes 2022), Josh Allen 2024 +8.6; backup starters average −0.09, a replacement by construction. **Replacement level** is backup starts' actual EPA a dropback over earlier seasons, −0.087 to −0.098 a season (−0.095 in 2024). **The spot-check:** v1's level (backups' pulled forecasts, −0.026) was too kind because the forecast itself ran 0.086 a dropback too high on backup starters (721 games, 9 of 9 seasons, 2010-2015 −0.056, no shuffled copy reaches it); the miss is largest for QBs we've seen least (under 100 dropbacks before the game −0.141, 400+ −0.001) and in his first backup start (−0.117), and is there however he came in (usual starter Out or Doubtful −0.117, off the roster −0.088, planned −0.072, relief appearances −0.042) | `value.txt`, `spotcheck_backup.txt` | suggestive (an output; its level is a definition, the CEO's "generalized value") | team-games 2008-2024 |
| F185 | **The market moves about two thirds of a point per point of our value (v2).** Within a team-season, the closing spread moves 0.65 (0.58 to 0.72) points per point of the starter-less-usual value difference on 2016-2024 (0.50 on 2008-2015); the actual margin moves 0.77 (0.58 to 0.96; 0.37 on 2008-2015). The margin beyond the spread is 0.12 (−0.09 to 0.32) on 2016-2024 and 0.00 (−0.16 to 0.15) over 2008-2024: no sign the market under-reacts. v1 read 0.55, 0.80 and 0.22; the gap was our forecast's kindness to backups (F184) | `value.txt` | suggestive | regular-season starter changes |
| F186 | **The map on 2006-2024:** scrambles (stayers 0.81, kept 103%), out of the pocket and throwaways (2022+) follow him; depth and past the sticks follow him and matter a little; PFR's bad throws follow him (kept 132%, 2018+) and move CPOE (29.6%). CPOE and EPA per dropback repeat for stayers (0.53, 0.43) but movers keep 32% and none at the 200 floor, about half at 100 (I198 failed as worded). Interceptions, YAC and drops: big, not his | `map.txt`; the `map` history | strong for the 2006+ stats; weak for FTN's (45 QBs) | QB seasons |
| F187 | **The style ability is consistent and unpaid.** It repeats 0.62 for stayers and 0.38 for movers, and its lists read right (2024's scramblers: Richardson, Jackson, Nix; pocket: Tagovailoa, Minshew, Rodgers). Beside each outcome's own baseline it adds nothing to next season's sack rate (+0.5%, tie), his rushing yards (−2.0%, worse) or his team's pass rate over expected (−1.5%, tie) | `style.txt` | strong (no pay) | QB seasons 2016-2024 |
| F188 | **Downstream: rung 2 helps the yardstick's QB passing yards; v2's offset helps team-efficiency instead.** On passing yards next game, rung 2 without the offset (saved as `next_game_epa_per_dropback_rung2`) gives +1.09% (+0.23 to +1.85) beside participation, beating 19 copies (their best +0.31%); v2's shipped forecast ties (+0.20%, −0.36 to +0.72); rest of season ties for both. Beside team-efficiency's published offense rating, v2's starter difference adds +0.88% (+0.09 to +1.61) to the team's EPA per dropback on every team-game, 8 of 8 seasons positive (backup starts +3.66%, −0.74 to +7.45, a tie); v1's added nothing (−0.2%) | `downstream.txt`, `downstream_team.txt` | suggestive (one board each, small) | the yardstick's passing board; team-efficiency v1 |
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

**v1's** next-game forecast (rung 2, the one the CEO spot-checked), 2016-2024, QB games with 15+ dropbacks, with `pcf.validation.misses` (lens list 2026-11-15, method 2026-11-03), saved beside the talent history (`misses.parquet`; `build/misses.txt`, `python -m pcf.experts.qb_talent.run misses`). A first run from a scratch script flagged rookies (−0.039, −0.069 to −0.007, 512 games) as the fifth tag; the package's run, with another week resample, flags big favorites instead. The overall average miss is −0.011 EPA a dropback.

**v2** (`build/misses.txt` now holds its run): the overall miss is +0.000 (−0.007 to +0.007); backup starts no longer flag (their average miss −0.014, −0.032 to +0.004); depth 2 is −0.017 (−0.036 to +0.005) and games 1-4 after a QB change −0.022, from −0.059 and −0.063. Only cold or windy games (−0.053) and new to the team (−0.030) still flag. The table below is v1's.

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

**The pattern:** v1's forecast was too kind to QBs we know little about (backups, depth-2 QBs, newcomers; rookies in the first run), and a little harsh on big favorites. They're pulled toward the league average, and their true level is below it. v2's offset (I242, graduated in part) takes out the average. What's left follows how much of him we'd seen: on backup starts, under 100 dropbacks −0.069, 400+ +0.072 (v2 is now too harsh on experienced backups). I247 tests a prior that scales with it.

## Football sanity

- **2025's priors** (input season 2024, 300+ dropbacks), EPA a dropback over the league, with 80% ranges:
  - **top:** Lamar Jackson +0.11 (−0.01 to +0.23), Josh Allen +0.09, Jared Goff +0.08, Baker Mayfield +0.06, Tua Tagovailoa +0.05, Brock Purdy, Jayden Daniels, Joe Burrow +0.04;
  - **bottom:** Will Levis −0.08, Gardner Minshew −0.06, Cooper Rush −0.05, Daniel Jones, Jameis Winston, Caleb Williams −0.04.
  - It reads right. Mahomes isn't in the top 8 after a down 2024 by EPA, which is what this rate sees.
- **The most valuable starter each season** (points a game, v2): Brady 2016-2017, Mahomes 2018-2023 (best +11.9 in 2022), Josh Allen 2024.
- **Designed runs a game, 2024:** Hurts 6.0, Fields 5.6, Richardson 5.3, Jackson 4.8.
- **The style ability's lists** (F187) match reputation.
- **The least valuable starters, 2024 week 18 (v2):** Rattler −5.0, Zappe −3.0, Mac Jones −1.6, Mills −1.1, all backup starts.
- **Nothing defies football logic.** v1's one flag, a replacement level that was too kind, is fixed in v2 (F184). A good starter worth about 4.6 points a game against a backup sits in the range usually quoted for the QB-change spread adjustment.

## The case against

- **Nine test seasons, about 26 QBs each, and one carries the next-season gain.** Rung 1's gain is +43% in 2021 and slightly negative in 2016, 2017 and 2019, so "+15.6%" is a lumpy average. The interval (+5.6 to +24.7) already shows it, and 2010-2015 agrees (+20.1%), but the 2025 season could easily land near 0.
- **The in-season gain is small and partly a shrink at a grid's edge.** The opponent's part chose kd = 8000 dropbacks (the edge) in most seasons, so its weight may be under-tuned (I243). The pool's δ is 0.5 every season, which is reassuring. But 2022 is negative (−0.8%), and 2024 is +0.1%: the gain may be fading as offenses converge.
- **The market check isn't a clean experiment.** Starter changes within a team-season come mostly from injuries, and an injured starter's team loses other things too (the line, the play-caller's trust). v2's spread slope (0.65) against the margin's (0.77) is now a small gap, and the margin beyond the spread is about 0 over 2008-2024 (it was a reading after the run, never pre-registered).
- **v2's offset is one number for every backup start.** It's right on average and wrong by how much we'd seen of him: on backup starts, under 100 dropbacks before the game it still runs −0.069 too high, at 400+ it now runs +0.072 too low. I247's scaled prior (N4) is the fix; until it runs, an experienced backup's forecast (and value) is too harsh.
- **v2's offset gains on its own target but not on passing yards.** On the yardstick's passing board it ties (+0.20%), where rung 2 without it was clear (+1.09%). A guess: participation's snap and role inputs already price a backup's yards, and the offset's step is read as noise by the lasso. Hence the saved `next_game_epa_per_dropback_rung2` reading.
- **The replacement level is a definition** (the CEO's "generalized value"): the average backup start's actual EPA a dropback. A street free agent would be lower still; every starter's value moves with it, while the market slopes don't (they read value differences, where the level cancels).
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

1. **A prior that scales with how much we've seen of him** (I247): v2's flat backup-start offset is right on average, too kind under 100 dropbacks (−0.069) and too harsh at 400+ (+0.072).
2. **The rest-of-season range** (I244): add his talent's drift over the weeks left.
3. **The opponent's shrink** (I243): a grid that doesn't stop at its edge, or the defense's rating from the play-by-play model alone.
4. **The context for movers only** (I240): it gained +26% for 2010-2015's 15 movers, +0.7% for 2016-2024's 36.

## Don't redo

- **The credit split as a next-season rung** (I196): with the heaviest penalty it re-reads his own rate.
- **The rating at season end as a next-season rung** (I224): movers −16%.
- **The style ability as a feature for sacks, rushing or pass rate** (I197).
- **His designed-run EPA a carry as his own rate:** use the league's premium (H136's re-test).
- **The backup-start miss as an artefact:** the spot-check showed it in 9 of 9 seasons, on 2010-2015, against 2,000 shuffled copies and whichever way the backup came in.
- **The rating's drifts fit on two seasons:** walk-forward picks smaller season drifts.

## Interface card

Also in this project's `interface` block in `registry.yaml`.

| | |
|---|---|
| **Inputs** | `play.pbp` (2006 on), `player_game.roster` (known by kickoff), `team_game` schedule, pregame (the closing spread, the starter), result and pace (live view); participation, FTN, NGS and PFR for the map and the style ability only (retrospective view); stabilization's k and second pull, fit here walk-forward (`pcf.validation.stabilize`) |
| **Outputs** | `outputs/qb-talent/<variant>/<run_id>/history.parquet`, run `cfa68589a8f64f238f565524d81c34f5` (v2; v1 `8d3aa1042522416892448b6220ec5485`); mean, q10, q50, q90 (80% ranges). `talent`: talent_epa_per_dropback, next_game_epa_per_dropback (**rung 2 plus the backup-start offset, the shipped forecast**), next_game_epa_per_dropback_rung2 (rung 2 without it, a reading for the passing board), rest_epa_per_dropback, keyed game_id, gsis_id. `rating`: rating_qb, rating_opponent_defense (a reading). `value`: value_points_game, value_points_rest_of_season, keyed game_id, team (gsis_id the starter), with pass_value, run_value, repl (v2's averaged level), repl_v1, bk_off (the offset), repl_runs, premium, exp_db, backup, usual, usual_value. `next_season`: epa_per_dropback_next_season (**rung 1**), keyed gsis_id, season (target), with input_season, n_dropbacks. `traits`: designed_runs_per_game, run_value_per_game, interception_rate (card luck), style_ability. `map`: stayers_r, movers_r, share_kept, share_of_epa, share_of_cpoe by stat and floor, with corner, card, lo90, hi90 |
| **Level of detail** | QB-game (talent, rating), team-game (value), QB-season (next season, traits), stat (map) |
| **Interval** | before every game from 2007 (value from 2008); next season for targets 2010-2025 (2025 the priors) |
| **Cadence** | in_season (talent, rating, value); retrospective (next_season, traits, map) |
| **Known at** | in-season rows at their kickoff; retrospective rows 1 March after the input season |
| **How to use it** | His EPA per dropback is over the situation and over the league average, in EPA a dropback; for a team rating use `talent_epa_per_dropback` (his part only). Value is in points a game against a replacement (the average backup start, F184). The next-game forecast's backup-start offset is flat: too harsh on experienced backups until I247. For the yardstick's passing yards read `next_game_epa_per_dropback_rung2` (F188). Interceptions are luck on his card, but stay in his rate. Under 300 dropbacks, next season's range runs narrow (73.7%) |
| **Feeds** | team-efficiency and Elo (N4's I54, I68, I85; v2's starter difference is clear beside team-efficiency, F188), the crude forecaster's passing board (F188, `_rung2`; a standard yardstick input with the CEO's yes, I246), player-opportunity, betting on backup starts (market's exploration, I241) |

## The vault (2025): kept closed

Its odds and pass rules were written before any result (ODDS.md):
- **Next season:** rung 1 beats the league average on 2025 (200+ dropbacks in 2024 and 2025), interval above 0. 85%, about +14% (0% to +28%).
- **Next game:** rung 2 beats rung 1 on 2025's games with 15+ dropbacks, interval above 0. 70%, +2% (0 to +4%).
- **The market check:** 2025's slope interval includes the test seasons' middle (0.55). 75%. (Written for v1; v2's middle is 0.65. If the vault opens, both are read: v1's rule as written, v2's at 0.65.)

## The odds, scored against ODDS.md

The downstream bet on team-efficiency's misses (40%; size "a third of −0.024") failed and isn't sized in these units. The vault's bets wait.

| | Events | Result |
|---|---|---|
| Verdicts with a lean (odds not 50%) | 32 | **27 went the way the odds leaned.** The 5 against:<br>- the rating beats rung 2 next game (60%, a tie);<br>- the drifts land within a factor of 3 of the fifth look's (60%; the QB season drift is 10 times smaller);<br>- I198's movers keep half (65%);<br>- the pool alone is clear on the next game (40%, it was: +0.90%);<br>- the yardstick (45%, the shipped rate was clear)<br><br>The three at 50%: some rung above 1 ships (no), the rating's range in 75-85% (yes), I199's interval includes 1 (no) |
| 80% size ranges | 28 | **23 inside (82%).** Missed:<br>- the rating on the rest of season (−6.2%, against −1 to +2);<br>- replacement level (−0.027, against −0.15 to −0.03);<br>- I199's middle (0.55, against 0.6 to 1.1);<br>- the rating against the plain update on the next game (+2.88%, against +0.2 to +2);<br>- the shipped rate on the yardstick (+1.09%, against −0.1 to +0.8) |

The ranges landed 82%, close to 80%: W19's shapes did their job.

**The spot-check's bets** (ODDS.md, written 2026-11-30 before each run):
- **Verdicts:** 8 of 10 went the way the odds leaned. With the lean: the miss is real (85%), it holds on 2010-2015 (75%), injury starts miss more than planned ones (55%: −0.117 against −0.072), relief appearances run below zero (60%: −0.042, its interval touching +0.001), the averaged level sits below v1's (85%), the offset is clear on every QB game (55%), the margin's slope stays within 0.15 of 0.80 (60%: 0.77), the tag no longer flags (75%). Against: the spread's slope falls (70%: it rose, 0.55 to 0.65; the offset is a fixed step on every backup start, and the market prices a backup start much the same way), and the yardstick clears with the offset (65%: a tie).
- **80% size ranges:** 9 of 12 inside (75%). Out: the offset on every QB game (+1.26%, above +1.2%), the spread's slope (0.65, above 0.56) and the yardstick (+0.20%, below +0.4%). All three were the follow-ons' bets: the spot-check's own six ranges all landed. Two of the five range misses and two of the five verdict misses are the rating's. It moved more than anything else, both ways: better than the plain update, worse than the pool.

## Ideas run and not run (W17)

- **Run:**
  - **I196:** killed, a tie.
  - **I197:** killed.
  - **I198:** killed as worded.
  - **I199:** graduated in part: clear of 0, but not 1.
  - **I221:** graduated; it ships as rung 2.
  - **I224:** killed as a shipped rung, kept as a reading.
  - **H136:** failed (the CEO closed it, 2026-11-30).
  - **H129:** re-read, held.
  - **The CEO's spot-check (2026-11-30):** the backup-start miss is real; v2 ships the offset and the averaged replacement level (calls 43-45).
- **Times (W18), from the reports' Started and Ended lines** (the last full run of each, local time, 29 November): next season 23:54 (re-run after the roster fix), in season 23:38, the map with I198 and H129 23:43-23:44, H136 23:40, I197 23:45, value with I199 23:54, downstream 23:46-23:48, the checks 23:52-23:54, the history 23:57-23:58. **The spot-check, 30 November:** 08:24 (the spot-check), value 08:27, downstream 08:27-08:28, v2's history 08:29, the misses and the checks after it.
- **Fitting ideas not run, each with its reason:**
  - **I51** (a probable starting QB): homed in player-opportunity (the CEO, 2026-11-28).
  - **I54, I68, I85** (the misses after a QB change): in night batch N4. They need this build's saved rating and value, which exist now. Their batch runs them together with I242.
  - **I120** (thrown touchdowns as a mixture): N3. It needs td-expert's walk, not this one.
  - **I99** (measure each player on the outcome nearest his job): N8. It's a composite across positions.
  - **I173** (a movers' pull): N2. It is stabilization v2's. (N2 ran on 2026-11-29 and killed its pooled movers' slope; I240 never reached it and is re-homed to N4.)
  - **I226** (the league's drift in every long walk): N6. Our targets are centred by season, so a league drift can't show here.
  - **I227** (the opponent in every next-game player forecast): N5. It's for receivers and backs. Our QB result (the opponent adds +1.4 of rung 2's +2.3 points) is its evidence, and I243 joins it.
- **New ideas** (in IDEAS.md, with odds and homes):
  - **I240:** the context for movers only (N4; first homed in N2, which ran before it reached main).
  - **I241:** the margin beyond the spread on starter changes (market's exploration).
  - **I242:** a lower prior for QBs we know little about (N4; graduated in part on 2026-11-30, below).
  - **I243:** the opponent's shrink past its edge (N5).
  - **I244:** the rest-of-season range's drift (N6).
  - **I245:** the season-end rating for thin QBs (N4).
  - **I246:** qb-talent's rate as a standard yardstick input for passing yards (player-opportunity's build, beside I145), from the CEO's answer 4.
  - **I247:** a prior that scales with how much we've seen of him (N4), from the spot-check.
  - **I242** graduated in part (the spot-check: its backup half ships as v2's offset).

## The CEO's answers (2026-11-30)

Relayed from the build chat, word for word:

1. **The spot-check:** "spot check the backup-start miss please." Done: real, and it changes what ships (v2; "The spot-check" above, F181, F184, F185, F188).
2. **H136:** "yes close h136 as failed." Closed in `HUNCHES.md`.
3. **Replacement level:** "The replacement level does not need to move to actual backup starts, unless we are averaging those values. I think we can use a generalized value for replacement level but we should not use the actual individual's backup as the value." v2's level is the average of backup starts' actual EPA a dropback over earlier seasons, one number a season; the individual backup is never the level (call 43).
4. **The yardstick and the rating:** "yes I think we can test the qb rate in the yardstick. Yes the play by play rating can stay as a saved reading." The rate was tested on the yardstick's passing board here (F188): rung 2 is clear (+1.09%), v2's offset ties, so rung 2 is saved beside it as `next_game_epa_per_dropback_rung2` (call 45). Making it a standard yardstick input is crude-forecaster's change: I246. The rating stays a saved reading (`rating`).
5. **The vault:** not answered; it stays closed.
6. **Technical calls:** "no vetoes." (Calls 1-42.) Calls 43-45 are new, from the spot-check, and are listed for veto.

**The second round** (after the spot-check, relayed from the build chat, word for word):

7. **Calls 43-45:** "no vetoes." v2 stands: the averaged replacement level, the backup-start offset in the shipped next-game forecast, and the saved rung 2 reading.
8. **The merge:** "yes please merge into main." Main is merged into this branch (W21); the build chat merges it into main.
9. **Why a barely-seen backup plays worse than his numbers:** "yes I would argue that when we have observed his play time, the backup played in either garbage time or that the team changed the game plan to fit his needs. But when the backup is forced to play spontaneously then he performs worse because the situation is unfavorable. It could even be the case that they play more often against good defenses or that they play in poor situations (even for the starter) because the start has gotten hurt or benched. I would argue that starters are more likely to get hurt when they are in more stressful and difficult situations because they are pushing their bodies harder. You can log that as a hunch for 40% confidence." Logged as **H141** (open, the CEO's 40%; Claude's odds beside them), homed in night batch N4 with I247, which reads the same rows.

## The spot-check: the backup-start miss (2026-11-30)

`build/spotcheck_backup.txt` (`python -m pcf.experts.qb_talent.run spotcheck`, on v1's saved history); odds in ODDS.md before the run.

- **Is it real? Yes.** On backup starts (the backup's own rows) v1's next-game forecast ran −0.086 (−0.104 to −0.068), dropback-weighted −0.081, over 721 games.
  - The miss lens's −0.074 (765 games) is the same miss read more loosely. The tag marks every QB row of a team in a backup-start game, relief QBs included, and it uses the tag table's "most common starter" rule. The spot-check reads only the backup starter's own rows, under value.py's rule (most dropbacks).
  - Every test season is below zero, from −0.126 (2017) to −0.046 (2024); the last three seasons are about half the first six.
  - On 2010-2015 it is −0.056 (−0.081 to −0.029).
  - Of 2,000 copies of the tag shuffled within season, none reaches it (their 1st percentile −0.033).
  - Usual starters' own miss is +0.005, so it isn't the forecast's general level.
- **How the backup came in** (2016-2024):

| How | Games | Average miss (90%) |
|---|---|---|
| usual starter started | 3,894 | +0.005 (−0.003 to +0.013) |
| relief (came in mid-game) | 206 | −0.042 (−0.083 to +0.001) |
| backup start, usual starter listed Out or Doubtful | 152 | −0.117 (−0.153 to −0.080) |
| backup start, usual starter off the roster (IR, cut, traded) | 225 | −0.088 (−0.128 to −0.050) |
| backup start, usual starter on the roster (planned: benched, rested, a rookie taking over) | 344 | −0.072 (−0.096 to −0.048) |

  - Injury starts miss the most on 2016-2024; on 2010-2015 the order flips (planned −0.063, injury −0.047). The intervals overlap, so how he came in is not the driver.
  - **What drives it is how much we'd seen of him:** under 100 dropbacks in his pool before the game −0.141, 100-400 −0.060, 400+ −0.001. By start: his first backup start −0.117, his 2nd-4th −0.075, 5th on −0.033.
- **Does it change what ships? Yes.**
  - **The next-game forecast (call 44):** a walk-forward offset (the earlier seasons' mean miss on backup starts, −0.060 to −0.079 a season) gains +1.26% (+0.78 to +1.85) on every QB game, 9 of 9 seasons positive, +7.72% on backup starts; +0.62% (+0.06 to +1.24) on 2010-2015. It ships as v2; v2's backup-start miss is −0.014 (−0.032 to +0.004).
  - **Replacement level (call 43):** the averaged backup start, −0.087 to −0.098 a season, against v1's −0.026 to −0.030. Every usual starter is worth about 2.6 points a game more (+4.63 on average); backup starters average −0.09.
  - **The market:** the spread's slope rises to 0.65, the margin's is 0.77, and the margin beyond the spread goes to about 0 (F185). I241's premise (the market under-reacts on starter changes) weakens.
  - **Downstream:** team-efficiency's reading turns clear (+0.88%); the passing board's ties, so rung 2 is saved for it (F188, call 45).

## Open questions for the CEO

1. **The vault:** keep it closed (Claude's default), or open it once for next season and next game? (Not answered on 2026-11-30; it stays closed.)

Answered on 2026-11-30: calls 1-45 (no vetoes), H136 (closed failed), the spot-check (done, v2), replacement level, the yardstick and the rating, the merge (yes).

## At the merge (2026-11-30)

Merged into main on the CEO's approval (2026-11-30: "no vetoes." and "yes please merge into main."), after the spot-check of the backup-start miss changed what ships (v2, calls 43-45). The CEO's hunch on the backup miss is numbered H141, not H137 as the branch first wrote it, because line-play's kickoff (not yet merged) holds H137 to H140. Status done; the vault stays closed.
