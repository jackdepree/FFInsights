# Results: Game replay (`game-replay`)

> Written by Claude on 2026-12-02 (overnight), at the end of the build. Discovery and confirmation on regular seasons 2006-2024; the 2025 vault is closed. Decision [0069](../../docs/decisions/0069-game-replay-build.md) holds every technical call; the numbers are in [`build/`](build/).

**Date:** 2026-12-02 · **Brief:** [BRIEF.md](BRIEF.md) ("The build", agreed 2026-12-01: "So I agreed to the build draft") · **MLflow experiment:** `game-replay` (variants `in_season`, shipped, and `engine`, unshipped) · **Champion:** none registered yet (the CEO's merge)

## In short

The pre-game replay works as an engine (its scaled bands cover 82% of margins and 80% of totals; it holds what a team's snaps say), but **it doesn't beat the simple cone.** On its own centre the replay loses 5.7% of the margin's range score to a normal cone on Elo's forecast; moved onto Elo's centre (rung 3), it ties that cone on the margin (−0.15%) and the total (+0.15%). So, by rule k, **rung 0 ships:** a normal cone on Elo's margin and a last-8 line for the total, with its width fit on earlier seasons. The replay's own draws on that centre are saved beside it, unshipped (variant `engine`), for the game simulator's build to test. The coaches' own fourth-down choices (rung 4) and the chances margin (B7) add nothing. The market's own cone beats every rung by 2-4%.

**Against the frame** (the brief's "What we expect": expected goals, for football; the replay supplies the spread of outcomes, the rating the centre):
- **The replay's spread doesn't beat a plain normal width.** The frame expected the replay's shape to be the new part; it ties (rung 3 against rung 0). A game's spread of outcomes is about the same for every game (a normal sd of 13.9 points on the margin): a team's snaps don't tell how wide its game will be, beyond what the league's misses already say.
- **The replay's own centre is much worse than Elo's** (−5.7% on the margin; the exploration already found the replayed margin a worse rating than the real one). On the total it ties the last-8 line.
- **The situation buckets help only on the earlier seasons** (rung 2 against rung 1: +0.66% on 2009-2015, a tie on 2016-2024).
- What matched, one line each: the cone needed widening (factor about 1.1); the replay's raw centre ran low on the total (it leaves out return and defensive scores); the market beat every rung; coaches' habits didn't pay.

**Scorecard:** `build/ladder.txt` · **Vault:** closed · **Versions tried:** 1 (rungs 0-4 and 4b, 19 copies, two side ideas)

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise, or beats baselines | Signal: the replay (plain shuffle) beats all 19 shuffled copies on its own centre (margin and total; B8 below). No noise: rung 3 against rung 0 is a tie on both margin (−0.15%, −0.34% to +0.03%) and total (+0.15%, −0.03% to +0.34%), so the replay's shape adds no noise. It doesn't beat the simple cone, so rung 0 ships (rule k). |
| Calibration and range coverage | The shipped cone's 80% band holds 83.0% of margins and 80.5% of totals on 2016-2024 (80.8% and 79.9% on 2009-2015). Its PIT isn't flat: margins pile up near the centre (chi-square 62.5 on 9 df; `pit_rung0.txt`), so the normal is too wide in the middle and a little thin in the tails. The replay's PIT is humped the same way (46.5). |
| Leakage | All five pass (`leakage.txt`): the code scan; known-at (200 sampled windows recounted from the last 8 earlier games: 0 differ; Elo's forecasts all made by the kickoff); future deletion at 8 cutoffs (119 games replayed with and without the future: 0 moved); test labels (2018's outcomes shuffled: 2018's cones unchanged, later seasons' changed); the vault. |
| Football sanity (CEO review date) | Home 23.5 and away 21.5 points a game on average; the margin's width 13.9 points (sd). The normal put 1.5% of a side's draws below 0 points: the saved draws are clipped at 0 (call 38). |
| CEO spot-check (date): what was checked | To come |

## The bets (odds in `build/ODDS.md`, written before any result)

| # | Bet | Odds | Result | Right side? | In the size range? |
|---|---|---|---|---|---|
| B1 | The replay's scaled 80% band covers 75-85% (margin) | 55% | 81.8% (plain), 82.0% (situation) | Yes | Yes (74-84) |
| B2 | The best replay beats rung 0 (margin) | 20% | −5.68% (−6.89% to −4.43%) | Yes (it lost) | No: below (−2.0 to +0.8) |
| B3 | Rung 3 beats rung 0 (margin) | 35% | −0.15% (−0.34% to +0.03%), a tie | Yes (it didn't) | Yes (−0.5 to +1.2) |
| B4 | The best replay beats rung 0 (total) | 40% | −0.30% (−0.88% to +0.32%), a tie | Yes (it didn't) | Yes (−1.0 to +2.0) |
| B5 | The plain shuffle ties the situation replay | 55% | +0.06% (−0.27% to +0.40%), a tie: plain ships as the better replay | Yes | — |
| B6 | Rung 4 clears rung 3 | 15% | Margin −0.07% (−0.26% to +0.13%); total −0.31% (−0.52% to −0.11%) | Yes (it didn't) | Yes (−0.2 to +0.3, margin) |
| B7 | The chances margin beats the real margin; beside Elo it adds | 25%; 15% | −12.27% (−14.72% to −9.75%); beside Elo −0.09% (−0.26% to +0.08%), a tie | Yes (it didn't) | No: far below (−1.5 to +0.8) |
| B8 | The best rung beats its 19 copies | 75% | The plain shuffle on its own centre beats all 19 on margin and total; recentred, its margin shape ranks 9 of 20, its total shape beats all 19 (narrowly) | Yes (own centre) | — |
| B9 | The replay's cone beats the market's | 5% | −8.22% (margin), −3.89% (total) | Yes (it didn't) | — |
| B10 | A rung reverses on 2008-2015 | 10% | None reverses (rung 0 is the base; rung 3 ties on 2009-2015) | Yes (none) | — |
| B11 | The raw replay runs low on the total | 85% | Plain −8.7 points a game, situation −3.4 | Yes | Situation yes (−5 to −1), plain no |
| B12 | The raw margin cone is too narrow (factor above 1) | 60% | factor 1.14 (plain), 1.08 recentred | Yes | Yes (0.85 to 1.4) |
| B13 | The replay's 80% band covers 75-85% (total) | 55% | 80.4% | Yes | Yes |
| B14 | The best replay or rung 3 beats Elo's own quantiles (margin) | 20% | rung 3 −0.38% (−0.60% to −0.16%) | Yes (it didn't) | Yes (−2.5 to +1.0) |
| B15 | Rung 0's band covers 75-85% (margin) | 85% | 83.0% | Yes | No: above (78-82) |
| B16 | I400's by-band habit ties the pooled one | 75% | Margin +0.03% (−0.17% to +0.24%), a tie; total +0.19% (+0.00% to +0.38%), a hair above | Yes on the margin; by a hair no on the total | Margin yes; total no (above +0.1) |
| B17 | The shipped rung's PIT is flat (margin) | 45% | No: chi-square 62.5 (rung 0), 54.3 (rung 3) | No (it wasn't) | — |
| I430 | A big favourite's total, in rung 0's line | 30% | −0.00% (−0.02% to +0.02%), a tie | Yes (it didn't) | Yes |
| I431 | Empirical quantiles for rung 0 (margin; total) | 50%; 30% | Margin +0.04% (−0.02% to +0.10%), a tie; total +0.09% (+0.00% to +0.18%), a hair above; earlier seasons tie | Margin no; total yes | Yes; yes |

**My bets that went the wrong way:** B17 (I gave 45% that the PIT would be flat; it's humped on both rungs), I431 on the margin (50% it would beat the normal; it ties), and B16 on the total (by a hair). Sizes outside their ranges: B2 and B7 (the replay's centre and the chances margin are much worse than I guessed), B11 for the plain shuffle, B15 (83% coverage, above 78-82).

## Hunch verdicts

No hunch was tested in this build: H158-H162 were closed at the exploration, and H163-H165 are night batch N7b's.

## Terms

- **The pre-game replay:** each game played forward 1,000 times, drive by drive, from both teams' last 8 games: snaps half from the offense's own, half from what the defense allowed, with the league's snaps mixed in at 5/(n+5); drives a game and drive starts from the offense's last 8; fourth downs at the league's shares (or the coach's habit, rung 4).
- **The plain shuffle:** the replay with no situation buckets (any snap on any down). **The situation replay:** with the exploration's 8 buckets.
- **The cone's calibration:** a shift (the mean miss of the centre) and a width factor (the lowest range score), fit on earlier seasons only.
- **The chances margin:** each drive's expected points at its start (mean drive points by 5-yard start bin, from earlier seasons), summed, team minus opponent.

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F400 | A game's spread of outcomes is about the same for every game: the replay's game-by-game cone, on Elo's centre, ties a single normal width (margin −0.15%, total +0.15% of the range score) | `ladder.txt`, rung 3 against rung 0 | strong (two seasons windows, both ties) | next game's margin and total, 2009-2024 |
| F401 | A replay of a team's recent snaps is a much worse centre than Elo: −5.7% of the margin's range score (2016-2024), −2.9% to −3.6% on 2009-2015; on the total it ties a last-8 line | `ladder.txt`, rungs 1-2 against rung 0 | strong | next game's margin and total |
| F402 | The replay's raw cone needs widening by about 1.1 (margin 1.14, total 1.08) and its raw centre misses low: home field (+2.2 points on the margin) and the left-out scores (plain −8.7, situation −3.4 points on the total) | `ladder.txt`, the walk-forward terms | strong | the replay engine |
| F403 | The situation buckets beat the plain shuffle on 2009-2015 (+0.66%, +0.24% to +1.10%) but tie on 2016-2024 (+0.06%) | `ladder.txt` | suggestive (one window) | the replay engine |
| F404 | A head coach's own fourth-down habit in the replay ties the league's choices on the margin (−0.07%) and loses a hair on the total (−0.31%, −0.52% to −0.11%); measuring it within distance bands (I400) ties pooling it on the margin | `ladder.txt`, rungs 4 and 4b | strong for "no gain" | the replay, 2016-2024 |
| F405 | The chances margin (what field position gave a team) is a weak trait (split halves 0.20, season to season 0.11) and a poor forecast: −12.3% against the real margin's last 8, a tie beside it and beside Elo | `chances.txt` | strong | next game's margin |
| F406 | The market's own cone (closing line, a normal width) beats every rung by 2.4-3.7% on the margin and 1.8-3.5% on the total; Elo's own quantiles beat rung 0 by 0.23% (margin) and 0.88% (total) | `ladder.txt` | strong | next game's margin and total |
| F407 | Next game's margin is peaked around its centre relative to a normal: the normal's 80% band holds 83%, the PIT is humped (chi-square 62.5); empirical quantiles of earlier misses don't help the margin (+0.04%, a tie) and help the total by a hair (+0.09%, +0.00% to +0.18%; earlier seasons tie) | `pit_rung0.txt`, `i431.txt` | suggestive | the shape of game outcomes |

## The ladder

Range score (mean pinball over q10, q50, q90, points), test seasons 2016-2024 (2,367 games) | earlier seasons 2009-2015 (1,792).

| Rung | Method | Margin | Total | Result vs the rung below | Takeaway carried forward |
|---|---|---|---|---|---|
| 0 | Normal cone: Elo's centre (a last-8 line before 2016), last-8 line for the total | 3.256 \| 3.547 | 3.409 \| 3.370 | — | Elo's centre is the one to beat; the width is the same for every game |
| 1 | Plain shuffle, own centre | 3.441 \| 3.673 | 3.419 \| 3.408 | −5.68% margin, −0.30% total (against rung 0) | The replay's centre is the weak part: rung 3 takes the centre from rung 0 |
| 2 | Situation replay, own centre | 3.439 \| 3.649 | 3.421 \| 3.395 | a tie with rung 1 on 2016-2024 (+0.06%); beats it on 2009-2015 (+0.66%) | Plain is the better replay (rule k) |
| 3 | Plain's shape on rung 0's centre | 3.261 \| 3.552 | 3.404 \| 3.377 | ties rung 0: −0.15% margin, +0.15% total | The shape adds nothing over a fixed width |
| 4 | Rung 3 with the coaches' own fourth-down habit (pooled) | 3.263 \| 3.549 | 3.415 \| 3.372 | ties rung 3 (margin −0.07%), loses on the total (−0.31%) | The coach's habit doesn't move scores in the replay |
| 4b | The habit by distance band (I400) | 3.262 \| 3.546 | 3.408 \| 3.370 | ties rung 4 (margin +0.03%), a hair above it on the total (+0.19%) | No band effect worth keeping |

**Ships:** rung 0 for both (rule k: rung 3 ties). The earlier-seasons check: no rung reverses (W14). Gains per season are in `build/gains_by_season.csv`: rung 3 against rung 0 on the margin runs −0.5% to +0.2% a season, no season clear; the replays' own-centred losses are in every season (2024 worst, −12.9%).

**The replay's walk-forward terms** (test seasons, plain): shift +2.4 points on the margin (home field) and +8.6 on the total; factor 1.14 and 1.08. Recentred (rung 3): shift −0.2 and +0.2; factor 1.08 and 1.06.

## B8: the expert's bar (19 shuffled copies)

Each copy gives every team's pools (offense, defense, drives) to another team playing that week, 1,000 runs, calibrated walk-forward the same way (`copies.txt`). Range score, 2016-2024:

| Cone | Real | Copies (best to worst) | Rank | Beats all 19? |
|---|---|---|---|---|
| Margin, the replay's own centre | 3.441 | 3.686 to 3.765 | 1 of 20 | Yes |
| Total, the replay's own centre | 3.419 | 3.518 to 3.582 | 1 of 20 | Yes |
| Margin, recentred on rung 0 (rung 3) | 3.261 | 3.255 to 3.272 | 9 of 20 | No |
| Total, recentred on rung 0 (rung 3) | 3.404 | 3.405 to 3.424 | 1 of 20 | Yes, narrowly |

**What it says:** the replay holds real signal about teams (its centre beats every shuffled version by about 7% on the margin), but that signal is what Elo already has. Once the centre comes from Elo, the replay's margin shape is no better than a shuffled team's (F400): a game's width doesn't depend on who plays. On the total the recentred shape still beats every copy, by a hair (0.001 points), the one place a team's own snaps say something about its game's width; it still only ties rung 0.

## Where it misses

The shipped cone (rung 0) on 2016-2024, average miss (actual less the centre), points, 90% from resampled season-weeks (`misses.txt`). Lenses: the week (1-4, 5-14, 15+), the favourite (home by 6+, close, away by 3+), the total's size (42 or less, middle, 47 or more), the era (2016-2019, 2020-2024). Two groups clear zero, both on the total:

| Lens | Group | Rows | Average miss | 90% interval | Idea |
|---|---|---|---|---|---|
| Favourite | Home favoured by 6+ (total) | 518 | +1.18 | +0.26 to +2.12 | I430 (killed: the fitted slope is about 0, a test-season pattern) |
| Total's size | Middle (total) | 1,456 | +0.53 | +0.01 to +1.09 | none (small) |

## The case against

- **The replay was built to be simple.** Drives start where the team's recent drives started, the clock isn't simulated, the two sides are drawn independently, and the score never changes the calls (H163-H165's topic, tested in N7b). A replay with game state (a leading team running the clock, a trailing one passing) might give each game its own shape; this build's shape had none to give beyond a fixed width. The tie says "this replay's shape", not "every replay's".
- **Rung 0's margin centre before 2016 is a last-8 line, not Elo.** The earlier-seasons check (2009-2015) compares rungs on a weaker centre than the test seasons; the replays' losses there are smaller (−2.9% to −3.6%), so the gap depends on how good the centre is.
- **Ranges are scored at three quantiles only.** A simulator uses the whole distribution (the chance of a 3- or 7-point margin, the tails); a cone that ties at q10, q50 and q90 could still differ in the tails. The PIT says the normal is too wide in the middle, so a peaked shape might matter more there than the range score shows.
- **The market beats everything by 2-4%.** The shipped cone is a description of the game's uncertainty, not an edge.
- **B8 counts copies, not the market:** the replay beats its copies on its own centre, but recentred on Elo its margin shape ranks 9 of 20, so the expert's bar holds for what Elo already knows, not for anything new.

## Pitfalls

- **The red-zone rescale broke the plain shuffle** (a midfield 8-yard gain drawn in the red zone became a 1-yard gain): 12.9 points a team-game before the fix, 18.3 after (call 12). Any replay without situation buckets needs the rescale limited to red-zone snaps.
- **The coach habit against the wrong table:** measured on neutral fourth downs against an all-situations table, every coach came out below the league (−0.04). Fixed before any result (call 23).
- **Negative points:** a normal cone gives a team negative points 1.5% of the time; the draws are clipped (call 38).
- **Python's `hash()` is salted per process:** the seeds use `zlib.crc32` so the replays repeat.

## Not looked at

- A score-aware replay (calls drawn by the score and the clock): it waits for N7b's H163.
- Elo's own quantiles as rung 0's width (they beat the normal cone by 0.23% on the margin): rung 0 kept the brief's normal width, fit on earlier seasons, so the 2008-2015 check could run.
- Playoff games (regular seasons only), and the post-game mode (the exploration's replay of a finished game; not rebuilt here).

## Could be improved

1. The game simulator's build: test the `engine` draws (and a score-aware replay) on its own targets (win chance, the chance of covering, player stat lines), where the whole distribution matters, not three quantiles.
2. A peaked shape for the margin (key numbers 3 and 7, a mixture or the empirical distribution) for the simulator's draws; I431's quantile version ties.
3. Width by game: the replay's width ties a fixed one; a width from the total (high totals swing more) is the cheap next try.

## Don't redo

- **The replay's own centre as a forecast:** −5.7% against Elo (F401) and the exploration's −1.4% as a rating input. Use a rating for the centre.
- **The chances margin as a rating input** (F405).
- **The coach's fourth-down habit in the replay** (F404), unless the simulator's targets are fourth-down outcomes.

## The backlog in this build (W17)

| Idea | Run? | Result | Closed as |
|---|---|---|---|
| I263 (the replay as the simulator's pre-game engine, cone calibrated) | The whole build | The scaled cone covers 82% (margin) and 80% (total); it ties the simple cone on Elo's centre and loses on its own | Graduated in part: the engine is calibrated and saved (`engine`), but rung 0 ships (F400-F402) |
| I400 (the CEO's: play-calling tendencies within down bins) | Its fourth-down part, as rung 4b | Ties the pooled habit on the margin, a hair above on the total; no gain over rung 3 | Fourth-down part closed here (F404); its repeat parts move to N7b (the coordinator table and the calls are N7b's data), its forecast part to the parked `play-caller` expert (call 39) |
| I385 (a new defensive coordinator resets a defense's faced pass rate) | Not run | This build doesn't forecast a team's pass rate (its targets are the margin and the total) | Re-homed to night batch N7b (the coordinator table is its data; call 39) |
| I265 (a coach's fourth-down habit and the total) | Not run here | Night batch N7b's (its home since retro 7); rung 4's result (F404) is its prior | — |
| I430 (born here: a big favourite's total) | Yes | A tie (−0.00%) | Killed |
| I431 (born here: empirical quantiles for rung 0) | Yes | Margin a tie; total +0.09% (+0.00% to +0.18%), earlier seasons a tie | Graduated, flagged small (the total only; spread over 2017, 2020, 2022, 2023); not shipped tonight (call 40) |

## Interface card

| | |
|---|---|
| **Inputs** | play-by-play and the game table through the gateway (`interim/game_replay_build/`); Elo's pinned v1 histories (margin and total) |
| **Outputs** | `outputs/game-replay/in_season/<run_id>/history.parquet`: per game, `home_points`, `away_points`, `home_margin`, `total_points`, each mean, q10, q50, q90; `draws.parquet`: 200 draws a game (home and away points, clipped at 0). The unshipped replay: `outputs/game-replay/engine/<run_id>/` (the same files) |
| **Level of detail** | game |
| **Interval** | weekly, from week 1 (windows run across seasons) |
| **Cadence** | in_season |
| **Known at** | kickoff (every input is from completed games and earlier seasons; Elo's forecast is the Saturday run's) |
| **How to use it** | The shipped cone is a calibrated normal around Elo's centre: use it for a game's range, not as an edge (the market's cone is 2-4% better). The `engine` draws carry the replay's game-by-game shape for the game simulator to test. |
| **Feeds** | game-simulator (the draws), outcome distributions, the market's spread and total ranges |

## The CEO's spot-checks (2026-12-02)

The CEO picked B8's recentred rank of 9th of 20 ("Both", with N7b's H164). The question: is that rank real, or an artefact of how the copies were made? **Run after the result** (`build/spot_b8.py`, `build/spot_b8.txt`). Two more sets of 19 copies were made of the plain shuffle, each calibrated walk-forward like the real one:
- **set B:** the build's week scheme with new seeds;
- **set C:** a season scheme, where every team-game's pools go to a random team-game of the same season, any week.

The rank's spread resamples season-weeks (2,000 draws). Range score in points, 2016-2024:

| Cone | Set A (the build's) | Set B (new seeds) | Set C (season scheme) | All 57 copies |
|---|---|---|---|---|
| Margin, own centre | 1 of 20 (90% 1 to 1) | 1 (1 to 1) | 1 (1 to 1) | 1 of 58 (1 to 1) |
| Margin, recentred on rung 0 | 9 of 20 (2 to 16) | 10 (2 to 18) | 10 (2 to 18) | 27 of 58 (5 to 50) |
| Total, own centre | 1 of 20 (1 to 1) | 1 (1 to 1) | 1 (1 to 1) | 1 of 58 (1 to 1) |
| Total, recentred on rung 0 | 1 of 20 (1 to 8; ranked 1 in 38% of draws) | 1 (1 to 8; 45%) | 1 (1 to 7; 51%) | 1 of 58 (1 to 21; 26%) |

**The answer:** the 9th-of-20 rank is real, not an artefact. A real margin shape on Elo's centre lands in the middle of the copies under both schemes and both seeds: 9, 10 and 10 of 20, and 27 of 58 pooled. Its resampled rank runs anywhere from 2 to 18, which is what no team signal looks like. The copies' scores sit within 0.02 points of each other and of the real one, so the shape is the league's, as F400 says.
- **On its own centre**, the replay beats every copy of every set in every draw. Its team signal is real, and it lives in the centre.
- **The recentred total is fragile:** it ranks first in all three sets on the pooled score, but first in only 26-51% of resampled draws. RESULTS called it "narrowly" and F400 a hair; this confirms that reading, and shouldn't be read as more.

**What ships doesn't change:** rung 0 ships by rule k (it was never resting on B8's recentred rank), and the replay's draws stay saved unshipped. F400 stands.

## Open questions for the CEO

1. **Should the game simulator start from the replay or from the simple cone?** The replay ties the simple cone here, so the simple one ships tonight (rule k), and the replay's draws are saved beside it. The simulator's build would test both on its own targets (win chance, covering, player lines), where the full shape matters more than three quantiles. Your call on which it starts from.
2. **Is a score-aware replay worth a rung later?** If N7b finds teams' calls change with the score (H163), a replay that draws calls by the score is the obvious next try for the simulator. It needs your go as a later build step, not tonight's.

## At the merge (2026-12-01)

Merged into main on the CEO's approval (2026-12-02: "Yes, merge and push"). The spot-check (B8, the recentred rank) held in three copy sets and changed nothing that ships. Status done; the vault stays closed.
