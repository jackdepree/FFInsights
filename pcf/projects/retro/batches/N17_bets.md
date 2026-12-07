# Night batch N17 (revisions): odds and pass rules, written before any result (2026-12-07)

Odds are copied from `IDEAS.md` and `HUNCHES.md` (with their dates). Anything marked **new** was written now, before any run. Every season stops at 2024. Sizes are a middle and an 80% range. These are revisions to shipped experts: **tested, not shipped**; nothing in `registry.yaml` is re-pinned.

**Rules for every row.** A gain counts when its 90% interval is above zero; a tie goes to the shipped (simpler) model. Intervals come from `pcf.validation.compare` / `no_noise` (blocks: teams or players for retrospective tests, weeks for in-season forecasts) or the expert's own team-resampled gain where that is the shipped yardstick (VOE's roster-change test); five seeds where a fit has a seed (decision 0083). Gains per season are reported. The earlier-seasons check runs where the walk allows; a reversal there (interval below zero) blocks shipping.

**Run order** (likeliest first): I486; then I460, I484, I487, I510a, H71, H74; team-efficiency (I470); qb-talent (I471); line-play (I510b, I520); skill-over-expected (I590); coverage (I418, I592).

## VOE (the roster-change test; test seasons 2019-2024, earlier 2017-2018)

| Bet | Pass rule (fixed now) | Odds |
|---|---|---|
| **I486** roles as VOE's credit group | Defense's `rush` and `run_d` values measured over the player's roles-archetypes **fine role's** rate that season (run `696a3f0b`; his main role; a player with no role row keeps his position group), shipped columns otherwise. **Passes** if defense's gain over the shipped defense is at least +1 point of last season's error, with the interval above 0 and no reversal on 2017-2018. Coarse roles are a reading, not the verdict | Copied (2026-12-06): 40% it adds 1+ point on defense; about +1 (80% −1 to +3) |
| **I460** age-adjusted job values | Each job value moved by an age term for its job (a job is a position) before it is summed: a quadratic in age fit, for each target season, on earlier season pairs only (next season's rate less its slope on the value). **Passes** if both sides together gain at least 0.5 point with the interval above 0 and neither side reverses on 2017-2018. One side alone is "in part" | Copied (2026-12-03): 35% it adds 0.5+ point; about +0.4 (80% −1 to +1.5) |
| **I484** the unit term, both windows pooled | Weights fit walk-forward on earlier target seasons only. 2017 has none before it, so the pooled window is **2018-2024**. **Passes** if offense with the unit term beats R4's offense with the interval above 0. Reading: the two windows' errors as published (2017-2018 other-seasons fit plus 2019-2024) joined | Copied (2026-12-06): 45%; about +2.5 points (80% −2 to +6) |
| **I487** coverage of VOE's 80% ranges | For each shipped job, season s's `q10`-`q90` against the same player's own rate in s+1 (same units; the build's chance floors for s+1), s = 2016-2023. **Holds** (the bet: too wide) if the pooled share inside is 85% or more | Copied (2026-12-06): 60% that the ranges cover 85% or more |
| **I510a** the lineman-absence term in VOE's offense | The team's mean usual offensive linemen missing a game that season, times I81's slope **fit on earlier seasons only** (primary), beside the shipped offense; the fixed 0.49 slope (all seasons) as the second form. **Passes** if the primary's interval is above 0 on 2019-2024, it beats all 20 shuffled copies, and doesn't reverse on 2017-2018. It counts who actually played, so it is retrospective | Copied (2026-12-06): 55%; +3 points (80% −1 to +6) |

## The CEO's hunches (verdicts proposed only)

| Hunch | Pass rule (fixed now) | CEO | Claude |
|---|---|---|---|
| **H71** a latent space of the 22 players | Player embeddings learned (small network, several play outcomes at once) from seasons before the one scored, summed over each side's eleven, added to the plus-minus sums. **Pays** if a held-out play's EPA leftover improves 0.2%+ over plus-minus sums alone (interval above 0, five seeds), or, for "a bunch of downfield models", at least half of five other play targets (sack, completion, air yards, yards after catch, first down) improve with intervals above 0. **Real** if the embedding sums beat no player information at all on the leftover or on most of those targets. 2019-2024 | **30%** (2026-11-23) | **20%** (retro 3). Size **new**: +0.03% of the leftover's squared error (80% −0.2% to +0.25%) |
| **H74** plays matched by the other experts' outputs | For each held-out dropback or run, its nearest earlier plays in a space made of other experts' outputs (context expectation, the on-field values, team ratings); their mean leftover from context-live is added to context-live's expectation. **Real** if matched plays' leftover predicts the play's (success and yards), interval above 0. **Pays** if it also beats a straight linear fit of the same inputs (matching, not just the columns) | **40%** (2026-11-23) | **30%** (retro 3). Size **new**: +0.1% of squared error (80% −0.1% to +0.4%) |

## team-efficiency, qb-talent

| Bet | Pass rule (fixed now) | Odds |
|---|---|---|
| **I470** defense split into pass and run ratings, rest of season | The champion's own walk (`def_rest_ridge`, Saturday moments, weighted least squares per season) with `def_pass`, `def_run` and the window's opponents' pass and run ratings in place of the all-plays pair. **Clears** if the interval is above 0 on 2016-2024 and no reversal on 2010-2015 | Copied (2026-12-06): 45%; about +0.4% (80% −0.1% to +1.0%) |
| **I471** rung 2 without the opponent term, rest of season | Rung 2 with and without it, 2016-2024 and 2010-2015, QBs resampled. **Holds** (ties, ships simpler) if the interval includes 0 | Copied (2026-12-06): 80%; about +0.0% (80% −0.05% to +0.05%) |

## line-play (next game's pressure over expected, 2018-2024, team-seasons resampled)

| Bet | Pass rule (fixed now) | Odds |
|---|---|---|
| **I510b** usual starting linemen named out by Saturday | Their count (injury report Out or Doubtful, or off the active roster, as known by Saturday) as one more column in the shipped pressure forecast. **Passes** if the interval is above 0 and no reversal on the earlier seasons | Copied (2026-12-06): 45%; +0.5% (80% −0.3% to +1.5%) |
| **I520** the absence term fit on PFR's pressures | Two parts, as the row has them. (i) The term's slope on PFR's pressure rate (2018-2024): **clear** if the interval excludes 0 and at most one season has the wrong sign. (ii) Shipped forecast plus slope × count, slope from earlier seasons, **PFR's slope against participation's**: passes if PFR's beats it with the interval above 0 | Copied (2026-12-06): 55% (i); 35% (ii); +0.2% (80% −0.3% to +0.8%) |

## skill-over-expected

| Bet | Pass rule (fixed now) | Odds |
|---|---|---|
| **I590** role groups as every trait's baseline | Each trait centred within its season's role (roles-archetypes) instead of its position group, same floors, same players. QBs have no role row, so the three QB traits are out: **9 traits**. **Holds** if movers' kept share rises for 5 or more of the 9. Reading: next season's forecast, role against position | Copied (2026-12-06): 40%; about +5 points of kept share (80% −5 to +15) |

## Coverage from PFR's charting (`pfr_week_def`, 2018 on)

| Bet | Pass rule (fixed now) | Odds |
|---|---|---|
| **I418** a secondary is its average | Each defensive back's shrunk yards a target allowed, averaged over the backs expected to play (played lately, not ruled out by Saturday), beside the team's own season rate, on the next-game receiving board (`score_input`, 19 copies, 2019-2024). **Passes** if it adds beside the team's rate with the interval above 0 and beats all 19 copies | Copied (2026-12-01): 25%; about +0.2% (80% −0.2% to +0.6%) |
| **I592** the charted coverage defender as VOE's cover job | Each defender's targets and yards allowed over expected (the group's rate a pass snap; yards for his throw depth), shrunk, summed over the roster, beside the shipped defense, 2019-2024. **Passes** if the interval is above 0. PFR starts in 2018, so there is no earlier-seasons check, and 2019's weight has no earlier data to be fit on | Copied (2026-12-07): 30%; about +1 point (80% −1 to +3) |
