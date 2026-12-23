# Lap 2: what we learned

**Next game's receiving yards, 2026-12-23. The one solid gain was already ours, so there is no exam and 2026 stays sealed.** The search's log: `SEARCH.md` on branch `claude/loop-lap2-search-b0411d` (9626c00a), unmerged. Opus's own checks: [`recheck/`](recheck/).

## The forecast
- **36 of 40 tries, 5 of 5 gate runs, 2 gate passes.** Five passed the search; luck alone would give about three.
- **u04, early-drafted young players: +0.27% at the gate** (+0.14 to +0.41), 19 of 19 copies, both seasons. Opus reproduced it. On the search seasons, all of it is **rookies**: the pick on rookies alone gives +0.20%, on second-year men +0.01%, and being young without the pick -0.03%. We run about 6 yards a game low on rookies taken in the first 64 picks (864 player-games), and gain most in weeks 1-4.
- **It isn't new.** The rookies' draft-capital lift graduated on 2026-12-06 (I342, F493) and is built in N27's forecast half (`claude/n27-forecasts-ff0153`), whose merge the CEO approved on 2026-12-23 ("Yes we can merge batch n27"). The scorer's opponent is the shipped forecast without it. The card should have listed it as known: Opus's miss.
- **Not independent proof either:** F493 came from the same 2019-2024 seasons. What's new is that the lift shows in yards, not only in targets and carries. On 2017-2018, N27 found a tie. The lap didn't test the pick beside N27's forecast.
- **u07, limited or missed practice: +0.04%** (-0.02 to +0.11). It met the card's rule, but its interval includes zero, and by the charter a tie goes to the simpler side. Not carried forward.
- **Against the line:** neither adds anything. The check sees only effects of about 2 yards.

**Claude's odds:** at least one gate pass (60%): happened. Best gate gain +0.12% (80% +0.02% to +0.4%): inside. One of the CEO's six passes (20%): no. Anything adds to the line (7%): no. Something holds in 2026 (25%): not tested.

## The CEO's beliefs
None improved the forecast. Whether the football is true is a separate question (2016-2022).

| Hunch | Verdict (closed 2026-12-23, W39) | Why |
|---|---|---|
| H298: avoiding sacks feeds the receivers | **Held. Real; doesn't pay** | Each point of sack rate avoided last season goes with +0.7 completions per 100 dropbacks (+0.3 to +1.1) and +0.07 targets a drive, accuracy held. **More throws, not better ones:** completions per target don't move (+0.03 points, -0.2 to +0.3). Brady was among the fewest sacked in 6 of 7 seasons. Our volume forecast already holds it |
| H299: open through role, scheme and QB | **Unclear; doesn't pay** | 65 receivers who moved: openness is largely their own (+0.43, +0.27 to +0.59). The new team's share, +0.29 (-0.05 to +0.58), can't be told from zero |
| H300: open and not thrown to | **Unclear, we can't see it; doesn't pay** | A gap between separation and targets repeats (+0.62), but separation is measured only on throws he got. Four of the five names could be measured, and only Waddle ranks above the middle, so the stand-in probably isn't what the CEO sees. Openness didn't bring more targets the next season (+0.01, -0.06 to +0.08) |
| H301: defenders up close, deep and huge | **Unclear, half; doesn't pay** | Closer by a yard: throws 0.28 yards deeper (+0.23 to +0.33). A 40+ yard catch: +0.4 points (-0.0 to +0.9), not clear. **On our reading,** defenders lined up close; asked twice, not answered; reopens if the CEO meant short routes |
| H302: yards from separation, and the gap | **Failed** | No less error (-0.02%, -0.05 to +0.01). The split does say something past yards don't (+0.28 a yard, +0.16 to +0.41), but the expected figure is mostly his target count |
| H303: good play wins the snaps back | **Failed, weak test** | 506 cases, injuries out: over the rest of the season those who kept it up won back no more (-0.05 of the drop, -0.15 to +0.05). Both groups win back about 30% |
| H297: fit makes a QB special | **Stays open** | Only its forecast half was tried (no gain), and Purdy can't be in it: one coach. Whether fit is real is still untested |

**Soft spots in zone (I1107, from the CEO's words on Kelce): real, doesn't pay.** The search's test could have passed on being good at everything. Opus's harder one, yards against zone minus yards against man, still repeats: +0.23 (+0.10 to +0.35; 174 pairs; beats 99.5% of shuffles). Whether it moves with him is unclear (31 movers). **Kelce himself isn't a zone specialist:** he ranked from the 83rd to the 100th percentile of tight ends against both.

## Claude's ideas
- **Killed:** I1100-I1106. None passed. I1100 beat all 19 copies the wrong way: a snap jump without targets meant slightly fewer yards. I1104's receptions half was never tested, and at 25% it isn't worth a home.
- **I1107:** killed for the forecast; its football half held.
- **I1098** stays open for its night batch. The try here was on next game; its home is the season projection.

## Closed for the next card
Rest edge, division games, age, depth chart order, team total and spread, starter's rating and aggressiveness, yards after catch over expected, special teams, air yards, vacated and returning targets, what a defense allows the position, target-rate jumps, new team, first game back. Each had one plain try on receiving yards.

## What this says
After F347, small receiving inputs are close to used up: two dozen sensible ones added nothing we can see. **Known gains waiting to ship are worth more than another search here.**
