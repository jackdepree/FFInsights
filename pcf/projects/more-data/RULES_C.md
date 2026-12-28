# Part C rules: college data (I1591, I1592). Written before any college number was pulled

**Claude's bets, unchanged (IDEAS rows):** I1591 45%, rank link +0.5 (80% -0.1 to +0.85). I1592 12%, +0.2% less error
(80% -2 to +3).

## Source
- College Football Data, through `pcf/src/pcf/data/sources/cfbd.py` only. Terms read 2026-12-28 (effective 2026-08-12):
  private caching, analysis and model training allowed; raw data may not be redistributed, so it stays gitignored.
  Free tier 1,000 calls a month.
- College seasons 2010-2024: player passing, rushing, receiving, defensive, interceptions; team season stats.
  About 90 calls, cap 150.

## I1591: which stats follow a player who changes schools
- A mover: the same player id at a different school the next season. Both seasons at schools that have team stats.
- Stats (19, those with 30+ movers in both college and NFL): pass share, completion %, yards, TDs and interceptions per
  attempt; carry share, yards and TDs per carry; catch share, receiving yard share, yards and TDs per catch; tackle share,
  solo fraction of tackles, tackles-for-loss share, sack share, pass-defended share, interception share, QB-hurry share
  (NFL: QB hits).
- A share is of the school's (or team's) total, summed from its players. Minimums in both seasons, same in both leagues:
  100 attempts, 50 carries, 20 catches, 20 tackles.
- Level held: every stat is measured against its season, level (power conference or not) and position.
- NFL: nflverse player stats 2010-2024, the same stats, a mover being a new main team.
- Measure per stat: movers' year-to-year link divided by stayers' (the share kept), held to 0-1.2; stats whose stayers'
  link is under 0.15 are left out of the comparison.
- Claim: the college and NFL shares kept rank the stats alike. "Yes": rank link above the one-sided 5% line.
- **Planted check first:** true rank link +0.5, sampling noise from the real mover and stayer counts, true spread of the
  share kept 0.2. Found under 60% of the time: "can't see it"; the per-stat table is then reported as a measurement only.
- Secondary, decides nothing: rank link of the movers' links; same-level moves only.

## I1592: college record beside the pick
- Drafted players (not offensive linemen or specialists), classes 2016-2024, matched by name and school.
- Target: first NFL season's value: VOE points (values run of job_values v2, points x chances over shipped jobs) and WAR
  `season_points` (version 7, classes 2017 on). Drafted with no row: 0.
- Baseline: log pick, pick, position group, and group x log pick. Candidate: one extra column, the college index:
  the average of fixed standard scores from the last college season. QB: yards per attempt, TD minus interception rate.
  RB: carry share, catch share. WR and TE: receiving yard share, yards per catch. DL and LB: tackles-for-loss share,
  sack share. DB: pass-defended share, interception share. Scores are within college season and group of the matched rookies'
  player pool; an unmatched rookie gets 0.
- Walk-forward by class, at least 2 earlier classes. Gain: percent less squared error; 90% range from 2,000 resamples.
- **Planted check first:** plant +0.2% along the part of the index the pick doesn't hold, 200 times. Found under 60%:
  "can't see it", not opened; the smallest of 1%, 3%, 10% visible is reported. Nothing planted: under 10% may pass.
