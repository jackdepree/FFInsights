# Night batch N5b, team ratings: second part (2026-12-06)

Run by a Sonnet side session for the build chat (the first part, I227, I127 and I415, is in [`N5.md`](N5.md)). Discovery only: nothing here is proof. The 2025 season and the vault are never read. **Not run:** I42 (judged on 2026 live data) and I418 (waits for the CEO's data sign-off).

## Odds and pass rules (written before any test; the odds are the rows' own in `IDEAS.md`)

Every gain is the share of the baseline's squared error removed (walk-forward fits, 2017-2024 unless a board says otherwise), with a 90% interval from resampling weeks (QBs for I243). "Per season" is the gain in each test season. A gain carried by one or two seasons graduates flagged small. Ties go to the simpler model.

| Idea | Odds (Claude's, before any test) | Test | Pass rule |
|---|---|---|---|
| I31 | medium: holds, small; about 1% on drives and plays per drive | Team-efficiency's walk: forecast = a + b x the shipped forecast (`ridge`) + c x the team's series-success rating (`ssr`, published beside it), refit on earlier seasons, against the same without the `ssr` term. Boards: offense and defense EPA, next 3 games and rest of season; and pace's runs and dropbacks (`_full`), the nearest saved boards to drives and plays per drive (no drive board exists). 19 copies of `ssr` shuffled within weeks. | Counts on a board when the gain's 90% interval is above 0 and it beats all 19 copies. Graduates if it counts on any board and is positive in 5 of 8 seasons; flagged small if one or two seasons carry it. Killed otherwise. |
| I32 | medium: ties (P4); 60% ties, 40% clears | Defense EPA allowed, next 3 and rest of season. Split pass and run ratings from the same ridge walk; baseline = both at one shared setting (half-life 16, lam 5, pull 0.7). Challenger = each tuned on 2007-2015 (its own measure's next 3 games), pull and lam from a small grid. Forecast = a + b x pass + c x run + d x opponents' mean + e x home, refit walk-forward. Control: the all-plays `ridge` forecast. | Graduates if the tuned split beats the shared-setting split with the 90% interval above 0 on either horizon, and the tuned pass pull is stronger (lower pull or higher lam) than the run's. Tie otherwise: killed as a gain (F314 already holds the per-play ratio). |
| I115 | 45% the variant adds 1%+ to team yards over the rest of the season alone; 30% it improves Elo's season-long forecast beyond its interval; the availability half carries most | (a) The yardstick's team rest board, beside Elo: inputs Elo's margin and ratings times the starters' games forecast (`tav_skill`) and times (1 - the offense's new-starter share), against the crude forecast alone; 19 copies shuffled within weeks. (b) Elo's wins over the rest of the season: its saved forecast refit with the same two interaction terms on Elo's expected wins above .500 x games left. | (a) +1% or more, interval above 0, beats all 19 copies, and beats the plain additive version (the +2.01% reference, beside Elo) or is within its interval. (b) interval above 0. Graduates if (a) passes; (b) alone graduates flagged small. |
| I243 | 25% clear; about +0.1% (80% -0.1% to +0.4%) | qb-talent rung 2, next game, 2016-2024 (the build's frame, QBs resampled): kd chosen from 250 to 64,000 (adds 16,000, 32,000, 64,000) against the shipped grid (250 to 8,000); and a variant whose opponent rate is last season's alone. Walk-forward choice as built. | Clear if the interval is above 0 against the shipped rung 2. A tie ships the shipped grid (simpler). |

Ties go to the simpler side in every row.

## Results (2026-12-06)

Scripts and outputs: `n5b_i31.py`, `n5b_i32.py`, `n5b_i115.py`, `n5b_i243.py` with their `.txt` and `_seasons.csv` beside them. Each ran in seconds to minutes on the saved walks; no package code changed.

| Idea | Odds | Result | Verdict proposed | Why |
|---|---|---|---|---|
| I31 | medium: holds, small (about 1%) | No board counts. EPA: off next 3 -0.06% (-0.53% to +0.44%), def next 3 -0.06% (-0.14% to +0.02%), off rest -0.51% (-1.12% to +0.14%), def rest -0.18% (-0.45% to +0.06%); pace runs +0.11% (-0.07% to +0.29%), dropbacks -0.14% (-0.41% to +0.13%). 3 to 5 of 8 seasons positive on each; copies' max +0.02% to +0.11% | **Killed** | The series-success rating adds nothing beside the shipped EPA forecast on any of six boards. F9's consistency is real but it is the same information |
| I32 | medium: ties; 60% ties | Tuned (pass lam 10, pull 0.7; run lam 10, pull 0.9: the pass keeps less, the direction F314 predicts) loses to both shared-setting split and all-plays: next 3 -0.63% (-1.09% to -0.20%), rest -0.95% (-1.55% to -0.36%) against the shared split. The split itself ties next 3 (+0.14%, -0.14% to +0.43%) and gains on rest (+0.51%, +0.16% to +0.85%) over all-plays | **Killed** (the tuned pull); the split's rest gain is a lead | The direction is right and the gain isn't there: 2007-2015's tuning doesn't carry to 2016-2024 (3 of 9 seasons positive next 3). Separately, a pass/run split of the defense beats all-plays on the rest horizon (6 of 9 seasons); it ties on next 3 |
| I115 | 45% (a) adds 1%+; 30% (b) improves Elo's forecast | (a) Interaction inputs beside Elo, against crude alone: +2.81% (+1.66% to +3.99%), copies' max +2.73% (beaten by 0.08), range score +0.27% (-0.60% to +1.14%); positive 4 of 6 seasons (2023 +5.3, 2024 +6.1; 2019 -0.1, 2022 -1.0). **Earlier season 2018: -5.63% (-9.12% to -2.79%)**, a reversal. The plain additive version (starters' games + new share) is +1.30% (+0.23% to +2.31%) and +2.59% on 2018. (b) Elo's wins over the rest of the season: -2.86% (-4.02% to -1.80%) | **Killed** (as the interaction variant); the plain additive inputs stand as in the yardstick batch | The earlier-seasons check blocks it (W14): the interaction reverses on 2018, clears the copies by 0.08 points, and eight added columns carry two seasons. The simpler additive version (P) holds on both and wins the tie. (b) fails clearly |
| I243 | 25% clear; +0.1% (80% -0.1% to +0.4%) | Extended grid (to 64,000): next game -0.01% (-0.01% to -0.00%); rest 0.00% (-0.00% to +0.00%); earlier seasons 0.00%. Last season's rate alone: next game -0.76% (-1.18% to -0.33%), rest -0.01% (-0.09% to +0.07%) | **Killed** | A tie to the fourth decimal: where the grid top mattered (2016, 2019 and rest of season) the weight on the opponent is about zero, so any large kd gives the same forecast. The shipped grid stays. Last season's rate alone loses |

### The case against

- **I31:** the test is the shipped forecast plus one column. A drive-level or pace board where ssr matters (drives, time of possession) doesn't exist, so the idea's own wording ("drives, plays per drive") was only approximated by pace's runs and dropbacks. Two pace boards tie, not fail. The opponents' ssr isn't in the saved histories.
- **I32:** the tuned settings come from one grid on 2007-2015 and one target definition (each measure's own next-3 EPA); a different tuning target (the all-plays EPA) could do differently. The weekly moment is the week's earliest kickoff, not the shipped Saturday rule. The split-beats-all-plays result on the rest horizon (+0.51%) was not what the idea asked and was found by looking, so it is a lead, not a gain.
- **I115:** the 2018 test season has only two training seasons and eight added columns, so the reversal may be small-sample noise; but the rule blocks on it, and the copies' max (+2.73%) almost matches the gain, so the interaction isn't clearly beyond what noise columns can do on that board.
- **I243:** the extended grid cannot help if the opponent term has no weight; the finding is about the rung's design (see I470).

### Ideas not run

- **I42:** judged on 2026 live data (not available).
- **I418:** waits for the CEO's data sign-off.

### Proposed updates (not applied)

IDEAS.md: I31 killed (ties on all six boards); I32 killed as the tuned pull, the split's rest-horizon gain is I470; I115 killed as the interaction variant (reversal on 2018; the additive inputs stay as I60 and I75 found them; Elo's next build can still read them); I243 killed (a tie to the fourth decimal). NIGHT_BATCHES.md: N5 row: second part run 2026-12-06, I31, I32, I115, I243 closed; I42 and I418 left open. New idea (Claude, from this batch, project):

- **I470** (project): team-efficiency's defense, pass and run ratings split at the shared setting, against all-plays `ridge`, on the rest-of-season horizon with the shipped Saturday moments: +0.51% (+0.16% to +0.85%) here. Test: the shipped walk's own rest-of-season defense forecast with the split, 2016-2024, and the earlier seasons. Odds (before any test): 45% it clears; about +0.4% (80% -0.1% to +1.0%). Home: team-efficiency's next build or the next night batch.
- **I471** (project): qb-talent rung 2 without the opponent term on the rest-of-season horizon (its kd chose the grid's top in all nine seasons, which makes the term a constant). Odds: 80% it ties rung 2 (its interval includes 0) and ships simpler; about +0.0% (80% -0.05% to +0.05%). Home: the next qb-talent build.

Findings (proposed, F430-F433): F430 series success rate adds nothing beside EPA on six team boards (I31); F431 the tuned pass/run pulls don't carry from 2007-2015 to 2016-2024 (I32); F432 Elo's rating regressed by starters' games and new share reverses on 2018 and fails on Elo's own forecast (I115); F433 rung 2's opponent kd doesn't matter past 8,000 (I243).

### Spot-check worth the CEO's eye

I115's 2018 reversal: -5.63% (-9.12% to -2.79%) for the interaction against +2.59% for the plain version on the same season, with the same data. It decides the verdict.

## Spot-check: I115's 2018 reversal (the CEO's request, 2026-12-06)

Script and output: `n5b_i115_spot.py` and `.txt`. Same board, inputs and walk as the I115 run. **The verdict stays killed.** The reversal is two seasons of training overfitting eight columns, and a shrunk version doesn't rescue it.

**1. The rows.** 2018 has 512 scored team-weeks (32 teams, 17 weeks). The interaction (V) removes -5.63% of the crude forecast's squared error (1,298,502 crude, 1,371,652 V). Ten rows carry 77% of the net loss, and without them V is -1.35%. IND is 6 of the 10 (weeks 8 to 14, actual about 400 yards a week where the crude forecast said about 345; V pushed the wrong way); NO has two (weeks 12, 13, actual about 308 against forecasts near 390); PIT week 2 and LA week 13 are the rest. By team IND loses 42,400 and NO 30,300 of the 73,200 net loss (58% and 41%); by week, weeks 11 to 13 lose the most. The inputs on those rows are ordinary: IND tav_skill 0.76 to 0.83 with 36% new starters (Elo margin about 0 to +8), NO tav_skill 0.92 to 0.93, no new starters (Elo margin +6 to +11). The whole season's tav_skill sd is 0.073 and new-share sd 0.076, so the 8 columns are tiny nudges times Elo's scale, and 2016-2017 gave the fit almost no cross-section.

**2. The fit.** Coefficients per sd (the lasso's scale) for each test season, fit on earlier seasons only:

| Fit for | alpha | kept of 8 | the large ones |
|---|---|---|---|
| 2018 (2016-2017) | 0.001 (almost no penalty) | 8 | elo_own_off x av +107, x new +128; elo_own x av -74, x new -69; elo_opp_def x av -31; margin x av -19 |
| 2019 | 0.40 | 3 | margin x new +2.7, own_off x new +5.3 |
| 2020, 2021 | 1.0 | 2 | margin x new +1.0 / +2.8, own_off x new +1.9 / +2.5 |
| 2022 | 1.0 | 1 | elo_opp_def x av -0.4 |
| 2023, 2024 | 0.40 / 1.0 | **0** | none |

With two training seasons the lasso's inside-window cross-validation picked a near-zero penalty and fit eight columns at coefficients 20 to 100 times the later folds'. That is overfitting, as suspected. But the later folds also drop the interactions (zero in 2023 and 2024, one tiny one in 2022).

**3. Alternatives (gain against the crude forecast alone):**

| | 2018 | 2019 |
|---|---|---|
| V as walked | -5.63% (-9.12% to -2.79%) | -0.10% (-2.43% to +2.08%) |
| Elo only (nothing added) | +0.24% (-0.49% to +0.99%) | -1.08% (-2.18% to +0.06%) |
| (a) V with the 2024 fit applied (a leak: a check, not a forecast) | +11.88% (+5.71% to +19.70%) | +11.00% (+7.88% to +14.05%) |
| (b) V shrunk, Elo-only + 0.5 x (V - Elo-only) | -1.72% (-3.22% to -0.40%) | -0.30% (-1.91% to +1.26%) |
| (b) V shrunk, 0.25 | -0.49% (-1.32% to +0.33%) | -0.62% (-1.92% to +0.75%) |
| (c) P plain additive | +2.59% (+1.68% to +3.61%) | +0.79% (-0.88% to +2.58%) |

Read (a) with care: the 2024 fit keeps none of the 8 columns, so its +11.9% is the later seasons' crude-plus-Elo fit applied backwards (a leak that shows how thin 2016-2017 training is), not the interaction. (b) is a post-hoc shrink of V's contribution (the lasso's own shrink can't be turned up from outside), not a refit.

**4. What the pooled gain was.** Per season, V against Elo only:

| Season | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|
| V | -0.10% | +2.54% | +3.57% | -0.96% | +5.27% | +6.13% |
| Elo only | -1.08% | +2.44% | **-14.54%** | -0.96% | +4.50% | +6.13% |

In 2022 and 2024 V equals Elo only (the fit dropped every interaction), and in 2020 and 2023 it is within 0.1 and 0.8 points. So most of V's +2.81% pooled gain is **Elo's own gain beside the crude forecast** in 2023-2024, and the interactions' real contribution is 2021, where they repair Elo's -14.5% (the same 2021 lead the idea row recorded, availability R12). The shrunk V (0.5) on 2019-2024 is +1.36% (+0.41% to +2.29%) with copies' max +1.28%: it clears the copies by 0.08 points, and it does not clear 2018 or 2019.

**What would change the answer.** The CEO's rule was: a shrunk interaction that clears 2018 and still clears 2019-2024 beyond its copies would flip the verdict to graduated flagged small. It doesn't: the shrunk versions are -1.72% and -0.49% on 2018 (the second a tie), -0.30% and -0.62% on 2019, and the pooled shrunk gain beats its copies by 0.08. The pooled gain also isn't the interactions' (above). **Verdict: killed.** What survives is the plain additive pair (P: +2.59% on 2018, +1.30% pooled, copies' max -0.68%), already F51-F58's reading; and a note for Elo's next build that the 2021 repair is a single-season fix to Elo's rest-of-season rating, not a general availability effect.
