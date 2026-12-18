# Night batch N24, group 1 (player-opportunity): design calls, odds and pass rules

Written and committed **before any run** (2026-12-18, a side session started by the build chat; the CEO said to run N24).
The ideas are I540, I541, I591, I710, I760 (player-opportunity's round) and the dreams I928 (Haiku) and I943 (Sonnet).
The odds and sizes in each idea's row of `IDEAS.md` were written when the idea was made and **stand**; the retro scores them.
Where a row gave no pass rule, the rule below is written now. Where a dream has a test in its `retro/dreams13/*.md` file, that
test is used as written, with the changes listed under it.

**Every script starts with `seal()`**; reads go through the gateway or stop at 2024 at the read. The 2025 vault stays closed.
The worktree has no `data/` folder: `PCF_DATA_DIR` points at the main checkout's `pcf/data` for reads, and nothing is written there
(caches go to a scratch folder). **Copies:** 19 (seed 20261218 + k). **Intervals:** 90%, teams or team-seasons resampled.
**Planted checks (W37):** each null is re-run on a world where a known effect is planted on a column with no link to the row
(a shuffled twin), sized to explain 2% of the base's squared error (so a working test recovers about +2%); it must recover at
least +1%, and with nothing planted the twin must score inside the copies. A null that fails this is written "can't see effects
under X".
**W38:** these are small increments on settled expert outputs, so the sizes below are small.

## One shared R2 fit (I540, I541)

Rows `rows_ros.parquet` (player-opportunity's second round: every rostered RB, WR, TE at each Saturday run, target = his targets
or carries per team game over the rest of that regular season, unconditional; a game he misses counts 0; `ros_ok` rows with
4+ team games left). R2 = `ros.rung(d, 2, picks, ..., team="_sat")` walked as in `build2/ros3.py` (2016 trained from 2014);
R3 = its MinT reconciliation (`ros.reconcile_walk`, mode "mint"). Both are computed once in `n24_g1_common.py` and kept for
I540 and I541. Test seasons 2019-2024, earlier seasons 2017-2018 read as the check (not the rule).

## I540: R2 beside his recent counts

- **Fit:** per position, walk-forward least squares (the package's `model.walk`), train 2016 to the season before, on `ros_ok`
  rows: `ros_targets ~ R2_targets + targets_r8 * r0_frac` (and the same for carries), where `r0_frac` is the chance he plays
  (R0's own form: the last-8 count times his share of games played). No other column.
- **Comparators:** R2 as shipped (the bet), and R2 refit alone by the same walk (the clean control; F541 says a column can look
  different once refit, so both are read).
- **Pass rule:** the gain over R2 as shipped is at least **+0.5%** of squared error on **both** targets and carries, each
  with its 90% interval above zero, beats the best of 19 copies (the counts moved within season, game week and position), and is
  positive in 4 of 6 seasons on each side.
- **Graduate flagged** if an interval clears above zero but the gain is under +0.5% or under 4 of 6 seasons; **kill** otherwise.
- **Odds (row):** 60% it beats R2; middle +2% (80% -0.5% to +5%). Mine now, for the pass rule as written: 50% (F541 saw only
  +0.33% for targets beside the board's history).

## I541: the reconciled column in place of R2 in I540's fit

- **Fit:** the same, with R3's forecast in place of R2's.
- **Pass rule:** R3's fit beats I540's fit by at least **+0.3%** on the targets and carries pooled (squared errors added), its
  90% interval above zero, beats the best of 19 copies (R3's adjustment, R3 minus R2, moved among players of the same game week
  and position), positive in 4 of 6 seasons.
- **Odds (row):** 55% it beats I540's form; middle +1% (80% -0.3% to +2.5%). Mine now, for the rule: 40%.
- **Planted check (both):** a shuffled twin of the column added beside R2 (counts for I540, the adjustment for I541), with a
  planted effect on the truth sized to 2% of R2's squared error; recover at least +1%.

## I591: job values as the efficiency term

- **Setting:** player-opportunity's next-season walk (N1's form, `season.walk`; target his targets (carries) per team game next
  season, every rostered RB, WR, TE, unconditional), walks 2018-2024, scored 2019-2024. N1's columns: his last two seasons' rates,
  has-two-seasons, years, games played.
- **Efficiency term (what F36 means, built here):** his last season's points over expected a target (or carry) from play-by-play
  (a receiver's EPA per target; a back's EPA per carry), `eff`.
- **Job value:** VOE's credited job value for the previous season, receivers on the shipped pooled EPA form (`vals(near=False,
  grp=False, pooled=True)["receiver"]`), backs on `back`; known after that season, so it is a 1 March input.
- **Reading:** base = N1 + `eff`; new = N1 + `eff` + job value. Also N1 + job value alone against N1 + `eff` (job value in
  place of efficiency).
- **Pass rule:** new over base is at least **+0.3%** on next-season opportunities (targets and carries added), 90% interval above
  zero, beats the best of 19 copies (the job value moved among players of the same season and position), positive in 4 of 6 seasons.
- **Odds (row):** 35% it clearly adds; +0.5% (80% -0.3% to +1.5%).

## I710: qb-talent's carry share in the QB rushing forecast the products use

- **Can it be tested?** The idea says "player-opportunity's QB rushing row". `frame.POS` maps only RB, FB, WR and TE: **there is
  no QB row**, and building one would be a new expert build, not a night's test. The product board that does forecast QB rushing
  (the crude forecaster's `qb_rushing` board) is the one F671 already scored (+1.03%, 4 of 6 seasons).
- **Call:** I will check player-opportunity's rows and code for a QB row before anything else. If there is none (expected: certain),
  the idea is written "couldn't be tested as written", with no run and no verdict, and a new idea (I961) asks for the build that
  would make it testable. I will not rerun F671 under a new name: it would only repeat the same data.
- **Odds (row):** 55% it clears there too; +1% (0 to +2%). Not scored (no test).

## I760: weight recent classes for a rookie's chance of any snap

- **Setting:** draft-slot's shipped rung (2-structured, vacancy off: the gate failed), classes walked 2014-2024 exactly as its
  build did, `W.ranges` from the past out-of-sample forecasts nearest the row's own. Year 1, classes 2021-2024.
- **Change:** the chance of any usage (`p_nonzero`) is the share of the 150 nearest past forecasts that got usage, **weighted
  by recency, half-life 4 classes** (weight 0.5 ^ ((test class - past class) / 4)). The q10, q50 and q90 are unchanged in the main
  reading; a second reading weights them too (weighted quantiles).
- **Pass rule (the row's):** the chance's calibration error (`calibration.spike_report`, the build's own, all groups) is **3.0
  points or less**, beats the build's 4.3, and the ranges still cover 75-85% of rookies with usage. Also reported: 2017-2020.
- **Null:** 19 copies with the weights assigned to randomly chosen classes (the same set of weights, dealt out of order).
- **Planted check:** in classes 2021-2024 make 6% of the rookies with no usage have a small usage, then run the weighting; it must
  cut the calibration error by at least 2 points against the unweighted chance on that world, and move nothing when none is planted.
- **Odds (row):** 55%; error 3.0 points (80% 2.0 to 4.0).

## I928: a rookie's jersey-number band beside the pick (Haiku's dream; test in `retro/dreams13/haiku.md`)

- **Test as written:** bands 1-19, 20-49, 50-79, 80-99; target a rookie's first-season relative usage (draft-slot's year-1 target,
  the snap share over the position's benchmark); the pass rule is at least **3%** of the squared error beside the pick, 80%
  interval above zero, beats the best of 19 copies (bands shuffled within position and draft class), and the gain holds with
  position held. W37: plant +0.05 snap share for rookies in the 50-79 band; recover at least +0.03, and nothing planted gives nothing.
- **Changes forced by the data (disclosed):**
  1. The number is read from the player-game rosters, **which start at week 1**. A drafted rookie who has a number made the
     53-man roster (or practice squad listings), so "has a number" is itself information about usage. The test is therefore run
     **only on rookies who have a number**, base and new on the same rows, and it is a **preseason update** to the prior, not a
     draft-day input. The missing-number rookies are reported apart.
  2. The "beside the pick" fit is a second stage: out-of-sample draft-slot forecasts (the shipped rung, each class from earlier
     classes) are the base; the new model adds the band dummies to a line on that forecast, both fit on earlier classes only.
  3. The planted check is run on a world where the rookies' bands are shuffled (no link) and 0.05 is added to those in 50-79.
- **The one-sentence trap I will look for:** the dream's own flaw note says bands re-read position (OL wear 60-79, WR 10-19 and
  80-89). "Holds with position held" is the rule; shuffles within position-class already take position away.
- **Odds (dream):** 25%; middle +2% (80% -1% to +5%). Mine for the rule as written: 15% (position holds the band).

## I943: a job value from the last third of last season (Sonnet's dream; test in `retro/dreams13/sonnet.md`)

- **Test as written:** VOE's roster-change test (`voe.rct`, 2019-2024, offense on the shipped pooled jobs and defense on the
  group rates, **the sum over the players a team used** weighted by his share of its plays). Pass rule: the recency-weighted
  values cut the roster-change test's error by at least **0.5% more than the flat season's**, 90% interval above zero, beats the
  same weights on **shuffled week order inside each player-season** (19 copies), and doesn't reverse on 2017-2018. W37: add a fake
  +0.1 sd to next season's values for players whose last six games were above his season mean; the weighting must recover about
  that size, and nothing with no plant.
- **Build:** each job's raw (credited events, chances) are tallied **per week**, then summed with weights 0.5 ^ ((last week -
  week) / 6), the weights scaled to average 1 over the weeks of a season so the shrinkage constant K keeps its meaning; the
  shipped pooling over three seasons then runs on those. A second reading keeps only weeks 12 and after (the "last third"),
  scaled the same way. A player's previous-season weights end at that season's last week, so nothing is read after 1 March.
- **Wall (the dream's):** week 18 of seed-locked teams is dropped in a third reading (rested starters); added, not the rule.
- **Odds (dream):** 30%; middle +0.5% (80% -1.0% to +2.0%). Mine for the rule: 20% (the gain over the flat sum must clear 0.5
  points on top of F440's +11.85%, and a half-length season has half the chances).

## The batch's expected count

I540 (50%), I541 (40%), I591 (35%), I760 (55%), I928 (15%), I943 (20%): about 2.2 of 6 pay; I710 isn't scored. The row's
"about 1 in 4 pays" is lower; my bet is a little higher because I760 is a method with a measured gap to close.

## Numbering

Findings F883 to F892; ideas I961 to I964.
