# Older seasons, part two: method

Written 2026-12-24, after the field coverage table and before any season-to-season r. The plan, bets and odds are in [PLAN2.md](PLAN2.md) and the rows H341, I1201, I1202. Changes after this commit go in a dated line at the bottom.

## Coverage ([explore2/coverage.txt](explore2/coverage.txt))

A field is usable from the first season it is filled on 85% or more of the plays it belongs to, and stays so after. Depth, the expected values (cp, expected yards after catch, expected rush yards) and QB hits: 2006. Receivers named on incompletions: 2009 (1% in 2006-2008, 87% to 97% after). Tackle-for-loss names: 2008 (none before). Sacks and passes defended: 2006. Snap counts: 2012, so Part A uses none. QB hits are charted on 11% of dropbacks in 2006-2012 and 14% since 2015; each season's average takes the level out.

## Shared rules (Part A)

- Regular season, plays with a down (no two-point tries). 2025 and 2026 are never read.
- **Games played:** the play-by-play names him in any player-id column that game. Weekly roster status doesn't separate inactives before 2019, and snap counts start in 2012, so neither is used. A defender or receiver who played and was never named loses that game, the same way in both eras.
- **Team and position:** team of each game from the weekly roster (status ACT first), main team by `owners.main_team`; position group from the season's weekly roster (most games): QB, RB (with FB, HB), WR, TE, DL, LB, DB. Players with no group are dropped.
- **Pairs:** `owners.season_pairs` (a player-season with the floor, joined to his next; `moved` when his main team changed). Both seasons must be at or after the stat's first season. **Old era:** both seasons 2015 or before. **New era:** both 2016 to 2024. The 2015-2016 pair is in neither.
- **Season average:** each rate minus the mean of the pairs' rates in that season and position group (the group of season s for both ends), the convention `owners.kept` uses, with position added. Then `owners.kept` and `owners.kept_interval`.
- `pcf.validation.consistency` measures teams' split halves and Fisher intervals, not players across a move; it is not used.

## The 19 stats

A dropback is `qb_dropback`, no spike or kneel; the QB is the passer, or the rusher on a scramble. An attempt is a pass attempt that is not a sack or scramble.

| # | Stat | Group | Formula | Floor (player-season) | From |
|---|---|---|---|---|---|
| 1 | qb_depth | QB | air yards / attempts with air yards | 200 dropbacks | 2006 |
| 2 | rec_depth | WR, TE | air yards / targets with air yards | 30 targets | 2009 |
| 3 | qb_hit_taken | QB | dropbacks with `qb_hit` / dropbacks | 200 dropbacks | 2006 |
| 4 | qb_hit_made | DL, LB | his `qb_hit_1/2` / opponents' dropbacks in games he played | 8 games | 2006 |
| 5 | sack_rate | QB | sacks / dropbacks | 200 dropbacks | 2006 |
| 6 | scramble_rate | QB | scrambles / dropbacks | 200 dropbacks | 2006 |
| 7 | cpoe | QB | mean `cpoe` on attempts that have it | 200 dropbacks | 2006 |
| 8 | qb_yacoe | QB | (yards after catch − `xyac_mean_yardage`) / completions with both | 200 dropbacks | 2006 |
| 9 | yac_share | WR, TE | yards after catch / receiving yards on completions | 30 targets | 2009 |
| 10 | catch_oe | WR, TE | (caught − `cp`) / targets with `cp` | 30 targets | 2009 |
| 11 | target_share | WR, TE | his targets / his team's targets in games he played | 30 targets | 2009 |
| 12 | ryoe | RB | (rushing yards − expected, `ff_opportunity_rush`) / carries with it | 50 carries | 2006 |
| 13 | stuffed | RB | carries for 0 yards or fewer / carries | 50 carries | 2006 |
| 14 | rb_targets | RB | targets / games played | 50 carries | 2009 |
| 15 | sacks_game | DL, LB | sacks (half = 0.5) / games played | 8 games | 2006 |
| 16 | pd_game | DB, LB | passes defended / games played | 8 games | 2006 |
| 17 | tfl_game | DL, LB, DB | tackles for loss / games played | 8 games | 2008 |
| 18 | int_rate (luck) | QB | interceptions / attempts | 200 dropbacks | 2006 |
| 19 | td_target (luck) | WR, TE | touchdown catches / targets | 30 targets | 2009 |

A carry is a run play (not a scramble) with a named rusher. F650's table used PCF's own expected yards after catch; this uses nflverse's, one column for both eras. The expected values come from models fitted on all seasons; this is a description, not a forecast.

## The reads and their pass rules

- **(a) stat by stat:** old movers' r minus new movers' r; 90% interval from 2,000 resamples of players (a player's pairs in both eras move together), seed 0. **Clear difference:** the interval leaves zero. **Match:** not clear and the interval is inside −0.15 to +0.15. **Can't tell:** anything else. **Passes** if no more than 4 of the 19 are clear. If more than half are *can't tell*, (a) is **unclear**, not passed.
- **(b) the ranking:** Spearman r between the eras' movers' r across stats, with and without the two luck stats; 90% interval from the same player resamples applied to every stat at once. **Passes** if the point estimate with all 19 is 0.7 or better; the other is printed.
- **Part A passes** only if (a) and (b) both pass; it is unclear if (a) is unclear and (b) passes.
- **Also printed:** stayers' r, movers' r, share kept with its interval, pair counts, and movers' r by 2006-2010, 2011-2015, 2016-2020 and 2021-2024 for every stat (the rival story).
- **Extra looks, no verdict:** QB hits taken and made side by side (stats 3 and 4); among moved receivers in each era, the partial correlation of next-season depth with his own last depth and with the new team's main QB's last-season depth.

## Planted checks, Part A

For each stat, synthetic movers on the real players and pair counts: next value = r × (his standardised value) + √(1 − r²) × noise, r the new era's observed movers' r (kept between 0 and 0.9). 200 draws each, 300 resamples.
- **Nothing planted** (same r in both eras): share of draws called clear (expect about 10%) and called match.
- **A gap of 0.30 planted** (old r lower by 0.30): share called clear (the test's power), and the mean measured gap (expect about −0.30).

## Part B

- **Plays:** pass and run plays with EPA, down and yards gained, regular season, as `realplays.py`. True lineups 2016-2024 need 11 a side.
- **Reproduction first:** `realplays.py`'s ridge (its own cross-validated penalty, raw EPA, 500+ snaps both seasons) must give stayers within 0.02 of 0.290 and movers within 0.02 of 0.101. Otherwise stop.
- **Credit, everywhere else:** one ridge per season, raw EPA, **penalty 3000 for every lineup source** (F747's usual choice). Credit is read within position (minus the season × position mean among players with 500+ snaps). Defence is signed as the effect on the offense's EPA.
- **Lineup sources** (part one's `H` fill): `p_sequence` as weights (**primary**), the `likeliest_sequence` 11, the snap-matched `best_sequence` 11, and snap share alone (`p_share` as weights). Position group from the fill's cells.
- **Step 2 (2016-2018), the deciding one:** true and filled on the same plays. r of filled credit with true credit, player-seasons with 500+ true snaps; then stayers' and movers' carry on the same pairs (500+ true snaps both). **Passes** if r ≥ 0.80 and movers' carry from the primary fill is no more than 0.05 below the true lineups'. Offense, defense and position printed.
- **Step 3:** carry from 2013-2015 filled beside 2016-2018 filled (500+ weighted snaps both), 90% intervals from players. **Step 4:** movers pooled, 2013-2015 filled plus 2016-2024 true, beside 2016-2024 true; the 2015-2016 pair is left out. "Tighter" is a narrower interval, "same middle" within 0.05. Steps 3 and 4 describe; they don't decide.
- **Planted checks:** 40 fake leagues each on the 2016-2018 plays with the **true** lineups generating: EPA shuffled within season × down × play type × distance band (no player skill), and the same plus a fixed skill for every player (normal, sd 0.05 EPA a play, offense added, defense subtracted), the same in all three seasons. Each league is fitted through true and filled lineups. **Pass:** with no skill, the filled movers' carry averages within ±0.03 of zero; with skill, it averages at least half the true lineups' and above the no-skill leagues' 95th percentile.
- **Part B passes** if step 2 passes and both planted checks pass. If a planted check fails, B is unclear.

## Verdict

H341: held if A and B both pass, held in part if one does, failed if neither does, unclear if the data can't tell. Proposals only.

## Running twice

Everything runs a second time from the raw tables into `pcf/data/older-seasons-2/run2/`, and the text outputs are compared. The filled lineups are part one's (read only), not rebuilt here.

## Dated changes

- **2026-12-24, after a first Part A run:** weekly rosters before 2016 spell five teams ARZ, BLT, CLV, HST and SL. The first run didn't map them, so in the old era about 16% of receiver games had no team total (the same for pass-rusher hits' dropback counts). The mapping is added and Part A rerun; the first output is not kept. No rule, floor or threshold changed. The first run's headline, for the record: read (a) unclear (1 clear difference, 3 match, 15 can't tell), read (b) rank r +0.81.
