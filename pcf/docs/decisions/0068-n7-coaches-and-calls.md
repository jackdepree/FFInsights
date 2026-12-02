# 0068: night batch N7 (coaches and calls), its technical calls

**Date:** 2026-12-01 · **Decided by:** Claude (technical calls, listed for the CEO's veto at merge), inside the batch's home ([`projects/NIGHT_BATCHES.md`](../../projects/NIGHT_BATCHES.md), N7; run by a session the build chat started: "if usage is left, run night batches N4 and then N7") · **Projects:** schemes-v2, team-efficiency, the crude forecaster (discovery: nothing ships). Report: [`projects/retro/batches/N7.md`](../../projects/retro/batches/N7.md).

## Shared

1. **One script, not package code:** `projects/retro/batches/n7.py`. It reads play-by-play (`play.pbp`, regular season, 2006-2024), FTN (`play.ftn`, 2022-2024), the team-game schedule and pregame (head coach and starting QB), schemes-v2's `team_season.charted`, team-efficiency's pinned offense history (`ad4e5099`, stops at 2024) and the yardstick's team board. No package code changed. The vault (2025) is never read.
2. **Team-season traits** come from runs and passes:
   - pass rate over expected: nflverse's `pass_oe`;
   - shotgun and no-huddle rates;
   - EPA a play;
   - fourth-down go rate over expected: go (a run or pass on a fourth down that wasn't a kneel) less that season's go rate for the same distance (1, 2, 3-5, 6-10, 11+), field position (inside the 35, 35-50, 50-70, own 30 and back) and score (trailing by 9+, trailing by 1-8, tied or ahead).
   Each trait is centred by season before any r, because the league's shotgun and no-huddle rates moved all period.
3. **The head coach** of season t is the coach of the team's last regular-season game; the coach of t+1 is its opening coach. An interim coach who finished t and wasn't kept counts as a change. The main QB is the season's most frequent starter.
4. **Intervals:** an r or a gap in r has teams resampled (1,000 draws; both groups from the same draw for a gap). I71's board uses `score_input` (19 copies). I88 resamples weeks.

## The ideas

5. **I21:** pairs where the main QB stays. Each trait's season r for coach stayers against changers, and the drop. The movers design takes each head coach's stint at a team: his last season at the old team against his first at the new one.
6. **I251:** each run or pass gets the offense's season-average pass over expected and shotgun taken off. The mean per defense-game is the defense's part. A defense's last 8 games of t (by game number) are set against its first 8 of t+1, and pairs are kept where t+1 is 2010-2024. The idea is closed as killed: the row's own test asked for the stayers' carry to be near 0, and it is clear of 0. The coach-stays carry is logged as F386.
7. **I71:** schemes-v2's five `def_*_oe` columns. The board input is the opponent defense's previous-season values (the charted table is known after the season), joined by game and filled with 0 (the league's usual) where missing (11% of rows, mostly expansion of coverage in 2016-2017). It's scored beside the `schemes` group, the board's schemes-v2 traits.
8. **I88:**
   - The inputs are weeks 1-4 pass rate over expected and fourth-down go rate over expected (games 1-4 by game number), centred by season, each less the head coach's habit: the mean of his earlier team-seasons as an opening coach, any team; 0 where he has none.
   - The target is team-efficiency's offense miss (next 3) on the team's 5th game.
   - A two-slope least-squares fit with no intercept, walk-forward from 2016, is scored 2017-2024.
9. **I93:**
   - (1) A logistic propensity for play action on pass attempts (sacks excluded), from distance (capped at 20), field position, score (capped at ±21), shotgun, down and quarter dummies, and the offense's season play-action rate. Probabilities are clipped to 0.02-0.98. Inverse-propensity-weighted differences in air yards and completion are set against the plain ones, weeks resampled.
   - (2) The same model without the team's rate, giving play action over expected per team-season, season r over 2022→2023 and 2023→2024.
   - I93 graduates in part (the trait) and the reweighting is killed.
10. **No new ideas.** The consistent but unpaid measures (I71's five calls, I93's play action over expected, I21's fourth-down go rate over expected) join N10's list under I141, which scores every real-but-unpaid measure on every board. They also go in CONSISTENCY.md. The report asks the CEO whether `game-script` takes the fourth-down rate.

## The CEO's answers (2026-12-01)

Relayed by the build chat, quoted as given. The full text is in [N7.md](../../projects/retro/batches/N7.md#the-ceos-answers-2026-12-01).

- Coordinators: "Yes, I definitely think that if we can get the data for the coordinators each year, then we should get it. If it's free and if you can get it, and we have it for like every week or every year, as far back as we go, like that would be great."
- Vetoes: "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me. And then after everything, after all the projects, we can push to GitHub." Calls 1-10 stand.

## Calls added: the coordinator table and I251's re-run (2026-12-01)

11. **The source is Wikipedia's team-season pages** (`pcf.data.sources.wikipedia_staff`), the only free source found that names coordinators by team and season back to 2006. Pro Football Reference has them, but it's on DATA_SOURCES' "deliberately not used" list (it blocks scrapers). Only the plain `/wiki/` article pages are read, since Wikipedia's robots.txt disallows `/w/` and `/api/` for automated clients. One request at a time, a 1.5 s pause, gzip, a generic client name. Only the infobox and the staff lines are kept.
12. **What the table holds:** the infobox's head coach and coordinator rows (which can list a mid-season change), else the final staff box (`{{NFL final staff}}`). The opening holder is the first name listed. A change is flagged when two names or a note ("fired", "interim", ...) appear. The table is retrospective (DATA_SOURCES.md has its known-at rule). 608 team-seasons; the DC is named for 516, the OC for 517. A parser test runs on three saved fragments (`tests/fixtures/wikipedia_staff/`).
13. **I251's coordinator pairs:** the DC at season t's end (the staff box's last name, else the infobox's) against t+1's opening DC. Names match after dropping notes, periods, suffixes and middle names. A pair without both DCs drops (139 of 576).
14. **I251 stays killed as worded.** The DC carry is finding F391, and I385 (a new DC resets the faced pass-rate tendency) is homed in `game-script`'s build.

## Calls added: the fill from coaches' pages (2026-12-01)

The CEO, 2026-12-01: "yes fill in the missing pieces from Wikipedia."

15. **The fill reads each linked coach's own page.** The candidates are every person linked from a season page's head coach or coordinator rows and staff lines (528). Only the infobox is kept. A career line counts when its team is an NFL team's name that season and its role says "offensive coordinator" or "defensive coordinator" (not "assistant" or "associate"). A team-season whose season page names a coordinator keeps it; the coach pages only fill blanks (`oc_src`, `dc_src`). Two stints in one season list both, earlier start first, and count as a change. Checked where both sources name someone: 99% agree.
16. **I251's split is re-run on the filled table**, unchanged otherwise. F391 is updated, not replaced: its first-run numbers stay in its row and in N7.md.
17. **The CEO's game-script answer is idea I400** (play-calling tendencies within down bins, as coach and coordinator inputs), homed in `game-script`'s build with I385.
