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
