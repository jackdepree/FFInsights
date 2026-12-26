# Night batch N29, the football checks left over: rules and odds, written before any scored run

Session 2026-12-26 (branch `claude/batch-n29-3bb6d9`), started by the build chat on the CEO's word. Rows: H326 with I1147, H297,
H310, H311, H312, I1098, I1099. **I1116 is not run** (tested and killed 2026-12-25, F1135, on `pcf/retro-15`).

Row wording is `pcf/retro-15`'s. What was looked at before this file: the rows, the charter and docs, package code, table and
column names, row counts of `number_of_pass_rushers` by season. No outcome of any test below.

## Rules common to all
- Seasons end at 2024 (`seal()`); 2025 is never read. Regular season. Data read from the main checkout; nothing written there.
- Expected values (deep share, yards after the catch, separation) are fit on **earlier seasons only**. A centering inside one
  season (a season's mean taken out) is not a fitted forecast and is said where used.
- Interval: 90%, resampling players (or QBs), 2,000 draws unless stated. Shuffled copies: 19, all beaten. A tie goes to the
  simpler model (the one without the new input).
- Every null below gets a **planted check** first: a fake effect of a known size put into the real data must be found at about
  that size, and nothing planted must be found no more than about 1 time in 10. **If the planted effect of the size named is
  found less than 80% of the time and the rule fails, the verdict is "couldn't see it".**
- Gains are reported per season beside the pooled number. "Real?" and "pays?" are answered apart.

## H326 and I1147: the deep throw against the blitz
- **Throws:** pass attempts that aren't sacks, spikes or two-point tries, with air yards, rushers charted (participation).
  Blitz = 5+ rushers. Deep = 15+ air yards. Test seasons 2017-2024 (2016 only feeds the expectation).
- **Expected deep:** logistic on down, distance, field position, score, half seconds left, shotgun, no-huddle and blitz, fit on
  earlier seasons. **Habit** = a season's mean (deep - expected) on a QB's or caller's throws against the blitz.
- **Caller:** the opening offensive coordinator, the head coach where none is named (`coordinators`; who really calls is not
  recorded). A second reading uses the head coach throughout.
- **H326 rule:** over adjacent seasons with 60+ blitz throws each, `r_qb` = the QB's habit's repeat where his caller changed;
  `r_caller` = the caller's repeat where his main QB changed. **Held if** `r_qb - r_caller > 0` with its interval above zero
  and beyond all 19 copies (the caller labels shuffled within season). Also read: QBs who changed team; a crossed QB and caller
  model's two spreads; the same on all throws (a reading, not the rule).
- **I1147 rule (habit and cost):** *habit held* if the QB's blitz habit repeats (season to season r, interval above zero);
  *costs* if the offence's EPA per blitz dropback falls as the habit rises (slope over QB-seasons, the QB's own earlier EPA held,
  interval below zero). **Pays** if next season's EPA per dropback forecast (his last season's EPA per dropback, pulled) gets
  better with the habit added, walk-forward, interval above zero and all 19 copies beaten. Idea graduates only if habit and
  cost both hold.
- **Planted:** a fake QB habit (each QB a fixed extra deep probability against the blitz, sd 4 points of share) must lift
  `r_qb - r_caller`; the same by caller must lower it.
- **Odds** (from the rows): CEO 35% (H326). Claude 65% the share follows the QB more than the caller; 35% the gap clear of zero;
  8% improves next season's forecast. I1147: 50% habit is his (repeat 0.30, 80% 0.05 to 0.50); 10% forecast.
  **Added:** H326 gap `r_qb - r_caller` middle +0.10 (80% -0.15 to +0.35).

## H297: a QB who fits a coach
- **Measure:** per QB-season (150+ attempts, 2006-2024), yards per target above what each receiver did in earlier seasons with
  other passers (pulled to his position's mean by 60 targets). Season mean taken out. Coach = head coach (the game's). EPA per
  dropback (season mean out) is read beside.
- **Rule:** the covariance of adjacent seasons for the same QB and coach, less the same QB under a new coach, less the same
  coach with a new QB, is the variance of the pair's own part. **Held if** its interval (QBs resampled) is above zero and beyond
  19 copies simulated with no pair part on the real QB-coach-season graph.
- **Planted:** a pair part of sd 0.20, 0.35 and 0.50 yards a target added; power at 0.35 is the one the 80% bar reads.
- **Pays:** next season's yards per target for QB-seasons with a returning coach, his pooled earlier value against that plus the
  pair's part, walk-forward 2013-2024.
- **Odds:** CEO 40%. Claude 50% real beyond QB and coach apart; 15% improves a projection. **Added:** pair sd middle 0.15 yards
  a target (80% 0 to 0.35). Seen before (the row): Purdy's lift and Shanahan's other QBs; Purdy has had one coach.

## H310: drops
- **Receivers, throw by throw (2022-2024, FTN):** drops per catchable ball that isn't contested (the CEO's "perfect"), 30+ such
  balls a season. **By week (2018-2024, PFR):** drops / (receptions + drops), 40+. The share of a season's spread that is real =
  1 - mean binomial sampling variance / observed variance. Repeats season to season, and on a new team.
- **The QB:** his receivers' drop rate per catchable ball (PFR 2018-2024, 200+ attempts): repeat and real share.
- **"Mostly luck" held if** the receiver's real share is below 50% with its interval below 50% on the longer series. **"Can be
  a skill"** if his repeat's interval is above zero. **"Never the QB's"** holds if the QB's drop rate doesn't repeat (interval
  reaches zero). H310 as worded **held** only if all three hold; failed on the first two is failed, on the third alone is
  "held in part".
- **Planted:** a fake drop skill per receiver (sd 2 points) added as binomial draws: the real share and the repeat must rise by
  about what it adds.
- **Pays:** next season's completion rate and yards per attempt (QBs 2018-2024, 200+ both years): this season's rate against
  the rate with drops counted as catches (and their yards at his yards per catch), walk-forward 2020-2024, interval above zero.
- **Odds:** CEO 60%. Claude 70% as worded; 20% that the drop credit improves his forecast. **Added:** receiver real share middle
  25% (80% 10 to 45%); forecast gain -0.3% (80% -2% to +1%). Seen before: F186 (a QB's drop rate is noise), F643.

## H311: yards after the catch on short throws
- **Plays:** completions with air yards below 10. **Over expected:** YAC less the mean of its cell (air yards in bands, down,
  field position band, pass location), from earlier seasons (2006 on).
- **Rule:** player-seasons with 25+ such catches, adjacent seasons, **movers**: next season's YACOE on (a) his own last season
  and (b) the last season of the other receivers on his new team, both in the same regression. "His share" = a / (a + b),
  negatives set to zero. **Held if** (a) - (b) > 0 with its interval above zero. Stayers and everyone are read beside, and so is
  the rate of 20+ yard gains. A second reading weighs the new passer's last season in place of the team.
- **Planted:** a fake trait per receiver (sd 0.5 yards) and, apart, per team-season must move (a) and (b) respectively.
- **Pays:** next season's yards per target (I1098's frame and baseline) with his YACOE added.
- **Odds:** CEO 60%. Claude 55% as worded; 12% improves a forecast. **Added:** his share middle 70% (80% 45 to 95%); forecast
  gain 0.0% (80% -0.5 to +0.8%). Seen before (the row): YAC over expected follows a receiver at 0.54 (F981) and not once expected
  yards are fit on earlier seasons (F661); a season shows about a quarter (0.25); rookies' edge is nearly all YAC (F1006).

## H312: open on their own, or schemed
- **Scheme score (frozen here):** share of his targets on designed looks (screen, play action, motion, or thrown behind the
  line), 2022-2024, less what his average depth and position explain within that season.
- **Own score (frozen here):** NGS average separation less what average depth and position explain, fit on earlier seasons (2016
  on). Both need 40+ targets.
- **Rule:** (a) both scores repeat season to season (interval above zero), for movers too where seen; (b) read once, after the
  scores are frozen and computed: the CEO's schemed names (Samuel, Rice; Burden has no season before 2025, which stays closed)
  stand above the own-open names (Jefferson, St. Brown) on the scheme score, every one; (c) receivers whose team or caller
  changes: those in the top third on scheme score lose more yards per target than the rest (interval above zero). **Held** if
  (a) and (b); (c) is Claude's own claim, read apart. Failed if (a) or (b) fails.
- **Planted:** (c) a fake loss of 0.5 yards a target on schemed movers must be found.
- **Pays:** next season's yards per target (I1098's baseline) with the scheme score added.
- **Odds:** CEO 55%. Claude 60% the named groups separate; 40% schemed lose more; 8% improves a forecast. **Added:** the scheme
  score's repeat middle 0.5 (80% 0.3 to 0.7). Seen before (the row): separation follows a receiver (F995); names are partly depth.

## I1098: the QB's lift in a receiver's season projection
- **Rows:** WR, TE, RB with 30+ targets in the season before and in the season, whose week-1 depth chart QB1 (known at the start
  of week 1) isn't his main passer of the season before. Season 2018-2024; earlier check 2012-2017.
- **Baseline** ("our shipped projection": no season yards-per-target projection is shipped on `main`; this is the stand-in,
  and the report says so): least squares, earlier seasons, on his yards per target of the last three seasons (weights 1, 0.5,
  0.25, pulled to position by 60 targets), player-opportunity's EPA-a-target efficiency, average depth, position, age in years
  of experience.
- **Lift:** yards per target with one effect per receiver and one per QB (ridge 60 and 150 targets), fit on earlier seasons and
  **without the receiver predicted**; the input is new QB1's lift less the old passer's (0 for a QB with no targets before).
- **Rule:** squared error of yards per target, baseline with and without the input; interval above zero (receivers resampled)
  and all 19 copies (the input shuffled among the season's rows) beaten. MAE and season receiving yards (player-opportunity's
  targets forecast times yards per target) read beside. The realized main passer (hindsight) read apart as the ceiling.
- **Planted:** +0.5 yards per yard of lift gap added to the outcome.
- **Odds** (row): Claude 45%; error on those receivers' yards per target -1.0% (80% -3.0% to +0.8%). Seen: 0.57 yards a target
  per yard of lift gap, with no projection beside it.

## I1099: a poor run defense in the team carries forecast
- **Base:** the shipped team carries forecast (least squares on the team's last-8 targets and carries and the opponent's last-8
  allowed, the Saturday form, walk-forward by season). **Added:** the opponent's yards a carry allowed over its last eight games
  (all rushes, as play-by-play counts them; no VOE output is read, so decision 0114's fix doesn't enter).
- **Rule:** squared error on team carries, 2018-2024, interval above zero (team-seasons resampled), all 19 copies beaten.
  Earlier check: 2014-2017.
- **Planted:** +1 carry per standard deviation of weakness added to the outcome.
- **Odds** (row): Claude 25%; -0.1% of error (80% -0.4% to +0.2%). Seen: +0.53 points of run share a standard deviation.
