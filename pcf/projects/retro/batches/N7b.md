# Night batch N7b: coaches and calls, second night

**Run 2026-12-02** in a session started by the build chat, after game-replay's build, from [`NIGHT_BATCHES.md`](../../NIGHT_BATCHES.md) and the rows in [`HUNCHES.md`](../../HUNCHES.md) and [`IDEAS.md`](../../IDEAS.md). Branch `claude/batch-n7b`. Discovery only. The 2025 vault stays closed: every read stops at 2024. The CEO's hunches get proposed verdicts only; the CEO closes them.

**Data:** play-by-play 2006-2024 (calls, EPA, the score and clock, shotgun, air yards, kneels); participation's pass rushers and pressure flag (2016-2024, the retrospective view: only for I262's blitz pressure, a descriptive measure); the game table (head coaches, closing lines, scores); the coordinator table (`interim/coordinators/coordinators.parquet`, `pcf.data.sources.wikipedia_staff`, decision 0068: the season's opening OC and DC); game-replay's coach habit (`ladder.coach_shift`, walk-forward by kickoff).

## The measure (H163-H165, I266)

**A call's risk** is the league's spread of outcomes for that call in that situation: the sd of EPA, fit on the other seasons (leave one season out), in cells of call × down × distance band (1-3, 4-7, 8+) × field zone (own 1-20, 21-80, the red zone).
- **The calls:** a designed run; a kneel; a pass by its air yards (behind the line, 0-9, 10-19, 20+); a dropback with no air yards (a sack, a scramble, a spike-free throwaway); each × shotgun or under centre.
- The mean (expected points) and the spread are kept apart, so "safe" doesn't mean "bad".
- **A team-game's risk in a state** is the mean risk of its calls in that state. **Over the league's** is that less the league's mean risk in the same score bin × half.
- **Win chance expected** is refit out of sample (leave one season out; nflverse's is in-sample before 2020): a logistic on the score margin, the time left, the closing spread and their products, at the moment the state starts.

## The odds (written 2026-12-02, before any result)

The rows' own odds stand (the CEO's confidence; Claude's for the claim as worded, its size and side bets). Where this batch's form is new, its odds are added here.

| # | This batch's form | Odds | Size |
|---|---|---|---|
| **H163** (the CEO 90%) | Second half: teams leading by 9+ against trailing by 9+, the mean risk of their calls; games resampled | Row: Claude 92% | Row: about 20% less spread when leading (80% 10% to 35%). Side: the first half shows it too, smaller: 60% |
| **H164** (the CEO 60%) | Team-games leading at the half: their second-half risk over the league's (while leading) in thirds; win less expected win chance at the half (refit), safest third against riskiest; the inverse for teams trailing at the half | Row: Claude 30% as worded; the inverse 45% | Row: +1 point of win chance (80% −3 to +4); the inverse about +1.5 |
| **I266** (H164's plain twin) | Every team-game: its whole-game risk over the league's in the same score bin and half, in thirds; win less the pregame expected win chance (the spread, refit) | Row: 25% the safest third wins clearly more | Row: +0.5 points (80% −2 to +2) |
| **H165** (the CEO 80%) | The tilt (a team-season's risk over the league's when leading by 9+ less when trailing by 9+, second half) season to season: same head coach and team; head coaches who move; offensive coordinators who stay, who move, and after a change | Row (moved at retro 7): Claude 50% as worded, 65% same head coach alone | Row: r about 0.2 same head coach (80% 0.0 to 0.4); movers about 0.15 (80% −0.1 to +0.4). New: the OC's stay carries more of it than the head coach's, 40% |
| **I265** | Both coaches' fourth-down habit (game-replay's walk-forward measure) beside the closing total on next game's total; and beside the closing spread on the absolute margin; walk-forward lines, 2009-2024, weeks resampled | Row: 20% it adds to the total | Row: +0.1% (80% −0.1% to +0.4%). Prior from game-replay's F404 (the habit didn't move the replay's cone): lower, 15% |
| **I262** | DCs who moved, 2016-2024: their new team's blitz pressure rate (pressure on 5+ rushers, over the league's season rate) against their old team's, beside the new team's previous season; one fit, pairs resampled | Row (moved at retro 7): 45% it follows the coordinator more than the team | Row: a third of the way toward his old team's (80% none to two thirds) |
| **I385** | A defense's faced pass rate over expected (the defense's part, N7's I251 form) in weeks 1-8 of t+1 from its last 8 of t: pulled to the league when the DC changed, against the plain carry; squared error, teams resampled | Row: 35% it clears | Row: +0.3% (80% −0.3% to +1.0%); 70% every row not worse |
| **I400** (repeat parts) | Five tendencies (pass rate over expected, shotgun, no-huddle, deep-pass share, fourth-down go over expected) season to season, within down bins (early downs, third down) against pooled; and the stayers-changers drop by bin (head coach, and OC) | Row: 55% the down-binned measures repeat at least as well as pooled for 3+ of 5; 60% early downs carry more of the play caller than third down | — |

**Pass rules (before any result):**
- An r, a ratio or a gap **clears** if its 90% interval (games, pairs or teams resampled, 1,000 draws) sits above 0 (H163: above 0% less spread).
- A forecast input uses `score_input`'s rule where it is on a board; otherwise its gain's 90% interval (weeks resampled) sits above 0; a tie goes to the plain input (rule k).
- Gains per season are saved for every forecast input (W13); the forecast inputs are also scored on the earlier seasons where the walk allows (W14).

**What we expect (W16):** the calls' risk tracks the score almost surely (H163); whether playing safe wins more is the hard, causal part and likely a tie (H164, I266); the tilt repeats with the head coach a little and follows the OC at least as much (H165, after F385 and F391); the habit and the total, the DC movers and the DC reset are long shots on thin samples. About 2 of 7 clear.
