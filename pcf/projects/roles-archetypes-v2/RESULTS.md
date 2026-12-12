# Results: Roles and archetypes v2 (`roles-archetypes-v2`)

> Built 2026-12-10 on the agreed brief ([BRIEF.md](BRIEF.md), "The build"). Bets, odds and pass rules were committed before any run ([`build/BUILD_BETS.md`](build/BUILD_BETS.md), c177412). Code: `pcf/src/pcf/experts/roles_archetypes_v2/`; tests: `tests/experts/test_roles_archetypes_v2.py`. Reports: [`build/report.txt`](build/report.txt) (the rule's choice, the autoencoder) and [`build/report_PCA.txt`](build/report_PCA.txt) (the same pipeline forced to PCA). History runs: autoencoder `ad3a22c3`, PCA `823d8d59` (MLflow; histories under `outputs/roles-archetypes-v2/<run_id>/`). Seasons 2016-2024; the 2025 vault untouched (every read goes through the gateway, which stops at 2024; `seal()` guards scripts, and this is package code. Corrected at the merge: the first wording said `seal()` ran at every entry).

## In short

- **The build passes all four of its own tests (T1-T4), under either rung.** One position-less embedding of 10,265 player-seasons (nine positions, 200+ snaps) repeats between halves, follows players who change team, beats 19 shuffled copies, and the player's own part predicts movers' next-season codes better than the raw codes do.
- **Which rung won: the autoencoder, by the rule we wrote, and narrowly.** It beat PCA and NMF by the pre-registered margin (halves repeat 0.606 against 0.562 and 0.571). Counted in codes it **ties PCA** (4 repeat and 3 follow movers each). The CEO's rule is "a tie goes to the simpler model", so this is the one call I'm putting to the CEO (question 1). I ran the whole pipeline both ways so the choice costs nothing: both histories are saved.
- **Downstream it does not replace v1's role table.** On the crude forecaster, receiving **ties** v1 (v2 +0.41% against +0.34%, v2's lower bound below v1's gain), rushing **loses** (v2 -0.14% against +0.74%). The tie goes to v1, so **v1's table stays the forecasting input**; v2 ships as the position-less map, the gate, and the portable player's part.
- **The CEO's three-part idea holds, with a size.** The player owns about 0.46 of a code (PCA; 0.26 on the autoencoder's noisier codes), the team-season 0.06-0.11, and the **match** (player x team) +0.09 to +0.23: the coach's allocation lives there, as the fourth look said.

## What went against the frame

*What we expected: the autoencoder would at best tie PCA and lose the rung; a position-less embedding would carry position; the team part would be small and a match part would show; a tie with v1 downstream.* What matched gets one line; what didn't is explained.

- **Matched:** the embedding recovers position (80-85% of 2021-2024 player-seasons) with no position input; team-season is small; v2 ties or loses to v1 downstream; the shuffled copies reach 0.03-0.04 against the real 0.50-0.53.
- **The autoencoder won the ladder, at 20% from me.** By the margin rule (+0.03 on halves repeat, not worse on movers) it beats both. But:
  - its median is over 5 active codes against PCA's 6, and the three seeds' fit-season repeat ranged 0.45 to 0.65, wider than the 0.044 gap that decided it;
  - in codes it is a tie (4 repeat, 3 follow movers each; PCA has one more active code);
  - the autoencoder's player share is lower (0.26 against 0.46) and its **codes drift when refit**: the walk-forward space for 2024 has a quarterback code the frozen 2016-2020 fit never switched on, so a code's number doesn't mean the same thing in every version (PCA's codes are matched to the first fit by order and sign; the sanity lists in the report read sensibly, but I did not test the matching beyond that).
  - It wins receiving on the yardstick (+0.41% against +0.16%) and loses rushing (-0.14% against +0.20%).
- **A code's "active" rule hides the quarterback.** A code is active when 5% of player-seasons have it apply. Quarterbacks are 3.8% of the table, so the QB code (dropbacks, air yards, sacks) never counts toward T1 and T2, in either rung. It exists in the history (`a`/`v` columns, and the autoencoder's 2024 space reads it: Richardson, Levis, Maye, Daniels). The rule was written to drop dead codes and also drops a small position's code. Flag, not fixed after the fact (question 3).
- **T4 passed far beyond my guess** (+29.5% against my +4%, 80% range -2% to +12%). Read it with the case against.
- **Gate:** I bet 70% on 6 of 8 codes active. PCA 6, NMF 7, autoencoder 5. The gate works as designed on the rest: the receiving code applies to 25% of player-seasons (WR, TE, RB), the carries code to 6-9% (RB, QB), the defensive-back code to about half, and zero stays "doesn't apply".
- **Short-yardage carries is the team's, again.** Under PCA the carries code has stayers' repeat 0.34 and movers' 0.01, match +0.33, the largest match in the table; and "pass share over chance" (I716's column) has match +0.32. Both say the same thing as the third look: allocation inside a team is the coach's, and it is the match part.

## The tests

Fit seasons 2016-2020 frozen; test seasons 2021-2024 carry every verdict; the history walks forward (a refit on the seasons before each target season from 2022; the frozen fit serves 2016-2021, flagged `in_fit` through 2020). Odds are mine, from `BUILD_BETS.md`.

| # | Test | Rule | Result (autoencoder, the rule's choice) | PCA, forced | My odds | Verdict |
|---|---|---|---|---|---|---|
| T1 | Codes repeat | 2/3 of active codes, halves r >= 0.5 | 4 of 5 (median 0.606) | 4 of 6 (0.562) | 55% | **passes** |
| T2 | Codes follow movers | half of active codes | 3 of 5 | 3 of 6 (exactly half) | 85% | **passes** (PCA at the bar) |
| T3 | Beats 19 shuffled copies | median season-to-season r of codes | real 0.528; copies' best 0.044 | 0.496; 0.028 | 95% | **passes** |
| T4 | The player's part beats the raw code for movers | squared error, interval above zero | +29.5% (90% +22.5 to +35.8; 1,444 mover-code pairs, 500 movers) | +34.7% (+31.4 to +37.9; 3,129 pairs, 588 movers) | 60% | **passes** |
| T5 | Downstream (crude forecaster) | v2's lower bound above v1's gain | receiving tie (+0.41% vs +0.34%); rushing **loses** (-0.14% vs +0.74%) | receiving tie (+0.16%); rushing loses (+0.20%) | beat 12%, tie 68%, lose 20% | **tie to v1 (receiving), loses (rushing): v1's table stays** |

Copies' best on the yardstick: receiving -0.07%, rushing -0.14% (autoencoder); the v2 codes beat their copies on receiving only.

### The ladder (frozen 2016-2020 fit, scored on 2021-2024)

| Rung | Active codes | Repeat (r >= 0.5) | Follow movers | Median halves r | Share following | Position recovered |
|---|---|---|---|---|---|---|
| PCA | 6 | 4 | 3 | 0.562 | 0.50 | 84% |
| NMF | 7 | 5 | 4 | 0.571 | 0.57 | 80% |
| Autoencoder (seed 2 of 3, chosen on fit seasons) | 5 | 4 | 3 | 0.606 | 0.60 | 85% |

NMF against PCA: +0.009 on halves repeat, a tie, so PCA. Autoencoder against both: +0.044 and +0.035, and its share following is not lower by more than a code, so by the rule it beats both. The first run's dead codes (4 of 8) are not repeated: the light penalty keeps five alive under the gate and three are small-group codes (carries, interceptions).

### Whose is it (code = player + team-season + match), within position, through 2024

| | Player share | Team-season share | Stayers' repeat | Movers' repeat | Match (stayers minus movers) |
|---|---|---|---|---|---|
| PCA (median of 6 codes) | 0.46 | 0.11 | 0.34-0.63 | 0.01-0.52 | +0.23 |
| Autoencoder (median of 6 codes read in 2024's space) | 0.26 | 0.06 | 0.24-0.66 | 0.09-0.56 | +0.09 |

My bets: player 0.48 (0.40-0.58), team-season 0.05 (0.01-0.12), match 0.10 (0.03-0.20). PCA hit the first two and overshot the match (0.23); the autoencoder missed the player share (0.26) and hit the other two. Player and team-season shares are bias-corrected by the odd and even weeks; several single codes come out near or below zero (a negative share is read as zero), which is the noise ceiling showing.

**Each player's own part** is in the history: `p{k}` (shrunk, within his position), `p{k}_lo` / `p{k}_hi` (90%), and the team-season's part `t{k}`. It uses seasons through the one scored only.

## Things that went wrong and were fixed (disclosed)

- The **T4 first run leaked**: each player's part was fit on rows through the target season. After finding it I refit the part on seasons through the last one only; the gain fell from +46% to +29.5%. Only the fixed run is reported.
- **PCA's gate** first used the non-negative correlation, which is zero for a code whose sign points the other way; it now uses the absolute correlation for PCA only (a sign is arbitrary there). This changed PCA's active codes from 8 to 6 and moved the autoencoder's rule margin; the verdicts above come from the fixed code.
- **Two chance-of-a-pass columns became four.** The brief's adjusted usage is signed; the codes are non-negative, so each sign is its own column (pass share above chance, run share above chance, sub-package above and below). 29 rates, not 27.
- **v1's yardstick inputs:** v1's history stores defense columns too; only the offense table's six columns are v1's input (all-null columns had crashed the first run).

## The case against

- **T4's baseline is weak.** The raw last-season code carries season noise, and any shrunk estimate beats it. The test shows the player's part beats the raw code, not that the three-part split beats **plain shrinkage** of last season's code. Untested (I727).
- **The autoencoder's win is inside seed noise.** The three seeds' fit-season repeat spread (0.45-0.65) is larger than the 0.044 that decided the rung, and the walk's refits change which codes are alive. A different seed could flip it. The tie rule would then give PCA.
- **"Follows movers" is generous on small groups.** The carries code applies to 6-9% (37-45 movers); the autoencoder's interception code has movers' repeat -0.31 on 22 movers. Intervals are wide.
- **Position centring.** Repeat, mover and share checks are within position and season, as in the exploration. That reads "how he compares with his peers at his position". The codes also carry position (80-85% recovery), so the whose-is-it part is the within-position part.
- **Three views of one season.** The ladder, the copies and the movers all read the same 2021-2024 test seasons; no vault, no earlier-seasons check on the ladder (the walk-forward history has 2016-2020 in the fit).
- **The yardstick doesn't see the gate.** It takes applies, value and part as plain columns of a lasso.

## Technical calls (for the CEO's veto at the merge; also in decision 0095)

1. Inputs: 29 rates, each multiplied by exposure n/(n+k) (k = 10 for event rates, 20 for shares); four chance-of-a-pass columns (signed columns split by sign). K = 8.
2. Gate: weights are each code's (absolute, for PCA) correlation with each rate on the fit seasons; applies = weight-averaged exposure; active at 5% of player-seasons with applies >= 0.5; value = code minus its mean among those, zero below applies 0.05.
3. Autoencoder: ReLU middle layer, L1 0.005 (the fourth look's refit), 2,500 epochs, three seeds, seed chosen on fit seasons' halves repeat among those with 6+ active codes.
4. Rung rule as bet: +0.03 on median halves repeat and not lower on movers by more than one code; the autoencoder must beat both PCA and NMF.
5. Walk-forward: frozen 2016-2020 fit for 2016-2021, refit on the seasons before for 2022-2024, codes matched to the first fit (order; sign for PCA).
6. Player's part: empirical-Bayes shrinkage by the bias-corrected variance shares (floors: player 0.05, team 0.01, noise 0.10), within position and season, 90% interval from the posterior.
7. Yardstick: lasso input with the 19-copy rule v1 used, v1 tie rule: v2 beats only if its lower bound clears v1's point gain.
8. Cache: the exploration's per-game cache (`interim/roles_v2`) is read by the package; it is the same code, ported.

## What ships

- **Code and history:** `pcf.experts.roles_archetypes_v2`; history `outputs/roles-archetypes-v2/ad3a22c3.../history.parquet` (autoencoder, the rule's choice) and `823d8d59...` (PCA). Per player-season: depth-chart position (read only), snaps, the 29 shrunk rates, and for each code `a{k}` applies, `v{k}` value, `p{k}` own part with `_lo`/`_hi`, `t{k}`; `version`, `in_fit`, `as_of`, `train_end`, `cadence`.
- **Downstream:** use v1's role table as the forecasting input (v2 ties or loses). Use v2 for the shared map across positions, the gate (what applies), and the portable part with its interval for movers.

## Proposals for the build chat to log (not logged here)

**Findings (F680 onward):**
- **F680:** A position-less embedding of 29 per-snap rates places all nine positions on eight codes; the codes recover the depth-chart position for 80-85% of 2021-2024 player-seasons with no position input (PCA 84, NMF 80, autoencoder 85). (BUILD, T-ladder)
- **F681:** The embedding's codes repeat and follow movers: autoencoder 4 of 5 active codes repeat and 3 follow, PCA 4 of 6 and 3; both beat 19 shuffled copies (real season-to-season r 0.50-0.53 against 0.03-0.04).
- **F682:** The autoencoder ties PCA in counts and edges it on the pre-registered median (0.606 against 0.562, inside the seeds' spread); NMF ties PCA. The ladder's winner depends on the rule, so the rule's choice and the tie reading are both saved.
- **F683:** Whose-is-it in three parts: the player owns about 0.46 of a code within position (PCA; 0.26 on the autoencoder), the team-season 0.06-0.11, and the match +0.09 to +0.23; the largest match is in carries (+0.33) and the chance-adjusted pass share (+0.32).
- **F684:** The player's own part (empirical-Bayes, through the last season) predicts movers' next-season codes with 30-35% less squared error than the raw last-season code (intervals above zero). Baseline caveat: plain shrinkage untested.
- **F685:** v2's codes tie v1's role table on receiving (+0.41% / +0.16% against +0.34%) and lose on rushing (-0.14% / +0.20% against +0.74%). v1's table stays the forecasting input.
- **F686:** Quarterbacks are 3.8% of the table, so a 5%-of-player-seasons activity rule drops the QB code.

**Ideas (next free I-number in IDEAS.md at writing: I727):**
- **I727:** Plain shrinkage as T4's baseline: shrink last season's code by its stayers' repeat and compare with the player's part. 70% it ties (the part adds little beyond shrinkage); quick, same data.
- **I728:** Per-position-class "active" rule (apply a code when 5% of its home positions have it), so the QB and receiving codes count in T1 and T2. 60% both still pass.
- **I729:** An autoencoder ensemble (five seeds averaged after matching) as the rung, to cut the seed noise that decided the ladder: 35% it beats PCA by the rule's margin with more codes alive.
- **I730:** v1's table and v2's part together on the yardstick: does the player's part add beside v1's role table for movers? 25% (v2 alone lost on rushing).

**Closures:** I716 (the chance-of-a-pass adjusted usage) is now an input of v2; it graduated in the third look and is used here (its columns carry the largest match shares). No other idea closes.

## Questions for the CEO

1. **Which rung should downstream read: the autoencoder (the pre-registered rule's winner) or PCA (the tie rule's)?** Why it matters: the autoencoder wins by a small margin on a median over fewer codes and its codes drift when refit; PCA matches it in counts, has a steadier meaning, and your rule is that a tie goes to the simpler. Options: ship the autoencoder as the rule says; or ship PCA as the tie; both histories are saved (run `ad3a22c3` and `823d8d59`). My lean is PCA, but it overrides the rule we wrote.
2. **v2 does not replace v1's table downstream (a tie on receiving, a loss on rushing). Should v2 ship anyway as the map and the portable part?** Options: yes, as the shared position-less map (it recovers position and carries the gate and the part), with v1's table staying the forecasting input; or hold v2 until the combination test (I730) says the part adds beside v1.
3. **The "active code" rule drops quarterbacks (3.8% of the table).** Fix it for the next version (I728), or leave codes for small positions out of the pass bars?
4. **The match part is the coach's allocation (carries, chance-adjusted pass share).** Do you want the next step to read it per coach-season, now that the match is where the lever sits?

## At the merge (2026-12-12)

The CEO approved the merge (the CEO, 2026-12-12: "if we haven't merged them, then we should merge them now") without picking a rung, so the brief's own call (a) decides it: "If autoencoder ties pca then choose the simpler model." The two rungs tie in codes (4 repeat and 3 follow movers each) and the autoencoder's margin on the median (+0.044) sits inside its three seeds' spread (0.45-0.65), so **PCA ships** (history `823d8d59`). The autoencoder's history (`ad3a22c3`) stays saved as the alternative. The CEO can reverse this at any time; nothing downstream reads either yet. The CEO confirmed it on 2026-12-12: "Keep PCA".

The other questions, as merged:
- **Question 2:** v2 ships as the position-less map, the gate and the portable player's part; v1's role table stays the forecasting input. I730 (v1 and v2 together) tests whether the part adds beside v1, in night batch N20.
- **Question 3:** the QB code under the 5% activity rule is I728, in N20.
- **Question 4:** the match part per coach-season is open for the CEO; D11's I731 (the team-season part follows the play-caller) reads the nearest thing.
