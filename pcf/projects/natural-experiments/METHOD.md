# Natural experiments: the common method

Written and committed on 2026-12-24, **before any outcome was read or any change counted**. Changes after that are logged at the bottom, with the reason, and both versions are reported.

**Stage 1 tests no new football claim.** Real treated-against-comparison effects *after* a change are computed only for the three known answers. For every other kind the scripts read outcomes before the change (the alike check) and on fake dates, never the real effect.

## 1. The estimate
One estimator for every kind: a **matched difference-in-differences** on team-games, regular season only.

- **Change:** team, season, and `g`, the first game it affects.
- **Pre window:** the team's last 4 games before `g` in the same season in which the change was not yet there. At least 3.
- **Post window:** game `g` onward while the change lasts, up to 4 games. At least 1.
- **Comparison teams:** the 5 teams nearest on **long-run form**, among teams in the same season with no change of this kind and no major change (§3) over the same weeks. They need at least 3 pre and 1 post games in those weeks.
- **Long-run form:** the outcome's mean over the team's 16 games before its pre window (across seasons, at least 8). It deliberately stops **before** the pre window, so the alike check can fail.
- **Effect:** (post − pre) for the changed team, less the mean (post − pre) of its comparison teams. The answer is the mean over changes.
- **Interval:** 90%, from 2,000 resamples of the changed **team-seasons** (not plays, not games). Seed 20261224.

## 2. Outcomes

| Name | What it is | Years |
|---|---|---|
| `off_epa` | offense points added a play (`team_game.efficiency`) | 1999-2024 |
| `def_epa` | points added a play allowed (higher is worse) | 1999-2024 |
| `run_epa` | offense points added a run play | 1999-2024 |
| `pass_oe` | pass rate over expected, in points (play-by-play `pass_oe`) | 2006-2024 |
| `ttt` | mean time to throw, seconds, games with 15+ timed dropbacks (participation) | 2016-2024 |

## 3. Who is a starter, what is a change, what is "clean"
- **Usual share:** the player's mean snap share on his side over the team's previous 4 games that season, counting games he played; at least 2 of them.
- **Starter:** usual share of 50% or more. **Lead back:** the back with the most carries over those games. **Top receiver:** the wide receiver with the most targets. **Tight end:** the one with the highest usual share. **Lineman:** a tackle, guard or center starter. **Key defender:** a defender with a usual share of 80% or more.
- **Starting QB:** the passer named as starter in the schedule (`qb_id`). The usual starter is the one with the most starts in the previous 4 games.
- **Onset:** he played the team's previous game and does not play this one.
- **Reason**, in this order: suspended (roster status `SUS`, or a suspension in the transactions naming him); health (listed Out or Doubtful, on a reserve list, inactive, or named hurt in the previous game); traded; otherwise "other or unknown". **A missing report is never read as healthy:** non-QB "other or unknown" absences are listed and not graded. 2013-2015 (no weekly roster status) are listed; A is graded on 2016-2024.
- **Hurt in-game:** a starter the play-by-play names as injured, who plays under half his usual share. `g` is that game. Known only in the game.
- **Major change**, for the "clean" flag, in games `g-2` to `g+2`, other than the change itself: a starting-QB change (out, benched or back); a new head coach; a new coordinator on the same side; an in-season trade of a starter; a starter's suspension; or **two or more** other starters on the same side newly out or back. **Clean** = none of these.
- "Two or more" because one other starter moving in five games is routine; the count with zero others is reported beside it.
- **"Same side":** offense for offensive changes and head coaches, defense for defenders and defensive coordinators.

## 4. The kinds

| Kind | Rows graded | Outcome | Smallest effect worth seeing | Source that dates it |
|---|---|---|---|---|
| A. Starter out (health) | QB, lead back, top receiver, tight end, lineman; hurt in-game (all roles pooled) | `off_epa` | QB 0.04; others 0.02 | schedules, snaps, injuries, weekly rosters, play-by-play |
| | key defender | `def_epa` | 0.02 | |
| B. Suspension | all starters | the side's EPA | 0.03 | weekly rosters, `espn_transactions` |
| C. Coach or play caller in season | head coach, offensive coordinator, defensive coordinator, and the three pooled (in "better for the team" points) | side's EPA | 0.03 | schedules (head coach); `espn_transactions` and Wikipedia notes (coordinators) |
| D. Trade in season | giving team, receiving team (starter trades) | side's EPA | 0.02 | `trades` |
| E. Rule change | listed only: no untouched team | | | hand list |
| F. Same back, new line; same line, new back | the two, season level | `run_epa` | 0.02 | snaps, player stats |
| G. Guarantees run out | listed only (team-capital's build owns the test) | | | contracts |
| H (added). QB benched | | `off_epa` | 0.04 | as A |
| I (added). Starter back after 3+ games out | all roles pooled | side's EPA | 0.02 | as A |

- **Second outcomes**, reported and graded but not counted for a pass: `ttt` for the lineman (0.02 s), `pass_oe` for the QB (1.5 points).
- **F at season level:** a "game" is a season. Pre window: seasons `s-2` and `s-1`; post: season `s`; long-run form: season `s-3`. "Same back" = same lead back (most carries). "New line" = 2 or fewer of last season's 5 most-used linemen among this season's 5; "same line" = 4 or more; "new back" = a different lead back. Comparison teams: teams with neither change that season. Clean = same head coach and same main QB in `s-1` and `s`.
- A head coach who returns after fewer than 2 games away is a fill-in, listed and not graded.

## 5. The grade
Graded on the **clean** changes. The same numbers on all changes are reported beside and do not count.

1. **Alike before.** Changed less comparison teams in the pre window, in **level** (mean) and **direction** (mean of the last 2 pre games less the mean of the earlier ones; for F, `s-1` less `s-2`). **Fails** if either difference has a 90% interval excluding zero **and** a size of at least a quarter of the smallest effect worth seeing.
2. **Fake dates**, two kinds, both must pass.
   - **Random team:** 500 draws. Each replaces every change with a random team-game of the same season and week (same post length) with no change of that kind and no major change. Pass: at most 15% of draws have a 90% interval excluding zero (10% is chance), and the mean fake effect is under a quarter of the smallest effect worth seeing.
   - **Same team, earlier:** pretend each change came 4 games earlier, with the whole fake post window before the real change. Pass: the 90% interval includes zero. With fewer than 20 such cases it is "not run" and does not count against the kind.
3. **Smallest visible effect.** An effect of known size is planted on the fake-date draws. The smallest visible effect is the size found (interval excluding zero, right sign) in 80% of draws. **Pass:** it is no bigger than the smallest effect worth seeing. Otherwise the kind is "couldn't see it". One end-to-end check per row plants the worth-seeing effect into the team-game table and reruns the whole estimator.

A **row passes** if all three pass. A **kind passes** if any of its primary rows passes; how many rows passed is reported.

## 6. Go or no-go, as the kickoff wrote it
- **Go** needs: at least three kinds with a row that passes checks 2 and 3 (enough clean changes, fake dates empty), and at least two of the three known answers recovered.
- **I1174** ("at least three kinds pass their grade") needs all of checks 1-3.
- Only the kickoff's kinds (A to F) count. H and I are reported and do not count.
- **I1175:** fails "alike before" (check 1) for the pooled coach row. Each coach row is reported.

## 7. The known answers
Same estimator, clean changes (primary), all changes beside. "Recovered" = right sign **and** our known size inside the 90% interval. Whether the interval excludes zero is reported too, and fake dates are run for each.

| Known | Sample | Outcome | Our size |
|---|---|---|---|
| F633/F653: a starting QB out costs points | QB changes, out or benched (A-QB and H) | `off_epa` | -0.056 (the interval must reach the range -0.059 to -0.056) |
| F656: a lineman out, ball out sooner | A-lineman | `ttt` | -0.024 s |
| F390: a backup's team throws less | QB changes, out or benched | `pass_oe` | -1.73 points |

## Limits known in advance
- Comparison teams are reused across changes; the interval does not count that.
- A play caller is seen only through the head coach and coordinators. A head coach taking or giving up the calls is invisible here.
- With many rows, some will pass or fail a check by chance.

## Changes after a result was seen
Both seen on the first grading run. No real effect after a change had been read: only the pre windows and fake dates.

1. **Version 2, a sensitivity run beside the method above (which still decides go or no-go).** The "two or more other starters" rule of §3 is dropped, for the comparison teams and for the clean flag. Why: with it, an average change had about 3 teams it could be compared with (5 were asked for), fake picks repeated the same team-games, and changed teams were compared only with teams that had had no churn, which were playing better going in. Version 1 is as written; version 2 keeps every other rule.
2. **The end-to-end plant (§5.3) is run one fake change at a time.** Planting every fake change into the table at once also planted the comparison teams, because both come from the same few teams; a real change can't be in its own comparison team (§1). This check verifies the wiring and does not enter any pass rule.

## Addition: what kind of star was absent (asked by the strategy chat, 2026-12-24)
**What had been read by then:** outcomes had been read for stage 1: pre-window outcomes of changed and matched teams, effects on fake dates, and the real effects for the three known answers. Nothing had been split by any rank or role. **No outcome is compared between these groups** (H333 and H334 wait for the CEO's confidence).

Three columns for kinds A, B and D, each from what was known before the change (season `s`, week `w`):

1. **`box_rank`:** percentile (0 to 1, higher is more) at his position of a box score a game, over all of season `s-1` plus season `s` before week `w`, regular season. The population is every player at that position with 4+ games in the window; he needs 4 too.
   - QB, RB, WR, TE: passing yards/25 + 4 x passing TDs - 2 x interceptions + (rushing + receiving yards)/10 + 6 x (rushing + receiving TDs).
   - DL, LB, DB: solo tackles + 0.5 x assists + 4 x sacks + 1 x tackles for loss + 1 x QB hits + 6 x interceptions + 1.5 x passes defended + 3 x forced fumbles + 6 x defensive TDs.
   - OL: empty. The box score has nothing for a lineman.
2. **`value_rank`:** percentile at his position of our saved walk-forward value for season `s-1`. WAR's sized season total (`forward_points`, run `a8774897…`, multipliers fit through that season) where it covers him; otherwise VOE job values version 1 (points per chance x chances, summed over jobs; run `1ac8bb36…`, the one WAR reads). The two are ranked apart, never mixed in one percentile; `value_source` says which. Empty where neither covers him, never zero.
3. **`role`:** roles-archetypes version 1 (run `696a3f0b…`), his row for season `s-1` with the most snaps. Version 1 is used because it names roles; version 2 has codes.

**Grid:** changes by position, top fifth (`rank > 0.8`) or not on each rank, for gradeable and clean changes (both versions of clean). One absence counts once, even if it sits in two rows (for example "lineman" and "hurt in game").
