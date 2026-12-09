# Night batch D10 (retro 10's dreams: I670-I678): odds and pass rules, written before any run (2026-12-09)

The odds and sizes in **Odds** are the ones in `IDEAS.md` (written at retro 10). Odds marked "side" or "second outcome" are written now. Nothing below was run first. Looked at before writing (no result read): `IDEAS.md`'s rows, N18's and D9's reports and code, column names and schemas of play-by-play, participation, FTN, the combine, draft picks, players, PFR season rushing and qb-talent's `next_season` history, and the combine's known-at row in `DATA_SOURCES.md` (present: "the day after that year's combine ends"; the combine is known before the draft, so a rookie's row is usable from his first game).

**Common to every idea.** Every script starts with `seal()` (decision 0079), reads only 2024-and-earlier files (filtered at the read where a saved history holds 2025), fits on earlier seasons only, saves per-season gains beside the pooled gain (`d10_iNNN_seasons.csv`), and breaks ties to the simpler side (a tie is a 90% interval that includes zero). A "gain" is the share of squared error removed. Fits are plain least squares or fixed-penalty ridge with no seed, so the five-seed interval (decision 0083) doesn't apply; where a script draws a resample, its seed is fixed and stated. **The obvious-input check:** each script reports the plainest input beside the idea's (last season's own value, league average, draft round, or the unmatched difference), and every fit with a new input beats 19 copies of that input shuffled across rows within season. Mover tests reuse `pcf.validation.owners` (stayers' repeat must be 0.2+, movers keep the stated share, and movers' own r has a 90% interval above 0; players resampled).

## I670: a QB's style travels (his efficiency doesn't)

**Odds:** 50% at least 3 of the 5 keep 60%+ of stayers' repeat with the movers' interval above 0; depth of target keeps about 70% (80% 35% to 100%). A player idea: no margin outcome (W32).
**Side bets (kept share, one each):** depth of target 80% passes (70%, 35 to 100); scramble rate 75% (65%, 30 to 100); time to throw 55% (60%, 15 to 100); sack rate a dropback 25% (25%, −30 to 80); play-action share 30% (not scorable).

- **Who:** QBs with 200+ dropbacks both seasons (a dropback is a pass attempt, sack or scramble), 2009-2024; his team is the one he had the most dropbacks for. Mover = that team differs next season.
- **Measures:** depth of target (air yards over attempts with air yards), scramble rate (scrambles a dropback), sack rate (sacks a dropback), time to throw (participation, 2016-2024, over his attempts and sacks with a value), play-action share (FTN, 2022-2024, two season pairs).
- **Pass (per measure):** stayers' r 0.2+, movers keep 60%+, movers' interval above 0. **Pass (the idea):** 3 of the 5. A measure with under 20 mover pairs reads "too few" and counts as not passing.
- **Reported:** 2016-2024 for every measure, so the five sit on one window; EPA a dropback beside as the shipped contrast (F442).

## I671: the new QB owns a moved receiver's efficiency

**Odds:** 45% the QB term clearly adds; +1.5% (80% −0.5% to +4%). Player idea: no margin outcome.

- **Who:** WRs and TEs who changed main team, 30+ targets both seasons, season pairs 2016→2017 on; test seasons (the season being forecast) 2019-2024, walk-forward: each season's fit uses only pairs whose next season is earlier.
- **Target:** next season's yards a target (EPA a target is reported beside).
- **Base:** his own last-season yards a target. **New:** plus the rating of his new team's quarterback, qb-talent's preseason rating (`next_season`, v2, EPA a dropback, for the season being forecast) of the new team's **Week 1 starter** (the team's first-game starting QB, known before kickoff; a team with no rated starter gets the league mean).
- **Pass:** gain with a 90% interval above 0 (players resampled), and it beats 19 shuffled copies of the rating (shuffled among moved rows within season).
- **Reported:** also his last-season EPA a target as the base; the QB term alone; stayers' (same-team) rows as the contrast: does the teammate's QB rating add for them.

## I672: a mover's depth is his plus his new QB's

**Odds:** 60% the QB term clearly adds; +6% (80% +1% to +15%). Player idea: no margin outcome.

- **Who:** moved WRs, 30+ targets both seasons, season pairs 2009→2010 on, test seasons 2013-2024, walk-forward.
- **Target:** next season's depth of target. **Base:** his own last depth. **New:** plus the new Week 1 starter's last-season depth of throw (his air yards over attempts in the season before the move year; a starter with under 100 attempts that season gets the league mean).
- **Pass:** gain 90% interval above 0, beats 19 shuffled copies. **Reported:** the same on stayers; on 2009-2015 and 2016-2024 apart.

## I673: labor economics' movers design (AKM) for receivers

**Odds:** 40% the player effect keeps 50%+ across a move; kept about 45% (80% 15% to 80%). Player idea: no margin outcome.

- **Fit:** receivers' (WR, TE) EPA a target on a player effect and a team-season effect, ridge-shrunk toward zero (penalty: 150 targets on the player effect, 300 on the team-season effect, fixed now; 75/150 and 300/600 reported beside), backfitting 40 rounds, weighted by targets. For each season s, **fit only on seasons up to s**; the player effect at the end of s is that player's.
- **Test:** pairs s→s+1, 30+ targets both seasons, 2009-2024. The player effect at s against his raw next-season EPA a target, movers against stayers (`owners.kept`), compared with the **raw** last-season EPA a target (the shipped form) on the same rows.
- **Pass:** the player effect's kept share is 50%+, movers' r has an interval above 0, and the kept share exceeds the raw value's kept share on the same rows. **Reported:** movers' r and kept for both, per season pair.

## I674: F633 attacked: other injuries riding along

**Odds:** 20% it breaks (the adjusted cost falls below half, 0.03 EPA a play); the cost stays about 0.052 (80% 0.035 to 0.065). **Second outcome (margin):** 20% it breaks (the adjusted cost falls below 1.5 points); the cost stays about 2.8 points (80% 1.2 to 4.2).

- **Design:** D9's `d9_i603` (QB absences, 2016-2024, matched on last-8 form, same or adjacent season, within 0.04, 8 nearest). Added: **the other starters missing**, counted in the game and in each matched game: offensive starters (usual snap share 50%+, not the QB) who played no snap or are listed Out or Doubtful. The VOE value missing (the sum of those players' last-season VOE value times usual share, from `job_sums`' miss columns) beside.
- **Forms:** (a) the adjusted cost: the absence-minus-matched EPA difference regressed on the difference in other starters missing, the intercept being the cost at equal others; (b) the same with the matches also required to have the same count of others missing (±1); (c) only absences with 0 others missing.
- **Pass (break):** form (a)'s cost point estimate is above −0.03 **and** its interval includes zero. Otherwise F633 holds. **Reported:** the share of absence games with 1+ other starters missing against the matches'; each form's EPA and margin.

## I675: a big receiver's red-zone touchdown rate

**Odds:** 15% the big group repeats at r 0.25+ with an interval above 0 and the rest don't; r about 0.12 for the big group (80% −0.05 to +0.30). Player idea: no margin outcome.

- **Who:** WRs and TEs with 8+ red-zone targets (inside the 20, regular season) both seasons, 2009-2024. **Big:** 6'3" and up or 215 lb and up (the roster's height and weight that season; one measure a player-season from the first roster game).
- **Measure:** touchdowns a red-zone target. **Repeat:** r from one season to the next, each season's mean out; 90% interval resampling players; movers and stayers pooled (the claim is about repeat).
- **Pass:** big group r 0.25+, its interval above 0, **and** the rest not (r under 0.25 or an interval including 0). **Reported:** each group's pairs; per season pair; the two groups' r difference with its interval; stayers only.

## I676: combine speed and size set a rookie's style

**Odds:** 60% the combine clearly adds for depth of target; +8% (80% +2% to +20%). Player idea: no margin outcome. **Side:** yards-after-catch share 40%; +4% (−3% to +12%).

- **Who:** rookie WRs with 30+ targets in their first season, 2009-2024, joined to the combine through the PFR id (`players` links the ids). A rookie with no combine row, or no forty, gets the training mean and a missing flag. **Known-at:** the combine is known before the draft (`DATA_SOURCES.md`).
- **Targets:** first-season depth of target; first-season yards-after-catch share. **Base:** draft round. **New:** plus the 40-yard dash, height, weight (and the missing flag). Walk-forward by draft year, test years 2013-2024.
- **Pass:** depth's gain 90% interval above 0 (rookies resampled) and beats 19 shuffled copies of the combine columns. **Reported:** overall pick as the base; the dash alone; the TE and RB rookies apart.

## I677: teams plan around an announced absence

**Odds:** 40% time to throw falls clearly; −0.04 s (80% −0.10 to +0.01). **Side:** quick-pass share rises 35%; +1.0 point (80% −1.0 to +3.0). **Second outcome (margin and unit EPA):** the margin less Elo's forecast moves by 0 points (80% −1.0 to +1.0), and the offense's EPA a dropback by −0.01 (80% −0.04 to +0.02); 25% either is clearly negative.

- **Team-games:** 2016-2024 regular season, with 1+ offensive-line starter (usual snap share 50%+, position T, G, C or OL) listed **Out** on the final report. Compared with the same team's other games that season with no OL starter Out: the within-team-season difference, season-weeks resampled.
- **Measures:** the team QB's mean time to throw on his attempts and sacks (participation), quick-pass share (time to throw under 2.5 s); the second outcomes above.
- **Pass:** time to throw's interval is below 0. **Reported:** by number of linemen out (1, 2+); each season; 19 copies of the flag shuffled within team-season.

## I678: a back's receiving style travels (his rushing efficiency doesn't)

**Odds:** 55% targets a pass snap keep 70%+ **and** yards a carry keeps under 40%; target share kept about 75% (80% 45% to 100%). Player idea: no margin outcome. **Side bets (kept):** targets a pass snap 65% passes at 70%+; depth of target 35% passes; yards-after-catch share 50% passes; yards before contact a carry (PFR, 2018-2024) 40% under 40%.

- **Who:** RBs (FB and HB folded in) with 100+ snaps both seasons, 2016-2024 (snaps from participation: his plays on the field; passes on the field for the target rate). Main team: the one with the most targets plus carries.
- **Measures:** targets a pass snap on the field, depth of target, yards-after-catch share (his catches), yards before contact a carry (PFR season table, 2018-2024), and yards a carry (play-by-play, 2016-2024) beside.
- **Pass (the idea):** targets a pass snap passes `owners` at 70%+ kept (stayers 0.2+, movers' interval above 0) **and** the rushing measure's kept share is under 40%. **Reported:** each measure's kept share and interval, and each season pair.
