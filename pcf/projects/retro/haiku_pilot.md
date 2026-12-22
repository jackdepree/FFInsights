# The funnel pilot (W67)

**Status:** the scorer is built and reviewed (2026-12-22, [`funnel/README.md`](funnel/README.md)); the wide search is finished (62 ideas). Round two is finished too (32 more ideas, 2026-12-22). The Sonnet deep dive is finished and reviewed: two finalists are frozen. The comparison session and the final read are done: **both sides' ideas hold, and the comparison is a tie, which goes to the single session** ("The result" below). The CEO approved one try, and next week's targets and carries as the project (2026-12-22: "let's do targets and carries for the pilot"). After it, we decide whether to keep the method.

**The CEO's aim, 2026-12-22:** "we have a decent amount of breadth where we can test out, a lot of methodologies. We can test out different approaches to the data, different types of compression and expression ... we want cheap ways to test lots of different ways of approaching the problem, and then as they succeed under the low bar, we go deeper and deeper to see why it succeeded, does it actually succeed, and how can we make it even better and optimize it, and then we bring it to Opus after Sonnet does that".

## The question

Do many cheap Haiku sessions, then Sonnet, find more improvements that hold than one Sonnet session with the same tokens?

**The forecast to beat:** `player-opportunity`'s shipped next-game targets and carries (rung 2, Saturday form), for backs, receivers and tight ends.

## Seasons: what each stage may see

| Stage | Trains on | Scored on | How it's kept honest |
|---|---|---|---|
| Haiku | before each scored season | 2019-2020 | its data file ends at 2020 |
| Sonnet, going deeper | before each scored season | 2021-2022 | its data file ends at 2022 |
| Final read | before each scored season | 2023-2024 | read once, by Opus's session, with the method frozen |
| Never | | 2025 | the vault |

If the scorer's power check says the final read can't see a gain of about 0.5%, the split changes before any Haiku session starts.

## Eight directions: ways of approaching the problem, not feature lists

1. **Memory.** How should a player's past be weighed? Decay, sudden role changes, a season's phases, the last game against the long run.
2. **Compression.** Squeeze his whole usage history into a few numbers (principal components, factorization, a small autoencoder, clusters) and forecast from those.
3. **Lookalikes.** Find past player-weeks that looked like this one and see what happened next.
4. **The team as a pie.** Forecast the split, not the player: shares that add to one, ratios between teammates, team first.
5. **Another way to express the target.** Per snap, per drive, his rank on the team, square roots or logs, changes instead of levels, counts instead of averages.
6. **Different kinds of model.** Trees, kernels, splines, count models, several models averaged, a model of the shipped forecast's misses.
7. **The opponent and the game.** Who they play, pace, the expected script, by position.
8. **The room as a network.** Who gains when a teammate is limited or returns, how roles overlap, what a new arrival does.

A session may leave its direction once it's logged at least four tries in it.

## The funnel

1. **The scorer** is one locked script. A try is a function that returns a forecast (or extra columns) for each player-game. The scorer:
   - returns the gain over the shipped forecast, by season and position;
   - reruns the try on data cut off before a game and checks that game's forecast doesn't change, which catches any look ahead;
   - finds a planted true signal and rejects a planted fake, before anyone uses it.
2. **Haiku: wide.** Eight sessions, up to eight tries each, so up to 64 tries. **Low bar:** a gain above zero on 2019-2020 that beats most shuffled copies. Every try is logged in one shared file, failures too, so nobody repeats one.
3. **Sonnet: deep.** For each survivor, in this order:
   - **Does it really succeed?** Rescored on 2021-2022, with the bar raised for the number of tries.
   - **Why?** Take it apart piece by piece; put it beside the most obvious input; see which players and weeks carry it.
   - **Can it be better?** Tune and simplify it, and combine survivors, on seasons up to 2022 only.
4. **Opus** reviews at most five, freezes them, and has 2023-2024 read once. What holds goes to a build.
5. **Beside it:** one Sonnet session, told nothing about the funnel's results, with the same token budget, the same eight directions, the same scorer, seasons and final read.

## Settled after the scorer's review (strategy chat, 2026-12-22)

The review read the scoring code, re-ran the 18 tests (all pass) and re-scored the team-pie example (same numbers). The final read finds a 0.5% gain 96-98% of the time, so the seasons stay as they are.

1. **Haiku keeps the low bar,** as the CEO asked, although pure noise passes it 16% of the time (31 of 200). It only decides what gets a second look.
2. **A second gate comes before any Sonnet work:** every low-bar survivor is rescored on 2021-2022, and goes deeper only with an interval above zero and all 19 copies beaten. Pure noise passed that 0 of 200 times. It costs seconds a try. The noise columns barely moved a forecast, so a large, flexible try may pass by luck more often.
3. **The team pie is already found (I1079).** An untuned plumbing example scored it, so it isn't credited to either side. Both sides are told. A try in direction 4 counts only for what it adds beside the pie's two columns.
4. **By player, before Opus sees it:** Sonnet checks whether a few players carry the gain, since the interval resamples weeks only.
5. **Four sessions at a time, not eight.** Four scoring at once was measured (1.6 GB); eight wasn't, and a night build may be running.
6. **The file rules aren't a sandbox.** Sessions are told not to open the later stages' files, and every survivor's source is read before it's believed.

## First half of the wide search (2026-12-22)

Directions 1-4, 18 different tries (haiku-1's first two are one idea scored twice). Eight passed the low bar and were rescored on 2021-2022. Gain on targets and carries together, 90% interval:

| Try | 2019-2020 | 2021-2022 | Copies beaten | Second gate |
|---|---|---|---|---|
| **pie_active:** the team total re-split among teammates likely to play | +2.61% (1.87 to 3.38) | **+2.74% (1.92 to 3.61)** | 19 | **pass** |
| **pie_posmix:** split by position first, then by player | +0.98% (0.67 to 1.31) | **+1.35% (1.05 to 1.67)** | 19 | **pass** |
| **pie_goalline:** carries split by goal-line share | +0.44% (0.03 to 0.86) | **+1.23% (0.83 to 1.68)** | 19 | **pass** |
| pie_oppscale: totals scaled by the opponent | +0.27% | +0.84% (0.64 to 1.06) | 19 | no: the plain pie alone gives +0.85% |
| shrink_share (memory) | +0.25% | -0.06% (-0.21 to 0.07) | 2 | no; targets alone held (+0.21%, 0.10 to 0.31) |
| pca_pos (compression) | +0.18% | -0.04% (-0.18 to 0.11) | 7 | no |
| ae_bottleneck (compression) | +0.09% | +0.03% (-0.10 to 0.17) | 15 | no |
| km_profile (compression) | +0.08% | +0.04% (-0.03 to 0.11) | 16 | no |

- **Every pie includes the plain pie's columns** (+0.34%, then +0.85%), so what they add is less: about +1.9 points for pie_active on 2021-2022, +0.5 for pie_posmix, +0.4 for pie_goalline.
- **pie_active was checked for a leak:** its chance-to-play column is a Saturday forecast. Among questionable players it gives those who sat 59% and those who played 75%, so it doesn't know Sunday's list. The likely reason it works: the shipped forecast doesn't hand an absent teammate's work to the others. Sonnet checks that, and why it makes receivers' carries worse (-2.0%).
- **Lookalikes found nothing** on 2019-2020.
- **The sessions stopped early** (four to six tries, not eight). The brief now asks for eight; the first four sessions get a second turn after the other four.
- **A slip of ours:** the shared log showed the plain pie's 2021-2022 score while these four ran. Later-stage scores now go to a log of their own.

## Second half of the wide search (2026-12-22)

Directions 5-8, 31 different tries. Ten passed the low bar and were rescored on 2021-2022:

| Try | Both, 2019-2020 | Both, 2021-2022 | Copies beaten | Second gate |
|---|---|---|---|---|
| **per_snap:** use per snap, times forecast snaps | +0.10% | **+0.25% (0.07 to 0.45)** | 19 | **pass**, nearly all of it 2022 |
| **backfield_flow:** an absent back's carries go to the other backs | +0.11% | **+0.19% (0.03 to 0.36)** | 19 | **pass**, all of it 2021; the same idea as pie_active, smaller |
| **rank_share:** his rank on the team, through the share each rank got | +0.15% | **+0.10% (0.04 to 0.17)** | 19 | **pass**, targets only (+0.31%, 0.19 to 0.42) |
| spline_miss | +0.23% | +0.18% (-0.25 to 0.61) | 19 | no |
| median_count | +0.35% | +0.09% (-0.16 to 0.33) | 19 | no; targets alone +0.45% (0.27 to 0.62) |
| log_share | +0.36% | +0.05% (-0.16 to 0.26) | 19 | no; targets alone +0.29% (0.10 to 0.46) |
| hurdle_role | +0.26% | -0.01% (-0.13 to 0.13) | 11 | no; targets alone +0.22% (0.07 to 0.36) |
| sqrt_share | +0.35% | -0.01% (-0.20 to 0.20) | 9 | no; targets alone +0.31% (0.13 to 0.47) |
| carry_rank | +0.16% | -0.02% (-0.21 to 0.19) | 6 | no |
| change_damped | +0.43% | -0.18% (-0.58 to 0.20) | 0 | no |

- **Count so far:** 49 different tries, 18 through the low bar, six through the second gate.
- **Targets and carries behave differently.** Six ways of re-expressing his past use held on targets in both windows and none held on carries, where gains came only from who is available. Seen after the scores, so it's a lead for Sonnet, not a result.
- **The opponent and the game: 0 of 8.** Different kinds of model: 0 of 8 through the second gate, and whole-model replacements (forest, Poisson) lost badly.
- **A fault in our data, found because two of haiku-8's tries changed nothing.** `inactive` was false for every player before 2019 (the roster source doesn't mark it), and `hist` is empty for a newcomer, not 0. Neither was in the data dictionary; both are now. Five of haiku-8's tries leaned on one or the other (bump_when_out, snapback_return, top_role_split, xpos_regression, newcomer_takes), so **their scores don't count for or against the idea**, and haiku-8 redoes them. No other session used `inactive`.
- **Smaller gap:** `draft_number` is empty for 65% of rows in 2016, about 32% in other seasons.

## Unused tries (2026-12-22)

haiku-1, haiku-2 and haiku-4 used the tries they had left: ten more ideas (haiku-4 scored one of its ideas twice), 59 in all. Six passed the low bar and were rescored on 2021-2022:

| Try | Both, 2019-2020 | Both, 2021-2022 | Copies beaten | Second gate |
|---|---|---|---|---|
| **pie_recvback** | +3.10% | **+2.91% (2.03 to 3.78)** | 19 | **pass, but it is pie_active found again** (below) |
| **pie_sharp:** each receiver's share squared, so the top one takes more | +0.64% | **+1.16% (0.90 to 1.42)** | 19 | **pass**, about +0.3 beyond the plain pie |
| pie_redzone | +0.39% | +0.91% (0.71 to 1.14) | 19 | no: the plain pie alone gives +0.85% |
| role_lead | +0.17% | +0.07% (-0.11 to 0.25) | 18 | no |
| team_room_load | +0.05% | +0.05% (-0.15 to 0.26) | 16 | no |
| team_conc | +0.22% | -0.16% (-0.46 to 0.12) | 0 | no |

- **pie_recvback's story is wrong, and its gain is real.** It was described as "backs who catch passes get fewer carries". The code also re-splits carries by each back's chance to play. With the pass-catching part taken out, the gain hardly moves: +2.86% against +2.91% on 2021-2022, and +3.06% against +3.10% on 2019-2020. Beside pie_active, the simple split takes +2.74% to +2.98%.
- **So one mechanism explains the three largest carry gains** (pie_active, pie_recvback, backfield_flow): the shipped forecast doesn't re-split a team's carries among those likely to play. The simplest form is each back's recent carry share times his chance to play a snap, scaled to the team's forecast. Sonnet starts from that form, not from pie_active.
- **It still makes receivers' carries worse** (-3.0% on 2021-2022). Tight ends' gain is a handful of carries.
- **For the method:** a cheap session's explanation can't be trusted even when its score can. Taking a survivor apart comes before anything is built on its story.
- **Four ablations were scored on 2021-2022** (one also on 2019-2020), logged with the later stages.

## The wide search, closed (2026-12-22)

**62 ideas, 26 through the low bar, eight through the second gate, six of them different** (pie_active, pie_recvback and backfield_flow are one). The six: the carry split among those likely to play, pie_posmix, pie_goalline, pie_sharp, per_snap, rank_share.

The last turn:
- **share_twins** (haiku-3): passed the low bar (+0.37%), failed the second gate (-0.04%, -0.29 to 0.24; 2 of 19 copies). Targets alone held again (+0.31%, 0.15 to 0.46), carries didn't (-0.37%): the same split as six other re-expressions of his past use.
- **haiku-8's five redone tries, with our data gap fixed: none holds.** On 2019-2020, both together: bump_when_out -0.06%, snapback_return -0.08%, top_role_split -0.08%, newcomer_takes -0.28%, xpos_regression +0.02% (low bar passed; +0.01% on 2021-2022, -0.04 to 0.06, 18 of 19 copies). So learning each player's own bump when a teammate is out pays nothing, while simply re-splitting the total does.
- **Who scored the redos:** the strategy chat, logged as `review`. haiku-8 wrote the files and wouldn't pass its eight-try limit on this chat's word. The files were compared with the originals first: only the definition of absence and of a newcomer changed. They aren't committed on its branch.

## Round two (the CEO, 2026-12-22)

"study our biggest misses and then run a second round that builds on the 6 winners, then Sonnet. I think that's smart." Why: the largest gain came from fixing a specific gap in the shipped forecast, and the labs' searches seed each round with the last one's winners.

**1. Prepare (one Sonnet session)**
- **The winners' base:** one frozen try holding the six winners, the carry split in its simplest form (recent carry share times the chance to play a snap, scaled to the team). Its gain is reported on 2019-2020 and 2021-2022. A winner that adds nothing beside the others is named, not quietly dropped.
- **The scorer learns `--beside`:** a try is scored on what it adds to the winners' base, not to the shipped forecast. Same checks as before: tests, planted signal, planted fakes.
- **The misses study** ([`funnel/MISSES.md`](funnel/MISSES.md)): where the winners' base still loses. **2017-2020 only,** so 2021-2022 can still judge the ideas it leads to. For each kind of game (a teammate out, a return from injury, a new team, a rookie, a new quarterback, a lopsided score and so on): how much of all the error it holds, how much of that is plain luck no forecast could remove, and whether the miss leans one way. Ranked by what could be recovered. No fixes are tried.

**2. Search (Haiku, four at a time).** Directions come from the largest recoverable misses, one each, set by the strategy chat after reading the study.

**3. A stricter second gate.** 2021-2022 has now been read for 26 tries and four ablations, so a round-two idea needs a **98%** interval above zero beside the winners' base, and all 19 copies beaten.

**4. Then Sonnet goes deep, Opus reviews, and 2023-2024 is read once,** as planned.

**The comparison stays fair:** the single Sonnet session gets the whole funnel's tokens, round two and the misses study included.

### Step 1 is done (2026-12-22), reviewed by the strategy chat

- **The winners' base:** +3.60% (2.70 to 4.54) on 2019-2020 and +3.47% (2.43 to 4.56) on 2021-2022, targets and carries together. Two winners do the work: the carry split (+1.7% to +2.4% beside the rest) and the position mix (+0.3%). rank_share and per_snap add nothing beside the others, pie_goalline and pie_sharp 0.05 to 0.11 points. All six stay in the frozen file; the Sonnet stage prunes it.
- **`--beside` works:** 24 tests pass, planted signals are found at about their size, and the 98% gate passes 1 random column in 200. The strategy chat resubmitted the carry split beside the base: exactly 0, as it should be.
- **The misses** ([`funnel/MISSES.md`](funnel/MISSES.md)): **little is recoverable from any kind of game known before kickoff.** The best single group is worth 0.2% of one target's error. The large pieces are surprises: knowing the team's total would remove 17% of targets' error and 24% of carries', knowing his snaps 20% and 33%.
- **So round two doesn't chase single groups,** as first planned: fixing one completely gains 0.05% to 0.1%, and the final read can only see 0.15%. It goes at the two large surprises, and at misses that differ inside a group.

### Step 2, the four directions

| Session | Direction |
|---|---|
| r2-1 | **The team's total:** what known before kickoff says a team will throw or run more or less than forecast |
| r2-2 | **His snaps:** whose snap forecast is likely to be wrong, and which way |
| r2-3 | **Changed circumstances as one problem:** new team, first game back, a back out, a sharp drop in role, an old back. How fast should his past be forgotten? |
| r2-4 | **Free:** two winners combined in a new way, or something nobody has tried |

Shared brief: [`funnel/HAIKU2.md`](funnel/HAIKU2.md). **Claude's odds, before any score:** at least one idea passes the 98% gate: 35%. The best one adds +0.15% (80% -0.05% to +0.5%).

### Step 2 is done (2026-12-22): one large find, two smaller leads

**32 ideas, 14 through the low bar, four through the 98% gate on 2021-2022.** The strategy chat read the code of the strongest, then scored simple controls. Gains are on targets and carries together, beside the winners' base, with 98% intervals. All 19 copies are beaten unless said.

| Try | 2019-2020 | 2021-2022 | Beside the play discount, 2019-2020 | Beside it, 2021-2022 |
|---|---|---|---|---|
| **Control: the play discount** (shipped forecast times his chance of a snap) | **+0.99%** (0.53 to 1.45) | **+1.01%** (0.42 to 1.65) | | |
| roster_blend (r2-1) | +1.13% (90%: 0.76 to 1.50) | +1.22% (0.67 to 1.78) | +0.23% (-0.10 to 0.56) | +0.32% (-0.03 to 0.64) |
| room_budget (r2-2) | +0.46% (90%: 0.24 to 0.69) | +0.62% (0.18 to 1.08) | +0.02% (-0.08 to 0.12), 18 copies | -0.02% (-0.12 to 0.09), 9 copies |
| chg_room_kernel (r2-3) | +0.31% (90%: -0.08 to 0.75) | +0.72% (0.29 to 1.16) | +0.12% (-0.39 to 0.63) | **+0.51%** (0.13 to 0.91) |
| posmix_shrunk (r2-4) | +0.10% (90%: -0.05 to 0.24) | +0.20% (0.02 to 0.37) | +0.13% (-0.09 to 0.35) | **+0.26%** (0.07 to 0.47) |
| Four together (discount, budget, kernel, mix) | +1.22% (0.51 to 2.10) | +1.68% (1.00 to 2.45) | | |

- **The large find isn't the one its author described.** roster_blend was meant to improve the team's total. Written out, its column is half of [forecast x chance he plays] less a term the base mostly has. The plain product alone gets most of it. room_budget is the same thing by another road: without the chance to play it fades (+0.17% and +0.27%, both intervals across zero), and beside the discount it adds nothing.
- **So round two's lesson matches round one's: who is likely to play.** The base split the team's work by it but never lowered an uncertain player's own forecast.
- **Two leads, each clear on 2021-2022 only:** the room kernel (past games count more when the same teammates were there; carries +1.16%, targets nothing) and the steadier position mix (a team's mix pulled toward the league's; targets +0.52%).
- **snap_volatile_pull isn't about swings:** pulling everyone halfway does as well (+0.28% against +0.19%), and neither clears 2021-2022.
- **Nothing about the team's total worked:** its last miss, its pace, rest, the opponent's pace, the time of season.
- **Weak spots:** 2022 alone is +0.70% (-0.21 to 1.66) for the four together, against +2.54% in 2021. Receivers gain nothing; backs carry it. 2021-2022 has now been read about 70 times, counting reviews.

**Claude's odds, scored:** "one passes the gate" (35%) happened. The best adds +1.0%, far outside the range (-0.05% to +0.5%): too low, because the misses study was read as a ceiling. It looked for kinds of game that lean one way, and a chance to play isn't a kind of game.

**Survivors for Sonnet** (in [`funnel/round2/`](funnel/round2)): the play discount, the room kernel, the shrunk mix, and round one's six. Brief: [`funnel/SONNET.md`](funnel/SONNET.md). One session, not one per survivor: they overlap, and the question is what the smallest set is.

**The comparison session waits** until the deep dive ends, since its budget is the funnel's total. It starts from the branch as it was before any result, with its own log, so it can't see the funnel's ideas.

### Step 3 is done (2026-12-22): the deep dive, reviewed

Report: `funnel/deep/DEEP.md` on the branch `claude/funnel-deep-7d7a5d`. Review: [`funnel/finalists/review.py`](funnel/finalists/review.py), output beside it. **This corrects "step 2 is done" above.**

**1. The play discount was a repair, not football.** The scorer trains on 2016 onward, and the shipped forecast's columns are empty in 2016, so every winner built from them was fit on a season of zeros. The discount only patched that. With 2016 left out it adds -0.04% (-0.10 to 0.03) and +0.03% (-0.03 to 0.09). The strategy chat's control had missed this: it showed the simple version did the work, not why.

**2. The winners are real, and slightly better than reported.** Here the review disagrees with the session, which called most of the gain a repair that should shrink. With 2016 left out on both sides, so nothing needs repairing (98% intervals; both together):

| Columns | 2019-2020 | 2021-2022 |
|---|---|---|
| The six winners | +4.54% (3.27 to 5.87) | +4.70% (3.22 to 6.48) |
| **Carry pie + position-mix pie: two columns** | **+3.82%** (2.65 to 4.90) | **+4.13%** (2.95 to 5.56) |
| Those plus the carry split | +4.38% (3.02 to 5.70) | +4.41% (2.97 to 6.07) |

The shipped forecast itself loses nothing without 2016 (-0.13% and -0.02%, both ties), so the comparison is fair. All four seasons are positive (+3.3% to +4.9% for the two columns). Resampling players instead of weeks keeps it above 2.3%, and without the ten players who help most it is still +2.5% and +2.4%.

**3. What the two columns say, in football terms.** The shipped forecast doesn't make a team's players add up to the team. **Carry pie:** split the team's expected carries among those likely to play (carries +5.2% and +5.6%, nearly all backs). **Position-mix pie:** split its expected targets by how much it throws to each position (targets +1.0% and +0.5%).

**4. The carry split is unsettled.** Beside the two columns: +0.58% (0.19 to 1.07), then +0.29% (-0.09 to 0.67), and about ten backs carry it.

**5. The two leads fail.** Room kernel beside the three: +0.09% and +0.27%, gone without ten players. Shrunk mix: +0.05% and +0.11%, both ties.

**The finalists,** in [`funnel/finalists/`](funnel/finalists), frozen, read once on 2023-2024 by the locked scorer:

| | What it is | 2019-2020 | 2021-2022 |
|---|---|---|---|
| **1** | The two columns, plus the shipped forecast as its own column (which covers for 2016 inside the locked scorer) | +4.00% | +4.16% (2.95 to 5.60) |
| 2 | Finalist 1 plus the carry split | +4.62% | +4.42% (2.85 to 6.24) |

**Pass rules, before the read:** finalist 1 holds if its 98% interval is above zero and all 19 copies are beaten. Finalist 2 replaces it only if it adds beside finalist 1 by the same rule (a tie goes to the simpler). The version with 2016 left out is reported beside them. **Claude's odds:** finalist 1 holds 93%, +3.7% (80% +2.4% to +5.0%). Finalist 2 beats it: 20%.

**For the build:** never train on a season where an input is empty. Fit from 2017 and the shipped column isn't needed.

**What the funnel cost:** 94 Haiku ideas, about 33 million tokens (two of the 14 sessions estimated from the others, since their folders were shared). The misses study and the deep dive, 19 million on Sonnet. About **52 million in all**, nearly all of it re-reading its own context. The scorer's build isn't counted: both sides use it.

**The comparison session** starts from `claude/funnel-control-base`, cut from the commit before any result, with its own log. Its budget is the same 52 million tokens, up to 94 tries and two finalists. It's told both data gaps (empty 2016 columns, `inactive` before 2019) as plain facts, so the comparison is about finding ideas, not finding holes in our data.

### Step 4: the final test's rules, written before 2023-2024 was read (2026-12-22)

**The single session is done** (branch `claude/funnel-control-a94db0`, report `funnel/control/CONTROL_RESULTS.md`): 67 scored tries, 7.2 million tokens of its 52 million. A search of its transcript finds nothing from the funnel's work beyond the names of our sessions, and no read past 2022. The locked scorer reproduces its numbers.

| Its finalists | What it is | 2019-2020 | 2021-2022 |
|---|---|---|---|
| 1 | Carries slack: when the listed backs' usual shares fall short of the team's, the rest goes to the backs | +1.37% | +1.84% |
| 2 | That, plus who ranks first and second in the position room (targets and carries) | +2.37% | +2.54% |

**What is run, once each:** the locked scorer at 98% on funnel 1, funnel 2 beside funnel 1, single 1 and single 2; and [`funnel/finalists/head_to_head.py`](funnel/finalists/head_to_head.py), which compares them on the same games.

1. **Holds:** the 98% interval over the shipped forecast is above zero (both targets together) and all 19 copies are beaten.
2. **Which side found more:** funnel 1, its simpler finalist, against single 2, the single session's stronger one. The funnel wins if that 98% interval is above zero, the single session if it's below, and otherwise it's a tie, which goes to the single session (rule k). If resampling players instead of weeks includes zero, the result is reported as carried by few players.
3. **The method question is separate:** the funnel used about seven times the tokens, so the report gives gain per token beside the winner. If the funnel wins on gain and loses per token, that's what is said, not "the funnel is better".
4. **Do they add up?** Single 1 and single 2 beside funnel 1. On 2019-2022 neither added (slack -0.01%; single 2 +0.33% and +0.13%, both ties), so the default is funnel 1 alone.
5. The version with 2016 left out is reported beside each.

**Claude's odds:** single 1 holds 88%, single 2 holds 90%; funnel 1 beats single 2, 75%, +1.5% (80% +0.4% to +2.4%).

### The result (2026-12-22): 2023-2024, read once

Percent of the shipped forecast's squared error removed, targets and carries together, 98% intervals. Every row but the last beats all 19 copies. Output: [`funnel/finalists/h2h_final.txt`](funnel/finalists/h2h_final.txt).

| | 2023-2024 | Targets | Carries | Holds? |
|---|---|---|---|---|
| **Funnel 1:** carry pie + position-mix pie | **+2.56%** (1.58 to 3.57) | +0.67% | +3.51% | yes |
| **Single 2:** carries slack + room rank | **+1.99%** (1.15 to 2.76) | +0.71% | +2.18% | yes |
| Single 1: carries slack alone | +1.00% (0.37 to 1.71) | 0 | +1.38% | yes |
| I1079: the plain team pie, known to both | +0.65% (0.40 to 0.92) | +0.02% | +1.21% | yes |
| Funnel 2: the carry split, beside funnel 1 | -0.02% (-0.53 to 0.59) | 0 | -0.20% | no |

**1. The comparison is a tie.** Funnel 1 against single 2: **+0.58% (-0.00 to +1.19)**; resampling players, -0.44 to +1.53; without the ten players who help most, -0.16%. With 2016 left out it's +0.57% (0.01 to 1.18), but the rule was the locked scorer's. By rule 2 the tie goes to the single session.

**2. Per token it isn't close.** The funnel used 50 million tokens, the single session 7.2 million (6.9 times).

**In dollars** at official API prices, request by request ([`funnel/cost.py`](funnel/cost.py), prices read 2026-12-22; the CEO asked): **$9.38 against $1.99, 4.7 times.**

| | Tokens | API price |
|---|---|---|
| Haiku, round one (8 sessions; found both columns of funnel 1) | 22.4M | $2.54 |
| Haiku, round two (4 sessions; nothing survived) | 8.0M | $0.93 |
| Sonnet, misses study (fed round two) | 8.2M | $2.56 |
| Sonnet, deep dive (picked the two columns out) | 11.3M | $3.33 |
| **The funnel** | **49.8M** | **$9.38** |
| **The single session** | **7.2M** | **$1.99** |

Haiku costs five times more once a prompt passes 100,000 tokens, and most of its requests did. Kept shorter, all twelve sessions would have cost about $0.90. Not counted for either side: the scorer's build, and the strategy chat (Opus), which spent about $25 that day on this and everything else, more than both sides together.

**3. So by W67's terms ("if the funnel doesn't beat it, we drop it") the funnel isn't kept as our way of working.** What it did do: 94 ideas against 56, and the bigger gain in every one of the six seasons. It lost on cost, not on quality. One pilot is a small sample. The single session stopped at 14% of its budget, so this doesn't say what it would find with the rest.

**4. Both sides found the same football.** The shipped forecast sizes each player alone, so a room doesn't add up to its team. The funnel's carry pie already holds the single session's slack (-0.01% beside it, all three pairs of seasons).

**5. A lead, not a result:** single 2's rank columns beside funnel 1 add +0.53% (0.13 to 0.93) here, after ties on 2019-2020 (+0.33%, -0.17 to 0.85) and 2021-2022 (+0.13%, -0.34 to 0.62). The default was funnel 1 alone, so it stays, and the build tests the rank (I1091).

**The gain shrank,** from +4.0% and +4.2% to +2.6%: +1.8% in 2023 and +3.3% in 2024. Some of that is choosing the best of many ideas.

**How Claude's odds did:** funnel 1 holds (93%): yes, at the bottom of its range (+2.4% to +5.0%). Funnel 2 beats it (20%): no. Single 1 (88%) and single 2 (90%) hold: yes. Funnel 1 beats single 2 (75%): **no**, though the size, +0.58%, was in range. The funnel beats the single session (30%, before any run): no. I1079 (85%, +0.3% to +1.6% on carries): yes, +1.21%.

**The case against.** These are gains in targets and carries, not fantasy points, which nobody has tested. The funnel's side was reviewed by the strategy chat between steps and the single session wasn't, and the data gap it was told about cost the funnel tokens to find. 2023-2024 is now spent for this question; the 2025 vault is closed.

## How we judge it

- Gains that hold on 2023-2024, per million tokens: the funnel against the single session. Haiku and Sonnet tokens are reported apart and also by price.
- How many of Haiku's survivors were real, how many planted fakes got through, and how many tries broke a rule.
- How many different approaches were tried, funnel against single session, since breadth is the point.
- **Keep the method** only if it finds more that hold. A tie goes to the single session (rule k). One pilot is a small sample, so a close result settles little.

**Claude's odds, 2026-12-22, before any run:** 30% the funnel beats the single session; 50% that neither finds anything that holds.
