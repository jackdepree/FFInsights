# Backs: I1540's rules, written before any answer (2026-12-26)

Binding with [`../RULES.md`](../RULES.md). Committed before any forecast, absence or share number was
computed. Seen before writing: the first look's 2021-2024 gaps for a few backs
([`../../backs/CREDIT_NEXT.md`](../../backs/CREDIT_NEXT.md)), F11, F12, F118, F633, F657, F1283, the
column names and box-count coverage.

## The causal claim
- **What changes:** who carries the ball, with the same team, season, line and scheme.
- **What it changes:** the points a run (EPA).
- **Compared with:** the other backs on his team that season, in the same down, distance, field
  position and box.
- **What would fool us:** a coach picks who carries for reasons we can't see (short yardage beyond
  the yard line, pass-protection trust, the four-minute offense, a gimpy back, a better or worse
  line that week, the called gap). A strong backup makes the starter look worse. A starter's carries
  come against fresher or more prepared defenses.

## Plays
Regular season, 2016-2024 (2025 closed, 2026 not read). `play_type` run, EPA present, not a two-point
try, not aborted, not a scramble. The rusher is a back (WAR's group RB that season, fullbacks
included), so quarterback runs are out. A lateral's points stay with the listed rusher.

## Holding the situation
Expected points a run from: down; yards to go (1, 2, 3, 4-6, 7-9, 10, 11+); yard line to goal (1, 2,
3-5, 6-10, 11-20, 21-50, 51-80, 81-99); box (6 or fewer, 7, 8, 9+, not charted). Least squares on
backs' runs from earlier seasons only (2016 uses 2016 with that team left out). A run's **residual**
is EPA less expected.
- **Goal line and short yardage stay in**, held by those cells. A second, reported version drops
  runs from the 3 or closer and 3rd or 4th down with 2 or fewer to go.
- Score and clock aren't held (not asked); a limit.

## The measures, per back and season
- **Whole (a):** his EPA a run less the season's average for backs. No situation held: this is how
  WAR pays him. WAR 7's saved value a play is reported beside it and decides nothing.
- **Gap (b):** his residual a run less his teammates', per team stint, stints weighted by his runs.
- **Adjusted gap (b2):** the gap plus how good those teammates are, from a two-way fit (back and
  team-season effects, backs pulled toward average) on seasons up to that one **with that team-season
  left out**, so their quality comes from other teams or seasons, chained through men who moved.
  A teammate with nothing elsewhere counts as average.

**Pull toward zero:** value × n / (n + k). For (a) n is his runs. For the gaps n is 1 / (1/his runs +
1/teammates' runs). k is chosen from 10, 25, 50, 100, 200, 400, 800, 1600, on earlier season pairs
only.

## The deciding forecast
- **Target:** next season's EPA a run less that season-before's average for backs (plain EPA, what
  WAR pays). Backs with 20+ runs in season t and 50+ in t+1. Each weighted by his t+1 runs.
- **Forecasts:** (d) a constant (position average); (a) constant + slope × pulled whole; (b) constant +
  slope × pulled gap; (c) constant + both; (b2), (c2) the same with the adjusted gap.
- **Walk-forward:** target seasons 2019-2024, each fit (k, constant, slopes) on pairs whose target
  season is earlier.
- **The deciding number:** percent of (a)'s weighted squared error removed by (b), and by (c). 90%
  range from 4,000 resamples of whole teams (the team he was on in season t).
- **Pass:** (b) or (c) removes error with the range's low end above zero. **Failed:** neither does and
  the planted check could see the size. Two chances to pass is a known looseness; the planted check
  counts false alarms for "either".
- (b2) and (c2), the no-short-yardage version and a situation-held target are reported and can't pass
  on their own.
- **Movers** (main team in t+1 differs from t) and stayers shown apart, and each season. If earlier
  seasons reverse with their range below zero, that goes at the top.
- **Fake change:** gaps shuffled among backs within a season; (c) must not beat (a).

## The planted check (before the forecast is opened)
Made-up points on the real backs, teams, seasons and run counts: a back's talent that follows him,
a team-season effect (partly carrying over for a franchise), and play noise of the real size. Set so
(c), or (b), removes about **1%** (my middle in IDEAS.md). Found when the pass rule fires. Also 2% and
3%, and nothing planted (no team effect, so the gap can add nothing). 400 draws each. Found under 60%
at 1%: write "can't see it" for that size and don't call a null a failure. The task asks for the
deciding test regardless of power here (a ranking needs a credit), so if it can't see 1% the forecast
numbers are shown, labelled, and the verdict is **unclear**, never failed.

## The causal design beside it: the lead back out
- **Lead back:** before each game, the back with the most backs' carries over the team's previous 4
  games that season, with 40%+ of them. Week 1-4 have too little and are left out.
- **Out:** no offensive snap. **Hurt:** on the injury report that week or on an injured or PUP list.
  **Not hurt:** rest, suspension, holdout, personal, healthy scratch. A man traded or cut is left out.
  Only the first 4 games of a stretch.
- **The fall:** the team's backs' residual a run in that game, less the same in the team's previous
  4 games he played, each less what that opponent allowed to backs in its other games.
- **His gap from other games:** his gap in the two seasons before (pulled by the forecast's k), times
  his carry share in those 4 games.
- **Deciding numbers:** the mean fall, real less fake; and the slope of the fall on share × gap (1 =
  the gap is all his, 0 = none). The same slope with share × whole is beside it. Teams resampled.
- **Fake absences:** games he did play, same construction, must show nothing.
- **Planted first:** to fake absences add my middle (a slope of 0.5; a mean fall of 0.02 EPA a run).
  A number found under 60% of the time isn't opened.

## The share that belongs to the back
Of the lasting differences between backs' residual a run (noise removed), the part that follows the
back: from the covariance of one back's seasons on **different** teams (back), of two backs on the
**same** team-season (team), over season values. Share = back / (back + team). Range from 4,000
resamples of teams. **Supported** only if the estimator recovers a planted share within ±0.25 in 80%
of made-up draws on the real shape; otherwise "the data can't say". Beside it, not the same thing:
the pulled gap's and whole's season-to-season repeat for movers.

## Which credit ranks the backs (set now, not by who it flatters)
The credit that passes with the most error removed; if none passes, **whole** (a), by the tie rule,
since it is simpler and what WAR does. Ranking 2021-2024: per season, (credit a run less the season's
replacement, the 25th percentile of backs with 50+ runs) × his runs, summed. The other credits are
shown beside it as a description. Catches are untouched (WAR 7 adds them; not tested here).

## Claude's odds
I1540 as logged (2026-12-26, before any forecast): 35%; +1% less error (80% -1 to +3). Lead back out,
slope above zero with its range: 15% (middle 0.4, 80% -0.5 to 1.5). A share the data can support:
25%.

## Second build
Every deciding number is rebuilt by separate code (`rebuild.py`: its own loading and fitting).

## Amendment 1, after the planted check and before any answer
[`planted.txt`](planted.txt): the walk-forward forecast **can't see** the expected size. At a true 1%
gain it is found 13% of the time or less; at 3%, 34%. False alarms 1%. The planted world also had to
change to hold a 1% gain at all: a franchise's team effect now carries nothing to the next season
(with 40% carrying, whole-run credit already holds it and no gain exists), and the backs' talent
spread is larger than first set (0.05 to 0.07 EPA a run; at 0.03 no world reaches 1%).

**This file's line "the task asks for the deciding test regardless of power" was wrong.** The task
says to follow the shared rules, so **the forecast, its movers split, (b2), its fake change and the
movers' season-to-season repeats stay closed.** `forecast.py` is not run on real targets.

**The sharper test** ([`planted_better.py`](planted_better.py), W74): all eight season pairs at once,
next season's EPA a run on the pulled whole and the pulled gap (both pulled with k = 200, a constant
per target season), weighted by next season's runs. It asks whether the teammates' part of a back's
run carries forward less than his own part, which is I1540's claim of "says more than the whole run".
It is **not** a forecast test: it says whether the difference is real, not that VOE or WAR would
forecast better.
- **The deciding number:** the gap's slope beside the whole run; 95% range, whole teams resampled.
  **Held:** low end above zero. Otherwise **not shown** (62% found at the 1% size, so a miss is weak
  evidence, not a failure). False alarms 5%.
- Movers alone are found 22% of the time: **closed**.
- Reported beside it, deciding nothing: the slope without goal-line and short-yardage runs; the
  adjusted gap's slope; the gap's slope when his own situation-held runs are also in (is it the
  teammates, or just the situation held?); each target season left out; gaps shuffled within a
  season (must show nothing).

## Second reading (2026-12-26, added AFTER the first answers were open)
The first reading above is the result and came first. This one adds the CEO's football knowledge,
word for word, passed on by the strategy chat (not a claim to score):

> Coaches tend to take the lead back off the field when they believe the next rb can pass protect
> better, when the lead back had multiple touches in a row so that they can rest, or when they think
> that the next back is better at short yardage when there are little yards to go.

Same tests, same groups and ranges; only the situation held changes. Added to down, distance, field
position and box:
1. **Passing downs:** down by distance together; score (behind 15+, 8-14, 1-7, level, ahead 1-7,
   8-14, 15+); quarter, with the last 2 minutes of each half apart; shotgun.
2. **Rest:** the runner's own touches (runs or targets) on the plays just before, same drive (0, 1,
   2+); whether another back just had 2+ in a row; the drive's play number (1, 2-3, 4-6, 7-9, 10+).
3. **Short yardage:** the gap shown with all runs, without short runs (1-2 to go, or from the 3 or
   closer), and on short runs alone.

Read again: the sharper test's weights, the back's share, the gap ranking, and the two absence falls
that were opened (planted check re-run first). What stayed closed stays closed. No second build: it
decides nothing.

## Third reading: more seasons, 1999-2015 (written after the 2016-2024 answers, before any 1999-2015 one)
Asked by the strategy chat for the CEO's question of a bigger sample. The first reading's rule and
pass mark don't change and stay the result for 2016-2024.
- **Coverage, checked first:** play-by-play has EPA, down, to go, yard line, rusher id, scramble and
  aborted-play flags for every season 1999-2015, and rosters give every runner a position. So the
  older era starts in 1999. Team codes are already one per franchise (31 teams to 2001).
- **Same design, less held:** box count isn't recorded, so the situation is down, to go and yard
  line. 2016-2024 is **rerun the same way**, so the eras match. Expected points are fitted on earlier
  seasons of the same block (1999 and 2016 with the team left out).
- **The sharper test's deciding number** (the gap's weight beside the whole run, 95% range,
  franchises resampled, held if the low end is above zero) for 1999-2015 (pairs 1999→2000 to
  2014→2015), then 2016-2024, then pooled (1999→2000 to 2023→2024, 2015→2016 included).
- **Planted first, per sample.** Movers alone, and the walk-forward forecast (targets 2002-2015 for
  the older era, 2002-2024 pooled; same rule as before), are opened in a sample **only if found 60%
  or more at the 1% size**. The back's share is read per sample under its own made-up check.
- **An older-era weight with its range below zero goes at the top.**
- The lead-back-out design isn't extended: it needs snap counts, which start in 2012. The 2021-2024
  ranking doesn't change; a pooled pass would be a reason to revisit it, for the CEO.
