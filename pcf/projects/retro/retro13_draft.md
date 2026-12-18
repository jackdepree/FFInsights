# Retro 13: the counting steps (draft for the strategy chat)

Written 2026-12-17/18 by a Sonnet side session. It covers steps 1, 2, 3 (the list) and 5 of "The retro". Steps 4, 6-10 (patterns, dreams, pitches, new ideas, findings update, how we're working) are left to the strategy chat. Nothing in `IDEAS.md`, `HUNCHES.md` or `FINDINGS.md` was edited: every closure, re-home and finding mark below is a proposal. New ids used: none (I896-I899 and F883 on are free).

**The window:** everything since retro 12 (the CEO's answers, `0f191d2`, 2026-12-13 18:36). Builds finished: `war`, `expectation-audit` (validating). Batches run: D12 (2026-12-15), D11 (2026-12-17). Explorations (scored, but not counted toward the retro): `known-truths` (parked 2026-12-15) and `play-caller` (branch `pcf/play-caller`, unmerged; its rows were read with `git show`). Scripts and their committed output: `explore/retro13_calibration.py/.txt`, `retro13_costs.py/.txt`, `retro13_rehearsal.py/.txt` and `retro13_rehearsal_voe.txt`.

## 1. The backlog, sorted

**61 open ideas**: 57 in `IDEAS.md` Open on `main`, plus play-caller's four open ones (I892-I895; its I891 is already killed on the branch). Retro 12 started at 53. Every one is listed below, by home, with a cost (**quick**: under an hour; **session**; **expensive**: heavy compute or new data) and its data.

| Home | Ideas | Data | Cost |
|---|---|---|---|
| Night batch EA1 (unrun) | I879, I880, I881 | expectation-audit's own xYAC and pass-chance columns; stabilization's pass-rate rung; QB dropback success over expected (F854) | I881 a session; I879 and I880 quick but small (see closures) |
| Night batch N21, changes (unrun) | I380, I381, I382, I384, I411, I419, I420, I848 | team-strength's change tables (coaches, QBs, coordinators), `n7`-style play-by-play traits, the closing spread (I848) | I381, I382, I384, I419 quick; I380, I411, I420 a session each (harness fits); I848 a session |
| Night batch N20, roles v2 follow-ups (unrun) | I700, I709, I727, I728, I729, I730 | roles-archetypes v2's player-style table; NGS receiving (I700 needs the gateway to serve it) | I727, I728 quick; I709, I729 a session; I700 a session plus a gateway table; I730 a session |
| Night batch N22, WAR's board (unrun) | I832, I833 | WAR's board and its QB reader (EPA a dropback by passer id); contract values | a session each |
| Night batch N23 (unrun) | I786b, I789b | draft-slot's prior and the closing spread, with a larger planted-effect design (the CEO: re-home it) | a session each |
| Night batch N11, "After 2026" (February 2027) | I6, I8, I42, I173, I211, I256, I570 | ECR and 2026 results; the live wind record; 2026's scored seasons | they cannot run before February; I570 and I256 are small (see closures) |
| game-simulator's build (idea, unrun) | I255, I443, I521, I587, I780, I781, I782, I783 | pace, environment, VOE sums, the coaching-choices cards and policy table | expensive, run with the build (they share its play-level policy) |
| career-snaps' build (idea, unrun) | I201, I202, I205, I882 | aging's life table and snap forecast; draft capital; contracts | a session together (they share one table); I202 quick on saved ranges |
| kicker-dst's build (idea, unrun) | I264 | game-replay's kicking and returns items | a session with the build |
| play-caller's build (brief, unrun, on its branch) | I892, I893, I894 | play-caller's labelled head coach and coordinator table, nflverse play-by-play | a session each |
| play-caller-v2 (not registered yet) | I895 | a hand-made list of play callers (a new data source: needs the CEO's yes) | a session plus the CEO's yes |
| **"Next build or round" of a done expert (no scheduled build)** | player-opportunity: I540, I541, I563, I591, I710, I760; td-expert: I550; availability: I551; context-live: I552, I612; opportunity-quality: I553; line-play: I611; voe: I510, I613 | each expert's saved walk-forward outputs | I613, I552, I612 quick; the rest a session each |
| live-experts' next round (live-experts is `building`) | I630, I631 | line-play, dline-play and vacated-live backtest ranges | a session together |

**Data groups (ideas sharing data, to run together):**
1. *Player-opportunity's saved forecasts*: I540, I541, I591, I710, I760 (and I563). One fit, five reads.
2. *Context-live's saved columns*: I552 and I612 (depth of target and air-yards blends).
3. *Line-play's pressure forecast*: I510(b) and I611 (lineman absences); I510(a) runs on voe's roster sums, so it pairs with I613 (VOE's ranges).
4. *Coach and QB change tables*: I381, I382, I384, I419, I411, I380, I420, I848 (all N21).
5. *Ranges on saved outputs*: I202, I613, I630, I631 (coverage of saved intervals; no refits).
6. *Game-simulator's policy*: I780-I783, I443, I521, I587, I255.
7. *Career-snaps' table*: I201, I202, I205, I882.

**W24: do the homes pass?** A home passes when it is a build or batch that hasn't run. Checked against `NIGHT_BATCHES.md` and `registry.yaml` (done and run: D11, D12, C3, C4, and every earlier N-batch; unrun: N11 [Feb 2027], N20, N21, N22, N23, EA1).
- Pass (an unrun batch): the EA1, N20, N21, N22, N23 and N11 rows above (3 + 8 + 6 + 2 + 2 + 7 = 28 ideas).
- Pass (an unbuilt expert, status `idea` or `brief`): game-simulator (8), career-snaps (4), kicker-dst (1), play-caller (3, on its branch), play-caller-v2 (1) = 17 ideas. They pass the letter, but none has a date; the CEO schedules them.
- Pass (live-experts is `building`): I630, I631.
- **Fail: 14 ideas homed to "the next build or round" of experts that are `done`** (player-opportunity, td-expert, availability, context-live, opportunity-quality, line-play, voe). No such build is scheduled; retro 12 let these stand. **Proposed re-home:** one named batch, **N24, "next rounds of done experts"**, that runs groups 1-3 and 5 above (their data is each expert's saved outputs, so it is one night). The strategy chat adds N24 to `NIGHT_BATCHES.md` if the CEO agrees.

**Proposed closures ("not planned", W28 bar: odds 30%+ and it would change a shipped output):** 5.
| Idea | Why |
|---|---|
| I879 | 10% it is clearly better; middle 0.0% of the range score. Nothing shipped changes: voe's two nflverse columns were already kept after the audit (H260 failed). |
| I880 | 20% it adds; +0.1%. Stabilization ships a pass-rate rung and its yardstick gain is inside the noise. |
| I563 | 55% it just disappears (+0.05%); the answer is the back's share either way and no output uses 21 personnel. |
| I570 | 30% any of six refits clears, +0.05%, and the CEO already said no to weekly refits (2026-12-07). |
| I730 | 25%; v1's table plus v2's part for movers can't change a shipped output while roles v2 ties v1 (F685). |

Borderline, kept: I832 (30%) and I833 (35%) pass the bar only because WAR's board is the shipped output they change; I881 stays because it decides whether F854 stands; I786b and I789b stay because the CEO asked for the larger design (and both are low odds: 25%, 8%).

**W29: verdict sweep.** Hunch rows with no final verdict: **H18** (waits for the money expert, the CEO, 2026-12-13), **H141** (the CEO keeps it open for the game-plan part), **H261** (failed, proposed 2026-12-15, closes after the CEO's next reply unless they object: check whether it has), H44 ("mixed", 2026-11-14) and H50 ("partly", build) carry verdicts but no close. H214 lives on the unmerged `pcf/scheme-ambiguity` branch (N19, unrun). H262-H264 are closed on the play-caller branch (H262 unclear, H263 held, H264 unclear). So 3 open on `main` (H18, H141, H261), 1 on another branch (H214).

**W33: rows in Open that carry a verdict:** **I510** (its status says "(b) killed, (a) held" yet the row sits in Open). Proposed: split it: I510(b) to Killed with its date, I510(a) stays Open as a held hypothesis or moves to Graduated, strategy chat's call. My script's regex flagged none; I510's verdict is past the head of its status, so its own parse should read the whole status (`retro13_calibration.py` still reads only the head, like retro 12's). I found no other.

## 2. How the predictions scored

The numbers are in `explore/retro13_calibration.txt`. Scoring: held = 1, held in part = 0.5, failed = 0; ideas held by letter and killed in substance (I795, I796) score as retro 12 did. H262 and H264 are unclear and left out.

**The CEO's hunches (H226-H261, H263), 37 scored:** held 7.0 (19%) at an average confidence of 36%; Brier 0.177. (Retro 12: 4 of 11 at 39%, 0.226.) By band: under 35%: 2.5 of 18 (14%) at 21%; 35-55%: 2.0 of 13 (15%) at 43%; 56%+: 2.5 of 6 (42%) at 65%. The CEO's band 35-55% did worse than its confidence; the high band is near it but only six hunches.
**Claude's number on the same hunches:** held 7.0 of 37, average 35%, Brier 0.143. Under 35%: 2.0 of 20 (10%) at 21%; 35-55%: 1.0 of 12 (8%) at 45%; 56%+: 4.0 of 5 (80%) at 70%. Claude called the high band better (4 of 5 against 2.5 of 6) and gave low odds to more hunches; both of us were too high in the middle.
*Two caveats:* H230 (10%) and H237 (45%) were held by their letter and flagged, scored 1 as the CEO closed them held; the conditional/additive split is not redone here (retro 7's conditional rule still needs a count: the strategy chat can add it from `HUNCHES.md` `shape` if it wants it).

**Claude's ideas closed since retro 12 (80, not counting builds' own bets):** held 24.0 (30%) at an average 43%; Brier 0.199 (retro 12: 8 of 21 at 47%, 0.183). Bands: under 35%: 4.0 of 28 (14%) at 25%; 35-55%: 12.5 of 37 (34%) at 46%; 56%+: 7.5 of 15 (50%) at 71% (retro 12: 22%, 46%, 77% on 0/6, 5.5/10, 2.5/5). The top band is where the miss is: 71% odds, 50% held. By source: known-truths 12 of 38 (32%) at 49%; D12's project ideas 8 of 30 (27%); D11 and D12 dreams 4 of 11 (36%); play-caller 0 of 1 (I891 at 55%, killed as worded; its defense-alone read at 80% held).
*Known-truths' "list" predictor* (a literature-style guess at each answer, written beside Claude's odds for I862-I871): 1 of 10 held at an average 68% (I866 70%, I862 50%, I863 75%, I864 80%, I865 65%, I867 60%, I868 85%, I869 65%, I870 50%, I871 75%): the literature-style answer was wrong far more often than it said.
**The builds' own bets (41):** war 17 of 26 (65%) at 55%; expectation-audit 5 of 15 (33%) at 56%; together 22 of 41 (54%) at 55%, Brier 0.180 (retro 12: 12.5 of 28 at 63%). At 90%+: 5 of 6. Bands: under 35%: 1 of 10 at 15%; 35-55%: 5 of 10 at 45%; 56%+: 16 of 21 (76%) at 79%.
**Sizes against the 80% ranges** (my reading of each row's middle and range): **49 of 80 inside (61%)**, against 47 of 57 (82%) at retro 12. Outside: I837 (wrong sign), I839, I840, I843, I846, I849, I854-I857, I861, I866, I867, I870, I871, I797, I804, I806-I808, I811, I818, I824, I785 (below), I735, I738, I823 (above), WAR rungs 1, 2 and 3 (all above) and S1b. The misses are mostly *above* the range, where a result came out larger than the ranges allowed; known-truths' ranges missed 14 of 38.

**Dream floor (W25):** dreams paid 4 of 11 (36%) against project ideas 20 of 69 (29%), so the floor holds. By the tables' own status text (a coarser count: held, graduated and killed words), since 2026-12-13 dreams paid 4 of 12 and project ideas 9 of 19 (47%): dreams are over half as often in either count. All time by the tables: project 36%, retro 32%, dream 30%.

**Retro 12's pitches and predictions (W34):**
| Pitch | Picked | Explored | Built | Used downstream | The odds then |
|---|---|---|---|---|---|
| A. PCF WAR (retro 11's pitch) | yes, 2026-12-13 | go, but "this design is not the value" (job values, not the value) | yes, `war` merged 2026-12-15 | not yet: it feeds team-strength, game-simulator and yardstick per its interface card; board only, "not a betting input" | go 70%, used 40% |
| I. play-caller | the CEO started its kickoff on 2026-12-17 (not formally picked from the list) | go, with a changed question: free data shows whose habits a unit follows (head coach for offense, DC for defense), not who calls | brief only; build unrun | not yet | go 55%, used 25% |
| H. game-simulator | no | no | no | no | go 75%, used 50% |
| J. end-game | no | no | no | no | go 55%, used 15% |
| The bad one (RL play-caller) | no | no | no | no | |
| *known-truths* (the CEO's own, scored beside the pitches) | the CEO's idea | explored; the CEO parked it 2026-12-15 | shipped one tool: the completeness map (I841, `pcf.validation`) | its planted-effect checks (W37) are used by D11 and play-caller | |
Retro 12's open-idea predictions are the first-written odds scored above; retro 12's dream table (I784-I791) scored **2 of 8** (I784 50% and I785 65% held; I786 30%, I787 35%, I788 30%, I789 8%, I790 25%, I791 50% did not).

**Process: what a project cost** (`explore/retro13_costs.txt`, from local transcripts, totals only; folder labels are the folder the work ran in, not always the project, and dates are UTC). Since retro 12: **1,017 messages, 5.9M fresh input, 162.4M cached input, 1.13M output tokens.**
| Work | Messages | Fresh in (M) | Cached in (M) | Output (M) |
|---|---|---|---|---|
| expectation-audit build (folder `vacated-build -> expectation-audit-build`) | 196 | 1.0 | 37.1 | 0.19 |
| main checkout (the strategy chat; includes war's and known-truths' explorations, 12-15 to 12-18) | 241 | 1.1 | 34.1 | 0.19 |
| war build | 100 | 0.7 | 19.8 | 0.20 |
| night batch D12 | 66 | 0.2 | 11.1 | 0.10 |
| a session in folder `batch-d11` (D11 ran 12-17) | 46 | 0.5 | 7.8 | 0.08 |
| a session in folder `batch-n21` (N21 is unrun in `NIGHT_BATCHES.md`; the folder may be reused) | 45 | 0.4 | 8.0 | 0.10 |
| EA1's tidy and brief (`board-tidy -> batch-ea1`) | 34 | 0.3 | 5.5 | 0.05 |
| play-caller (explore 23, brief 18) | 41 | 0.3 | 6.0 | 0.09 |
| build chat and strategy-chat sessions (`-> build-chat`, `-> strategy-chat`) | 62 | 0.5 | 6.9 | 0.04 |
| merges (`main-merge -> ...`, `-> cline/c2` runs) | 152 | 0.5 | 23.0 | 0.08 |
| retro 13's sort and dream sessions | 17 | 0.3 | 1.4 | 0.01 |
The merge-and-cline rows are about **14% of cached tokens** (W21 capped merges at a share; retro 5 saw 13%). A build (expectation-audit, war) costs about 20-37M cached tokens; a night batch about 8-11M; an exploration about 4M. The strategy chat is the largest single line. Per-idea costs aren't logged, as the CEO decided.

**How often a result changed at a spot-check or a re-run** (this window):
- WAR's spot-check: the board's skill players come out **too big, not too small** for linemen (I831 passes as written, fails net of the fake-date placebo, F743).
- I795 and I796 held by letter, failed in substance (seed noise); I810 and I814: the transfer win was regression to the mean; I794: the consecutive-season repeat was inflated by shared seasons.
- I845, I850 and I851 passed their letters on artifacts; I847: the fake-league teacher's read did not carry to real plays; I843: the "control" was not a zero; I860 and I869: the sorting yardstick was blind (W37 failed: the shuffled copy kept the signal).
- D12's I786 and I789: the planted check missed an effect that was there, so they were reopened as I786b and I789b (the planted-effect guard did its job).
- expectation-audit: I876's wording was wrong (pcf_xpass read nflverse's win-probability column), H260 failed after a first look said GO, and S1d, S2c and S3c failed as bets.
- This retro's rehearsal: F385 and F391 re-ran to within 0.01 on every r; one number moved (below).
That is about **20 results changed or qualified at a check or re-run** across the two builds, D11, D12, known-truths and play-caller (I counted the bullets by row; retro 12's count for comparison is in its own section and I did not re-derive it). Most were caught by the planted-effect checks and the CEO's spot-checks, not by a later re-run.

## 3. Quick groups (step 3): what could run, and what each needs

None of these ran here: every one needs new features or a harness run (the retro does not run those; they go to the build chat as a named batch).
| Group | Ideas | What it needs | Rough cost |
|---|---|---|---|
| Ranges on saved outputs | I613, I202, I631, I630 | voe's, career-snaps' and live-experts' saved interval tables; no refit (I630 remakes three backtests' ranges, so it needs a harness run) | quick (I613, I202, I631); a session (I630) |
| Change tables (N21's quick half) | I381, I382, I384, I419, I848 | team-strength's coach, QB and coordinator tables (on `main`), the closing spread for I848; read the `n7` code | a session for the five |
| Roles v2 (N20's quick half) | I727, I728 | roles-archetypes v2's saved tables and its pass rule; I700 waits for the gateway to serve NGS receiving | quick, one sitting |
| Player-opportunity's round | I540, I541, I591, I710, I760 | a walk-forward fit of player-opportunity R2 plus one extra column each (job values, qb-talent's share, the reconciled column) | a session (a harness run) |
| Context-live's blends | I552, I612 | context-live's saved forecasts for depth of target and air yards | quick to a session |
| Line absences | I510(a) and (b), I611 | voe's roster sums; line-play's pressure forecast and the game-day inactive list | a session |
| EA1 | I881 (I879 and I880 proposed closed) | stabilization's walk-forward, the yardstick | a session |
| N23's planted-effect redo | I786b, I789b | a larger planted effect in the draft-slot prior and the closing spread | a session each |
Waiting on dates: N11's seven (February 2027) and all the game-simulator, career-snaps and kicker-dst ideas (they run with their builds). Highest confidence first, if the CEO wants a night: I613 (85%), I631 (70%), I201 (70%), I205 (70%), I612 (65%), I381 (65%).

## 5. Rehearsal (W10)

**Re-read of `FINDINGS.md` against everything settled since retro 12.** No finding is flatly contradicted. Five tensions, each with both rows (I propose marking the weaker one's note, not changing any verdict):
1. **F633** (a QB's absence costs 3.1 points; strong) against **I839** (the market moves −1.2 points for a backup QB, known-truths, killed) and **F743** (the fake-date placebo: absences partly carry the team's form). Same fact two ways; F633's matched design controls form, the market's move is smaller. **I848** (N21) is the test. *Both rows should note I848 is open.*
2. **F441/F442/F443** (VOE job values follow the player) against **F747, F752 and F857** (stayers' carry is mostly the team; movers are the clean read). F441's own numbers are mover-based (movers keep 94% / 77% / 95%), so it survives; F747/F752's wording of "stayers" should not be read as a rival.
3. **F750** (killed ideas' median expected r was 0.05, below what their tests could see) against the earlier kills it covers (D-batch and N-batch kills): the kills stand as "not seen", not "absent" (the point of the planted-effect guard, W37).
4. **F755** (arrivals less departures add to Elo) against **the earlier turnover failures** (H2b and its relatives): different designs; neither is wrong, but the findings summary shouldn't say both "turnover doesn't help" and "turnover adds".
5. **F848 and F849** (nulls from low-power tests) read as plain nulls in the table; in light of F750, the table should say "low-power" beside them (I did not recompute their power).
Play-caller's own findings (blitz carry r +0.67 with the same HC and DC, +0.17 with a new DC; defense DC beats HC by +0.080 (+0.004 to +0.149); the offense's HC-against-OC gap is −0.076, a tie; mid-season changes move nothing) **agree** with F385 and F391 below. Play-caller has not added FINDINGS rows yet.

**Re-runs** (the findings play-caller leans on most; `explore/retro13_rehearsal.py/.txt` and `retro13_rehearsal_voe.txt`; same code as the original batches, same seed, data from the main checkout):
- **F385 (a head coach's habits: shotgun, no-huddle, fourth-down go carry with him; night batch N7's I21 and I251): holds.** Stayers against changers: shotgun r +0.75 against +0.22 (drop +0.53, 90% +0.30 to +0.73; N7: +0.53, +0.31 to +0.73); no-huddle +0.72 against +0.43 (+0.30); fourth-down go +0.40 against 0.00 (+0.40); pass rate over expected +0.56 against +0.38 (a tie, as then). Differences from the original: the pair count is 358 (300 kept) against 357 (299), and two r's moved by 0.01 (pass rate +0.56 against +0.57; EPA interval +0.37 to +0.54 against +0.55): the data now holds one more team-season. The defense's faced part (I251): stayers +0.19 against changers +0.01, gap +0.18 (−0.00 to +0.35): unchanged.
- **F391 (a defense's faced tendency follows its DC; the coordinator read): holds.** DC kept (any head coach) +0.22 against DC changed +0.06; gap +0.16 (+0.04 to +0.28; was +0.03 to +0.29). HC kept and DC kept +0.21 (311 pairs); HC changed and DC kept +0.54 (13 pairs, +0.27 to +0.78): identical. Every interval end moved by at most 0.02 (resampling only, the seed is fixed but the data drifted by one pair). On faced shotgun, the gap within HC kept is +0.19 (+0.03 to +0.35; was +0.05 to +0.35).
- **F441/F442 (VOE: the values follow the player), via `voe/explore/checks.py`:** the first check, season-to-season repeat of the raw on-field average and plus-minus, **reproduced exactly** (stayed +0.27 against moved +0.03, QB +0.40 against +0.01). The model-based lines moved: the neural recreation, "expected VOE per snap", is not reproducible to the second decimal (it is a fit with a random start): stayed +0.37 now against +0.44, moved +0.25 against +0.28, but also OL moved now −0.15 against −0.02 and DL/WR *moved above stayed* now (DL +0.37 against +0.27; WR +0.50 against +0.43) where the original had stayed above moved. **That sub-result is seed-sensitive**; the held-out model rows moved by up to 0.06 points. F441's headline numbers come from the voe build, not this check, but this view of it should not be cited as "stayers above movers by position".
- **Not re-run:** WAR's job values (the build's own `report.txt` is two days old and nothing since has touched it) and F633 (needs the matched-design harness).

**Left for the strategy chat (steps 4, 6-10, and the marks above):** nothing was written to `IDEAS.md`, `HUNCHES.md` or `FINDINGS.md`. I could not do the conditional/additive hunch split (the shape tags aren't in the table), the P34 new/old tag on the 80 ideas (it needs a judgement per row), or an exact size check on the sizes (the 80% ranges were read by hand from each row's text, so the 61% is mine, not a computed one).
