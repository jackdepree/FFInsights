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

## The results (2026-12-02, after game-replay's build)

| Bet | Odds (written above) | Result | Matched? | Proposed / closed as |
|---|---|---|---|---|
| **H163** a call's risk by the score | Claude 92%; about 20% less spread when leading (80% 10% to 35%); first half too, smaller, 60% | Second half, leading by 9+ against trailing by 9+: **13.2% less spread when leading** (1.18 against 1.36 points of EPA sd; 90% 12.9% to 13.5%), between 11.4% and 15.0% in every season 2006-2024. The call choice gives most of it: with the situation mix taken out (risk over the cell), +0.158 of the +0.179 gap remains. Kneels out: 11.7%. Mostly runs: 55% of leading teams' calls against 25% of trailing teams'. First half: 2.4% (1.9% to 2.8%) | Yes; size inside the range, below the middle; first half yes | **Proposed: held** (real yes; pays not tested, no forecast here) |
| **H164** playing safe when winning wins more | Claude 30% as worded; +1 point of win chance (80% −3 to +4); the inverse 45%, +1.5 | **As written** (the second half's own calls): leading at the half, the safest third beats its expected win chance by **13.5 points** more than the riskiest third (+11.5 to +15.7). **But the inverse goes the same way:** trailing at the half, the riskiest third wins 14.3 points less than the safest (−16.4 to −12.1). Both say one thing: teams that stay ahead run, and teams that stay behind throw, so the second half's calls follow its result. **The habit form** (each team's risk from its previous 16 games, which can't see this game) gives ties: −0.7 points (−2.9 to +1.3) leading at the half, −0.3 leading by 9+, and +0.5 (−1.7 to +2.9) on the inverse | As written, it cleared far above the range, read as the game's course. The habit form landed inside the range, a tie. The claim as worded: no | **Proposed: failed** (real: not shown, since the only link is the game's course; pays no) |
| **I266** H164's plain twin | 25%; +0.5 points (80% −2 to +2) | As written: +13.6 (+11.7 to +15.6), the same game's-course artefact (+14.7 against the half's expected). Habit form: +0.3 (−1.7 to +2.1) | Yes (it failed); the habit form inside the range | **Killed** |
| **H165** the tilt follows the coach | Claude 50% as worded, 65% same head coach alone; r about 0.2 (80% 0.0 to 0.4); movers 0.15; the OC more than the head coach 40% | 561 team-seasons. The tilt is small (sd 0.07 points, against the league's 0.18 gap) and barely repeats: all pairs r +0.05 (−0.03 to +0.13). **Head coach kept +0.08 (−0.01 to +0.16)**, changed −0.10 (−0.25 to +0.06), gap +0.18 (+0.01 to +0.34). OC kept +0.06, changed +0.01, gap +0.05 (−0.12 to +0.23). OC movers +0.01 (36); head coach movers 6, too few. Within a season (odd against even weeks): +0.12 (+0.02 to +0.21) | As worded no; same head coach **no** (65%, a tie); the OC no (40%, right); sizes inside the ranges | **Proposed: failed** (real: partly, a small part follows the head coach within his stint; pays not tested) |
| **I265** the habit and the total | 20% (15% after F404); +0.1% (80% −0.1% to +0.4%) | Total, 2016-2024: −0.19% (−0.43% to +0.06%); 2010-2015: +0.10% (−0.25% to +0.45%). Absolute margin: −0.02% and −0.06%, ties. r of the habit with the total's miss of the closing total: +0.016 (4,671 games) | Yes (it failed); size just below the range | **Killed** |
| **I262** blitz pressure follows the DC | 45%; a third of the way to his old team's (80% none to two thirds) | 20 DC movers with both rates. The new team's rate on his old team's: −0.08 (−0.30 to +0.24); on the new team's own last season: +0.27 (−0.00 to +0.65). Every team's own carry: r +0.20 (+0.11 to +0.29), 256 pairs | Yes (it failed); size below the range | **Killed** |
| **I385** a new DC resets the faced pass rate | 35%; +0.3% (80% −0.3% to +1.0%); 70% every row not worse | 508 pairs (184 with a new DC): +0.21% (−1.06% to +1.62%), a tie; the new-DC rows +0.70%, the kept rows −0.10%. By season, from −14.7% (2009) to +9.3% (2013) | Yes (it failed); size inside; **every row not worse: no** | **Killed** (rule k: the plain carry) |
| **I400**'s repeat parts | 55% the down bins repeat at least as well as pooled for 3+ of 5; 60% early downs carry more of the play caller than third down | Season-to-season r (pooled / early downs / third down): pass rate over expected 0.46 / 0.45 / 0.51; shotgun 0.61 / 0.62 / 0.60; no-huddle 0.53 / 0.53 / 0.50; deep share 0.32 / 0.30 / 0.28; fourth-down go 0.34 / 0.26 (1-2 yards) / 0.25 (longer). 3 of 5 at least as well, each by 0.05 or less. The head coach's stayers-less-changers drop is larger on early downs for shotgun (0.53 against 0.43) and the deep share (0.27 against 0.16), and smaller for pass rate (0.39 against 0.48) and no-huddle (0.50 against 0.54) | 3 of 5 yes, by ties; early downs 2 of 4, **no** | Repeat parts closed: binning doesn't repeat better than pooling. The forecast part stays with `play-caller` |

The script is `n7b.py` (one file, about 4 minutes); its output is in `n7b.txt`, with per-season and per-form numbers in `n7b_seasons.csv`.

**One form was added after the first results:** the habit form of H164 and I266. The inverse came out with the same sign as H164, which shows the written form can't separate the calls from the game's course. The habit form runs last, so every number before it is the first run's.

## The ones that went against their odds or the frame (W16)

**The frame said about 2 of 7 would clear: H163 near certain, H164 and I266 likely ties, H165 holding a little with the head coach.**
- One cleared cleanly: H163.
- H164 and I266 cleared as written, but only through the game's course, and tied in the habit form.
- H165 was weaker than expected.

### H164: the second half's calls follow its result

**The pre-registered form** compares the safest and riskiest thirds of teams leading at the half, by their second-half calls. It gives +13.5 points of win chance. The mirror test gives −14.3 for risky trailing teams. Both have one cause: a team that keeps its lead runs out the clock (safe calls), and a team that loses it throws (risky calls). The calls are the result's echo, not its cause.

**The fix** measures each team's habit before the game: its risk over the league's in its previous 16 games. That habit carries into the game only weakly (r +0.11), and it moves nothing: −0.7 points (−2.9 to +1.3). A strong team effect would have shown even through that weak carry, so the claim fails on this data.

Only a cleaner causal test could say more: the same situation with different calls, as fourth-down research does. It isn't proposed here.

### H165: the tilt is mostly the situation's

Every team plays safer when leading and riskier when trailing, by about the same amount.
- **A team's own tilt is small** (sd 0.07 points of EPA sd) beside the league's 0.18 gap.
- **It barely repeats:** r +0.05 season to season, +0.12 within a season.
- **The one clear piece is the head coach.** His teams keep their tilt better than teams that changed coaches (a gap of +0.18). But the kept-coach r itself (+0.08) ties zero, so the head coach owns a small part, if any.
- **The OC owns none that shows:** OC kept +0.06; 36 OC movers +0.01.

### The ones that matched, one line each

- **H163** (92%): 13.2% less spread when leading by 9+ in the second half, every season; the call choice, not the situation, carries it.
- **I265** (20%): the coaches' fourth-down habit adds nothing to the closing total (−0.19%) or the margin (−0.02%), as F404 suggested.
- **I262** (45%): blitz pressure stays with the team (r +0.20), not with the moving DC (−0.08), on 20 movers.
- **I385** (35%): resetting the carry for a new DC ties the plain carry (+0.21%), noisy by season.
- **I400's repeat parts** (55%, by ties): down-binned tendencies repeat like pooled ones.

## The frame, scored

- **About 2 of 7 clear:** 1 of 7 (H163) on its own terms. H164 and I266 cleared as written, but are read as the game's course.
- **Claude's odds:** the favoured side came true on 10 of 13 bets. Missed: H165's same head coach alone (65%), I385's every row not worse (70%), and I400's early downs carrying more (60%).
- **Sizes inside the 80% range:** H163, H165 (r), I385, and the habit forms of H164 and I266.
- **Sizes outside it:** H164 and I266's written forms (far above), I265 and I262 (below).

## Earlier seasons (W14) and gains per season (W13)

- **I265:** the earlier window (2010-2015) ties too, +0.10% (−0.25% to +0.45%).
  - By season, the total runs from −0.74% (2018) to +0.37% (2012, 2014).
  - The margin runs from −0.59% (2015) to +0.50% (2022).
- **I385:** leave one season out, over 2007-2024. 11 of 18 seasons are above 0.
  - The worst seasons are when the coordinator table is thinnest: −14.7% (2009) and −7.2% (2011).
  - The best: +9.3% (2013) and +6.3% (2024).
- **H164 and I266's habit forms:** for leading teams, by season, from −15.2 (2007) to +8.0 points (2020), with no run of seasons.
- **H163:** 11.4% to 15.0% less spread when leading, every season.
- **H165, I262, I400:** repeat measures, pooled over every pair.

## The case against

- **H163's risk is the league's spread, not the team's.** A run is "safe" because runs vary less over the league in that down, distance and field zone. A team that runs well or badly is scored the same. That is the claim as worded (the call's risk). It also means the 13% is about the call mix, mostly the run share.
- **H164's habit form is a weak instrument.** The previous-16 habit predicts this game's risk at only r +0.11, so a real effect of safe calls could hide behind it. The written form can't help, since it reads the result back. The honest verdict is "not shown", which the scoreboard counts as failed.
- **H165's head coach gap (+0.18) clears by a hair** (low end +0.01), on only 88 changed pairs. The tilt also needs 20 plays in each state, so it drops seasons in which a team rarely leads or trails by 9+.
- **I262 has 20 movers,** so a real third-of-the-way effect would be hard to see. The point estimate is below zero, though.

## Technical calls (for the CEO's veto)

All are in [decision 0070](../../../docs/decisions/0070-n7b-coaches-and-calls-second-night.md). The ones most worth a look:
1. **A call's risk** is the league's sd of EPA for that call in its down × distance × field cell, fit on the other seasons. The calls: a run, a kneel, a pass by air yards (four bands), a dropback with no air yards, each × shotgun.
2. **H164's habit form was added after the first results,** and is labelled so. It decides the proposed verdict.
3. **Expected win chance is refit** leave one season out: a logistic on the halftime margin, the spread and their product. It doesn't use nflverse's in-sample `wp`.
4. **Matching coaches:** a head coach's tilt uses his last game's coach for season t and the opening coach for t+1 (N7's rule). The OC is matched by name from the coordinator table, as N7's DC was.

## Questions for the CEO

1. **H163 held:** leading teams' calls have 13% less spread, in every season, mostly from running more. Close it as held?
2. **H164: the only link between safe calls and winning was the game's course.** Teams that stay ahead run and teams that stay behind throw, so both directions came out "safe wins". A team's safe habit going in moved nothing.
   - Close it as failed, or keep it open for a cleaner causal test?
   - That test would compare the same situation with different calls, as fourth-down research does. It would be a session of its own.
3. **H165: the score tilt barely repeats** (r +0.05). A head coach's teams keep it a little better than a new coach's (+0.18), and the OC shows nothing. Close it as failed, or as unclear given that one gap?

## Files

- `n7b.py` → `n7b.txt`, `n7b_seasons.csv` (H163, H164, I266, H165, I265, I262, I385, I400's repeat parts)
- `n7b_spot.py` → `n7b_spot.txt`, `n7b_spot_seasons.csv` (the CEO's spot-check of H164, below)

## The CEO's spot-checks (2026-12-02)

The CEO picked H164's mirror test and the added habit form ("Both", with game-replay's B8). **Every check here was run after the result.** Win chance is in points; "safest less riskiest" is the safest third's win less expected, minus the riskiest third's; 90% intervals resample games.

**1. Is the mirror symmetric by construction?** Partly by design: the leading and trailing samples are the two sides of the same games, and one side's win is the other's loss. But each side's risk comes from its own calls, so the mirror isn't forced. To be sure, each game kept one side only (picked at random, seeded), so the two samples share no game:

| Form | Leading at the half (safest less riskiest) | Trailing at the half (riskiest less safest) |
|---|---|---|
| In-game, every team-game (the report) | +13.5 (+11.5 to +15.7) | −14.3 (−16.4 to −12.1) |
| In-game, one side per game | +14.4 (+11.2 to +17.4), 2,059 | −15.0 (−18.4 to −11.7), 2,229 |
| Habit (16 games), one side per game | −1.1 (−4.5 to +2.0), 2,227 | +2.1 (−1.2 to +5.3), 2,235 |

The mirror holds on separate games, so it isn't the shared games. "Games where only one side's risk is measured" isn't a usable sample: both sides are measured in 4,073 of the 4,089 games with a leader measured, leaving 16 games with only the leader and 382 with only the trailer.

**2. Does the habit's tie hold with 8 and 32 games?** Yes:

| Habit window | Leading at the half | Trailing at the half | r with this game's risk while leading |
|---|---|---|---|
| 8 games | −0.3 (−2.7 to +1.9) | −0.6 (−2.9 to +1.7) | +0.07 |
| 16 games (the report) | −0.7 (−3.0 to +1.4) | +0.5 (−1.7 to +2.7) | +0.11 |
| 32 games | −0.6 (−2.8 to +1.6) | +0.1 (−2.2 to +2.4) | +0.12 |

**3. Does it hold in close games** (within 8 points at the start of the fourth quarter, 4,860 team-games)? Here the expected win chance is refit at the start of the fourth.
- **The fourth quarter's own calls** show the game's course even more strongly: leading +22.6 (+19.0 to +26.1), trailing −15.3 (−19.3 to −11.7).
- **The 16-game habit ties:** leading +2.6 (−1.3 to +6.8), trailing +0.1 (−3.7 to +3.7).

**The answer:** the reading stands, and **the proposed verdict doesn't change: H164 failed** (real: not shown; pays: no). I266 stays killed.
- In every cut, the in-game calls point to "safe wins" from both sides, which is the game's course.
- In every cut, a team's habit going in ties.
- The close-game habit (+2.6) is the largest point estimate, on the H164 side. It is still a tie, on 2,079 team-games.

**The CEO closed the three hunches as proposed** (2026-12-02: "As proposed"), after the spot-check above: H163 held; H164 and H165 failed. `HUNCHES.md`'s tally: held 73, failed 67, unclear 17, open 5.
