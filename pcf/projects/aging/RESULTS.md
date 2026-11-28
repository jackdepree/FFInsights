# Results: Aging curves (`aging`)

**Date:** 2026-11-27 (the night build) · **Brief:** [BRIEF.md](BRIEF.md) · **Decision:** [0056](../../docs/decisions/0056-aging-build.md) · **MLflow experiment:** `aging`, run `4118d457ae7a4811a0d69eac186c0782` (aging v1, saved after the CEO's answers on the spot-check; earlier saves `b875c9cb`, `d3363d7f`) · **Reports:** [`build/`](build/) (`next_season.txt`, `career.txt`, `ideas.txt`, `leakage.txt`, `downstream.txt`, `history.txt`, `gains_per_season.csv`, `ideas_gains_per_season.csv`) · **Code:** `pcf.experts.aging`, `pcf.validation.pullback`

## In short

Aging works as its own expert. **Years in the league is the clock.** With age where it pays, it improves next season's usage forecast by +1.7% to +6.8% at 12 of 15 positions and kinds. Age is a small correction on top at five positions. A player's usage history and mileage make the still-playing chance 13-17% better than a life table. Chained a season at a time, those yearly models beat the life table on seasons left by 12-33% and on snaps left by 32-45%, everywhere except the specialists, where the life table ships. Trees lose everywhere. Stars are real but don't pay. Downstream, on the crude forecaster's boards beside participation, next season's share ties.

**Against the frame** (the brief's "What we expect"):
- **Still playing beat the life table by far more than expected:** +12.7% to +17.4% of the log loss at every position but the specialists, against the frame's +3% (+1% to +5%).
  - The life table knows only position and years in the league.
  - Most of the gain is his own usage: the plain logistic alone gets +7% to +12%. A starter outlives a backup by much more than the frame allowed.
  - Mileage adds +1.1% to +4.9% on top at all four skill positions.
- **Still playing isn't calibrated within 5 points in every tenth,** as the frame said. It misses by more than 5 points in some tenth with 30+ rows at 14 of 15 position-kinds (touch QB is the exception).
  - The biggest misses are below about a 40% chance, and mostly one way: players given a low chance stay more often than forecast (RB 0.35 forecast against 0.53 seen, n 36; DB 0.35 against 0.54, n 78; OL 0.26 against 0.48, n 29). DL's 0.27 tenth goes the other way (0.12 seen, n 25).
  - The middle tenths miss up to 11 points too (RB 0.65 against 0.55, n 272; TE 0.56 against 0.45, n 121).
  - The top tenths (0.85 and up) are within about 3 points, except punters' (0.94 against 0.77, n 44). See idea I200.
- **Seasons left beat the life table by 12-33%,** against the frame's +5% (+2% to +10%). The cause is the same: the chain carries his usage and mileage forward, which the table can't. This holds at every position and both windows (2010-2015 and 2016-2023), except TE's long window (+15.7%, its interval reaching -1.4%).
- **Snaps left beat the life table by 32-45%,** but the chained mean is **biased high**: forecast against seen, QB 1,365 against 1,095, DB 1,348 against 1,066, about 5-25% across positions.
  - The yearly share if he plays is fed back as his history, so a player's forecast share doesn't fall the way survivors' shares really do.
  - It still wins on squared error because it ranks players far better.
  - The CEO's spot-check found most of it is a units mismatch, now scaled out on the chain at every position (SPOT_CHECK.md); what's left is idea I201.
- **Stars didn't pay.**
  - The frame expected about +3% from the star-by-age bands at QB and RB.
  - They tied at both, in both kinds (+0.46%, +0.27%, -0.85%, -0.47%, every interval across 0).
  - The effect is real: stars keep usage beyond their level and their play (I158 held, +2.1 points of share).
  - But stars are few, and the plain baseline already carries their share. Real, doesn't pay.
- **Mileage paid for usage only at tight ends** (+1.63%), not running backs or receivers (ties, +0.42% and +0.96%), against the frame's "clear for RB and WR". Mileage is durability: it pays for still playing, not for how much he plays.
- **Trees lost clearly** at 13 of 15 (ties at touch WR and punters), not the frame's tie: -0.4% to -13.9% against the linear rung. A few thousand rows a position aren't enough for them.
- **Ranges for seasons left aren't usable as 80% ranges.**
  - Whole numbers on short windows make them cover 83-97% by the usual count, and only 58-79% with ends counted half.
  - The frame's 75-85% isn't met either way (idea I202).
- **Matched, one line each:**
  - Career stage beats the plain baseline by about 3% (pooled touch +3.63%, snap +3.51%; +1.7% to +6.8% where kept).
  - Age is a small correction: +0.8% to +1.2% at QB and WR (touch) and RB, WR and DL (snap), with punters +3.8%.
  - Next season's 80% ranges cover 79-85% at every position.
  - Snaps left's ranges cover 77-86% where the chain ships (scaled), and less for young starters (60-77%).
  - Downstream is small: weeks 1-4 point gains of +0.05% (receiving) and +0.38% (rushing), inside the frame's range, but neither counts.

**Vault:** kept closed (the CEO: "Keep 2025 vault closed"). Its odds and pass rules are below, unscored. **Versions tried:** 1 (v1). Earlier drafts were fixed before any scoring: targets, camp bodies, the range scale and the weight (see Pitfalls).

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | The shipped rung beats the plain baseline clearly at 12 of 15 position-kinds. It beats 19 of 19 shuffled-stage copies at every position where career stage was kept. Still playing beats the life table clearly at 13 of 15 (punters and long snappers tie) and beats 19 of 19 copies. Where nothing clears (QB snap share, K, LS), the plain rung ships (rule k). |
| Calibration and range coverage | Next season: 79.0-84.5% at every position. By age band it over-covers for 30+ (up to 92%); movers cover 74.6-85.2%. Still playing is within about 3 points in the top tenths, and off by 6-18 points in some lower tenth at 14 of 15. Snaps left covers 77-86% where the chain ships (scaled). Seasons left covers 83-97% (whole numbers). |
| Earlier seasons (W14) | Touch 2010-2015: WR +5.63% (clear), RB +1.31% (clear), QB +0.26% and TE +0.07% (ties). Snap 2015 only: OL +7.2%, DL +7.2% (clear); RB -4.1%, TE -5.9% (ties, 131-175 rows). Still playing beats the life table in every earlier window (+6% to +21%). |
| Gains per season (W13) | The shipped rung beats plain in all 9 test seasons at 10 positions, 8 of 9 at touch RB and 6 of 9 at touch QB. Still playing beats the life table in 8-9 of 9 seasons everywhere but K and P (6 of 8). It is a steady gain, not one or two seasons (`gains_per_season.csv`). |
| Leakage | Every check passes (`leakage.txt`): future deletion (cut after 2017 and 2021, 0 of 6,143 forecasts differ), test-label scrambling (0 of 4,206 move), known-at (0 of 47,890 rows late) and the code scan. |
| Football sanity (the CEO, 2026-11-28: "Yes those seasons left for kickers makes sense") | See below. The specialists' first chain (about 7 seasons left at every age) was flagged and not shipped: the life table ships for K, P and LS. |
| CEO spot-check (2026-11-28): snaps left (F146) | [SPOT_CHECK.md](SPOT_CHECK.md). The bias is mostly a units mismatch: a share over his roster weeks times a full season of team snaps. Call 16 (the league median) isn't the cause. A scale for survivors' part of a season ships on the chain at every position, as a units fix (the CEO, 2026-11-28: "Scale it at every position as a units fix." Decision 0056, call 32's exception to rule k: it ties on squared error at 8 and clearly pays at QB, DB and LS). K and P keep the unscaled life table, LS the scaled one |

## The ladder (target seasons 2016-2024; gains are the share of the rung below's weighted squared error, or log loss)

| Rung | Method | Result against the rung below | Takeaway carried forward |
|---|---|---|---|
| 1 | Plain: his pulled share, his last two seasons | the baseline | departures as 0, centred on the season's mean |
| 2 | + years in the league | kept at 11 of 15 (+0.9% to +5.8%); ties at QB snap share and the specialists | years are the clock |
| 2b | + age (cubic) on years | kept at 5 (QB, WR touch; RB, WR, DL snap; +0.8% to +1.2%) and at punters on plain (+3.8%) | age is a correction, not the clock |
| 3 | + mileage (QB-TE) | kept at TE touch only (+1.63%) | mileage is durability, for still playing |
| 4 | + stars (QB, RB) | ties at both | real (I158) but already carried by his share |
| 5 | Trees on the shipped inputs | lose clearly at 13 of 15 (-0.4% to -13.9%), tie at 2 | the linear rung ships everywhere |
| 6 | Still playing: life table → logistic (plain, years, age, mileage) | +12.7% to +17.4% over the life table (K +8.5%; P, LS ties) | usage history first, then years, then mileage |
| 7 | Ranges: spike at 0 plus a conformal if-playing range | 79-85% coverage | a conformal scale from earlier seasons was needed |
| 8 | Rest of career, the life table | the baseline | ships for K, P, LS |
| 9 | The chained yearly forecast | seasons left +12% to +33%, snaps left +32% to +45% over the life table | ships everywhere but K, P, LS; snaps biased high |
| 10 | Simulated careers | their mean ties or loses to the chain's (-12.5% to +7.9%) | the chain's mean ships; the simulation gives the ranges |

**Shipped rungs:**
- **Touch share:** QB plain+years+age, RB plain+years, WR plain+years+age, TE plain+years+mileage.
- **Snap share:**
  - QB, K and LS: plain;
  - RB, WR and DL: plain+years+age;
  - TE, OL, LB and DB: plain+years;
  - P: plain+age.

## Hunch verdicts

The brief's hunches (H115-H122) were closed by the CEO on 2026-11-27, after the exploration. The build adds this evidence only; the verdicts aren't reopened:
- **H115** (mileage, held): the build agrees for still playing (+1.1% to +4.9% at all four skill positions). For usage it pays only at tight ends.
- **H120** (stars age differently, held): stars keep usage beyond their level and play (I158, +2.1 points of share), but the star bands don't pay as forecast inputs (they tie).
- **H122** (usage shows aging better than efficiency, held): I157 found nothing in efficiency at 29+ with mileage.
- **H117 and H119** (failed, the pull-back): I188's shared function agrees for H119. A comeback after a full decline is +20 mEPA beyond method 1's level, but only +2 (-11 to +15) beyond his own seasons.

## Terms

- **Touch share, snap share, still playing, seasons left, snaps left, the life table, scored through 2024:** as the brief defines them (now in `docs/GLOSSARY.md`).
- **The pull-back null** (new, `pcf.validation.pullback`): a label's effect on a measure, read on the measure itself and on what's left once his own earlier seasons forecast it walk-forward. **Beyond the pull-back** means the effect survives his level; **the pull-back** means it's only his level (a high or low season pulled back toward it).
- **Camp bodies** (new): players on a week-1 roster with no snap on their side and no later roster game. They're dropped from snap seasons (2016 has about 780).

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F140 | **Years in the league is the clock for next season's usage.** With departures counted as 0, it improves the plain forecast (his pulled share and last two seasons) by +0.9% to +5.8% of the squared error at 11 of 15 position-kinds. Age on top adds +0.8% to +1.2% at five (QB and WR touch share; RB, WR and DL snap share) and nothing elsewhere. Kickers, long snappers and QBs' snap share gain nothing | `next_season.txt`; 19 of 19 shuffled-stage copies beaten; positive in 6-9 of 9 test seasons | strong | every position, 2016-2024; earlier seasons hold at WR and RB, tie at QB and TE |
| F141 | **Still playing next season is mostly his usage, then years, then mileage.** The plain logistic beats the life table (position by years) by +7% to +12% of the log loss. Years and mileage bring it to +12.7% to +17.4%. Mileage adds +1.1% to +4.9% at all four skill positions (durability). Age adds only at WR (+0.5% to +0.6%) | `next_season.txt`; every earlier window +6% to +21% | strong | every position but P, LS (ties); K +8.5% |
| F142 | **The still-playing chance misses by 6-18 points in some tenth at 14 of 15 position-kinds, worst below about 40%,** where players given a low chance mostly stay more often than forecast (RB 0.35 against 0.53, DB 0.35 against 0.54, OL 0.26 against 0.48; DL's 0.27 tenth the other way). The top tenths are within about 3 points (punters' excepted) | calibration by tenths, `next_season.txt` | strong (low tenths, direction), suggestive (size; 25-300 rows a bin) | every position but touch QB. I200 tried three walk-forward recalibrations: none pays out of sample, so the chance ships as fitted |
| F143 | **Mileage pays for usage only at tight ends** (+1.63%), not RB, WR or QB (ties). For usage it's durability, not wear: I157 found no wear in efficiency through rushing mileage at 29+ (-0.11% pooled, -0.93% to +0.56%) | `next_season.txt`, `ideas.txt` | strong | QB-TE |
| F144 | **Stars keep their usage beyond their level and their play, but it doesn't pay as an input.** Beyond his pulled share, last two seasons, years, age and pulled efficiency, a star's next share is +3.4 points higher at QB and +1.4 at RB (pooled +2.1, +0.9 to +3.2). The gap doesn't close a season later (pass 2 failed: -1.2, -3.1 to +0.5). The star-by-age bands tie in the forecast at both positions. By band, the effect is beyond the pull-back everywhere except RBs 30+ | I158 and I188, `ideas.txt` | strong (real), strong (doesn't pay) | QB and RB, touch share |
| F145 | **Trees lose to the linear rungs** clearly at 13 of 15 position-kinds (-0.4% to -13.9%) and tie at 2. There's no interaction of career stage, mileage and position that a few thousand player-seasons a position can find | `next_season.txt` | strong | every position |
| F146 | **Rest of career: the chained yearly forecast beats the life table.** On seasons left by +12% to +33%, and on snaps left by +32% to +45%, at every position but K, P and LS, where the life table ships. The chain's snaps-left mean was biased high, by about 5-25%. The CEO's spot-check found the cause: a share over his roster weeks times a full season of team snaps, when survivors spend 78-90% of a season on a roster. A scale fit on earlier seasons ships where it's clear: QB, DB, and LS on the life table. The bias is still +15% to +18% at QB and DB (the share forecast itself), and 10-17% at RB, WR, TE and OL where the scale ties (SPOT_CHECK.md). The simulated careers' mean is no better than the chain's (-12.5% to +7.9%), so the simulation only gives the ranges | `career.txt`, scored through 2024; both windows | strong (ranking), suggestive (long windows, origins 2010-2015, touch only) | every position; snaps from 2015 origins |
| F147 | **Next season's ranges need a conformal scale.** The spike at 0 plus earlier seasons' residuals covered 86-91%. Scaled on earlier seasons, they cover 79-85% at every position, but 82-92% for players 30+ and 74.6-85.2% for movers. Seasons left, as whole numbers on short windows, cover 83-97% (58-79% with ends counted half) | `next_season.txt`, `career.txt` | strong | every position; I202 for counts |
| F148 | **Downstream, next season's touch share adds nothing beside participation** on the crude forecaster's rest-of-season boards. Weeks 1-4: receiving +0.05% (-0.03% to +0.13%), rushing +0.38% (-0.18% to +1.05%). Every week: -0.02% and -0.13%. Adding the still-playing chance changes nothing; no row counts | `downstream.txt`, 19 copies | strong (no gain) | receiving and rushing, 2016-2024 |
| F149 | **Two data traps.** The stats table's `targets` is about a third short in 2003-2008: rebuild targets from play-by-play. The 2016 week-1 rosters list about 780 camp bodies with no snaps: drop them from roster counts in snap seasons, or the next season's still-playing rate looks 18 points low. Any project counting targets before 2009 or rostered players in 2016 needs both | decision 0056, calls 1 and 3; `DATA_SOURCES.md` | strong | grain tables, every project |

## Football sanity (origin 2024, mean seasons left by age, the shipped rung; players in brackets from `career.txt`)

| Position | 23-25 | 26-28 | 29-31 | 32+ |
|---|---|---|---|---|
| QB | 6.5 | 5.5 | 3.6 | 2.7 |
| RB | 3.2 | 2.1 | 2.0 | 0.8 |
| WR | 3.8 | 2.1 | 1.7 | 1.7 |
| TE | 3.7 | 2.5 | 2.3 | 1.8 |
| OL | 4.3 | 3.0 | 2.0 | 1.3 |
| DL | 4.2 | 3.2 | 2.2 | 0.9 |
| LB | 3.9 | 2.7 | 1.9 | 1.7 |
| DB | 4.0 | 2.4 | 1.5 | 0.9 |
| K (life table) | 4.7 | 5.1 | 5.0 | 3.1 |
| P (life table) | 4.7 | 4.4 | 4.2 | 3.2 |
| LS (life table) | 6.9 | 6.5 | 4.9 | 2.5 |

- **Read against the folk numbers:**
  - backs have the shortest careers (about 3 seasons at 23-25, under 1 after 32);
  - QBs and specialists have the longest;
  - linemen sit in between.
  - Every row falls with age except the specialists' youngest band. A young kicker often washes out, so 23-25 is below 26-28.
- **Flagged, not shipped:** the chained forecast for specialists gave about 7 seasons left at every age (no career stage in their plain logistic). The life table replaces it.
- **The CEO agreed (2026-11-28):** "Yes those seasons left for kickers makes sense" (about 5 at 26-31, 3 after 32, from the life table).
- **Flagged for a look:** WR 32+ (1.7, 4 players) equals 29-31. Too few rows to read.

## The 2025 vault (kept closed; odds and pass rules written 2026-11-27, before any 2025 outcome is read)

Rows: forecasts made from 2024 and earlier, saved in run `d3363d7f` (target season 2025; the same forecasts as the first save `b875c9cb`, which predates the spot-check), scored once against 2025's rosters, snaps and shares. **Pass rules** are the test's own: the shipped rung against plain (and still playing against the life table) pooled over positions, a 90% interval from resampling players clear of 0.

| Bet | Claude's odds |
|---|---|
| Touch share: the shipped rung beats plain, pooled | 70% |
| Snap share: the shipped rung beats plain, pooled | 75% |
| Still playing beats the life table, pooled, both kinds | 90% |
| Next season's 80% ranges cover 75-85%, pooled, each kind | 70% |
| Players given under a 40% chance still stay more often than forecast (the F142 pattern) | 75% |

## Ideas run in the build (odds written before; times W18)

| Idea | Odds before | Result | Time (local) |
|---|---|---|---|
| I157 wear in efficiency through rushing mileage at 29+ | 30%; 0.3-1% | **failed:** -0.11% pooled (-0.93% to +0.56%); the size bet missed (below 0.3%) | 22:13:51-22:13:51 |
| I158 stars keep their jobs beyond their play | 45%; then 35% the gap closes | **pass 1 held** (+2.10 points of share, +0.90 to +3.19); **pass 2 failed** (-1.17, -3.09 to +0.54) | 22:13:51-22:13:53 |
| I188 the pull-back null as a shared check | 50% another past kinds result falls under it; 70% about a minute a claim | **built** (`pcf.validation.pullback`). Speed held: 0.2 seconds median, 0.5 max a claim. The 50% bet is unscored: its target, H80, needs skill-over-expected's tables (I204). Of the two re-runs aging can do, H119 falls under the pull-back once his own seasons are the level; H117's kept efficiency goes the other way (-32 mEPA beyond his own seasons) | 22:13:53-22:13:55 |

**Fitting ideas not run** (each with its home):
- **H80's re-run under the pull-back (I188's bet):** needs skill-over-expected's outside-linebacker tables. It goes to night batch N8 as I204.
- **I152 (role drift):** its home is player-opportunity. Roles added nothing to aging (H116).
- **I5 (rookies improve in their first season):** a within-season question (player-opportunity).
- **I145, I149, I184:** player-opportunity's (a yardstick change and team sums).
- **I147, I190:** retro 6, step 2. I147 will read this build's `gains_per_season.csv`.
- **I173, I189:** night batch N2 (stabilization's pulls).
- **I191:** night batch N1 (within a season).
- **I45, I66:** night batches N6 and N3. Aging's walks join I66's "blend trees with the linear rung" group, though trees lost here by more than a blend is likely to win back.

## Where it misses

- **The still-playing chance below about 40%: a known pattern** (F142; the CEO, 2026-11-28: "leave it as a known pattern"). Players given a low chance stay on a roster 10-18 points more often than forecast (RB 0.35 forecast against 0.53 seen, DB 0.35 against 0.54, OL 0.26 against 0.48; DL's 0.27 tenth the other way). It is the same before and after 2020's roster rules. Three walk-forward recalibrations failed out of sample (I200, killed), so the chance ships as fitted. A model of low-chance players' exits isn't routed anywhere for now.
- **Snaps left's mean at QB and DB** stays +15% to +18% high after the scale (the share forecast, fit weighted by team opportunities, on an unweighted count; I201). K and P's life table runs about +15% high, unscaled because the scale ties there.
- **Young starters' snaps-left ranges** cover less than 80% (59.9% at OL to 77.4% at RB, QB 66.9%, DB 69.2%): their ranges were already narrow, and the scale moves them down.
- **Seasons left's ranges** are whole numbers and cover 83-97% (58-79% with ends counted half; F147, I202).
- **The middle tenths of still playing** miss by up to 11 points at RB and TE (F142).
- The shared lens scan (`pcf.validation.misses`) is built for weekly forecasts and wasn't run on season-level rows.

## The case against

- **The life table is a weak baseline, so the big gains flatter the expert.** It knows only position and years. Any model with his usage beats it.
  - The fair question is whether career stage adds to his usage, and that's the +1% to +6% in the ladder, not the +12% to +45% against the table.
  - The 12-45% says what dynasty values lose by reading a life table. It doesn't say aging found something deep.
- **The test seasons are the fat part of the data.** At QB and TE the earlier seasons (2010-2015) tie (+0.26%, +0.07%), so their career-stage gain may be an era effect of 2016-2024 (more rotation, more two-TE sets). The snap kind's earlier check is one season (2015, 131-390 rows) and can't confirm anything.
- **Scored through 2024, rest-of-career gains are mostly short careers.** Origins 2016-2023 see 1-8 seasons. The long windows (2010-2015, 9-14 seasons) exist for touch only, and TE's long window ties. A long career's tail is mostly unseen, and young starters' snaps-left ranges cover only 60-77% after the scale.
- **The ranges were tuned.** The conformal scale was picked on earlier seasons, not the scored ones, but it was added after the first ranges over-covered. That is one more version tried on the same test seasons.
- **Camp bodies were dropped after a result looked wrong** (2017's still-playing). It was a data fix with a football reason (the 2016 roster file), but it was found by looking at a test result.
- **Snaps left is a count of league-average seasons.** It ignores pace and his team's snaps. A starter on a fast offense is undercounted, and its mean is biased high anyway (F146).
- **The snaps scale was adopted after its test.** It was fit walk-forward on seasons up to each origin, and its pass rule was written first, but shipping it at the 8 positions where it ties is the CEO's call after seeing the scores (a units fix, decision 0056 call 32's exception to rule k). It is one switch in `history.career` and can be reverted.
- **What would check it:** the vault (2025) on next season's share and still playing, and the earlier-seasons rows re-read at QB and TE with an era term.

## Pitfalls

- The assembled `player_game` table's `targets` comes from the stats table and wins any join that also brings a rebuilt one. Drop it first (F149).
- The 2016 week-1 roster's camp bodies (F149).
- Least squares and gains are scale-free in the weight, but the future-deletion check isn't if the weight's scale reads every season. Use a fixed scale.
- Whole-number outcomes on short windows break the usual coverage count. Report it with ends counted half beside it.
- The specialists' plain logistic has no career stage, so the chain runs them forward at a flat rate. Check every position's sanity table, not just the skill positions'.

## Not looked at

- Cohorts (draft classes, rule changes) apart from the era (the brief's stated limit).
- Draft capital and contracts. They belong to `career-snaps`'s offseason layer, which reads this history.
- Pace and a team's own snaps in snaps left (the pace expert).
- Movers' new rooms (player-opportunity, F23). Movers are scored apart and cover 74.6-85.2%.
- Consistency (`pcf.validation.consistency`) of the shipped forecasts as measures. The inputs' consistency was the exploration's.

## Could be improved

1. **The share forecast's bias on an unweighted count** (I201, narrowed by the spot-check). It is fit weighted by team opportunities, so backups' forecasts run high when snaps are summed. That is the rest of snaps left's bias at QB and DB.
2. **The still-playing chance below 40%** (F142): three recalibrations failed out of sample (I200, killed). Left as a known pattern (the CEO, 2026-11-28); a model of low-chance players' exits (contract year, draft round) isn't routed for now.
3. **Whole-number ranges for seasons left** (I202): randomized coverage, or quantiles with ties split.
4. **Aging's share as an input to stabilization's next-season ridge** for usage rates (I203), as the brief's "how it will be used" says.
5. **Draft round in the life table** for players in their first three seasons (I205): young players' exits are where the table and the chain miss most.

## Don't redo

- **Trees on career stage:** they lose by up to 14% (F145).
- **Star bands as forecast inputs:** they tie (F144). Use the share.
- **Wear in efficiency through rushing mileage** (I157, F143).
- **Simulated careers for the mean:** the chain is as good and has no noise (F146).
- Everything the brief's "Already tried" lists.

## Interface card

Also in `registry.yaml` (`aging.interface`).

| | |
|---|---|
| **Inputs** | `play.pbp` (1999 on), `player_game` roster, stats (PPR) and snaps (2013 on), through the as_of gateway (retrospective view); stabilization's k, fit here walk-forward the same way |
| **Outputs** | `outputs/aging/<variant>/<run_id>/history.parquet`, run `4118d457ae7a4811a0d69eac186c0782` (v1 with the CEO's answers: the scale at every chained position; earlier saves `b875c9cb`, `d3363d7f`). **`next_share`:** `touch_share_next_season` (QB-TE) and `snap_share_next_season` (everyone), keyed `gsis_id`, `season` (the target season), with `input_season`; spike form (`mean` = `p_nonzero` × `if_nonzero_mean`, `if_nonzero_q10/50/90`, `q10`-`q90` the mixture), `rung`, `range_scale`. **`still_playing`:** `still_playing_next_season` (`mean` the chance). **`career`:** `seasons_left` (touch chain at QB-TE, snap chain elsewhere) and `snaps_left` (snap chain, origins 2015 on), mean and q10-q90, `rung` (chained or life_table), `scaled` (snaps left scaled by the part of a season on a roster: every chained position, and LS), `p_play_1`-`p_play_5`. **`position_stage`:** the life table and survivors' mean share by `pos` and `yrs` (0-15), on seasons to 2024 |
| **Level of detail** | player-season (every player on a regular-season game-day roster); position by years in the league |
| **Interval** | once a season; target seasons 2006-2025 (touch), 2015-2025 (snap), with 2025 the priors from 2024 |
| **Cadence** | retrospective |
| **Known at** | `as_of` 1 March after the input season |
| **How to use it** | Next season's share and still-playing chance as a prior for player-opportunity and fantasy projections (rule e: read the history, never refit). Seasons and snaps left for dynasty values and `career-snaps`. Snaps left's mean is scaled for the part of a season a survivor spends on a roster at every chained position and LS (`scaled`). It is then within about ±5% of what's seen at RB, WR, TE, OL, DL and LB, still +15% to +18% high at QB and DB, and +15% at K and P, which keep the unscaled life table (F146, SPOT_CHECK.md). **A known pattern:** below a 40% still-playing chance, players stay on a roster 10-18 points more often than forecast (F142). No walk-forward map fixes it (I200, killed), so read low chances as too low; it is left as is (the CEO, 2026-11-28: "leave it as a known pattern"). On the yardstick it adds nothing beside participation (F148), so don't add it to the crude forecaster. **Products show a star tag** (a top-5 PPR season at his position up to now, QB and RB) beside the number, as a story: stars are real beyond their play (F144), though the tag doesn't change the forecast (the CEO, 2026-11-28: "Products should show a start tag", read as "star tag"). Seasons left's q10-q90 are whole numbers: read them as a range, not an 80% interval |
| **Feeds** | player-opportunity, fantasy-projections, dynasty-values, career-snaps; a candidate for stabilization's next version (I203) |

## The CEO's answers (2026-11-28)

Word for word: "1; spot check snaps left in career for aging and wind bet for environment. 2; yes you can start the participation batch of ideas now. Yes those seasons left for kickers makes sense. Yes fix the still playing chance now. Products should show a start tag. 2025 vault should stay closed. ... No vetoes. Please proceed".

- **Kickers' seasons left:** agreed (football sanity above).
- **Fix the still-playing chance now (I200):** done in the build, and it failed. The pass rules are in `recal.py`'s header, written before each run; the results are in `build/i200.txt`.
  - **Isotonic pooled:** touch +0.54% (-0.10% to +1.23%), snap -0.45% (-0.76% to -0.17%).
  - **Platt per position:** touch -0.09%, snap -0.44% (clear).
  - **Isotonic below 0.4 only:** touch +0.37% (-0.05% to +0.97%), snap -0.10%, with DL -0.50% (clear).
  - The third version does bring every snap low tenth within 5 points.
  - The low tenths miss the same way before and after 2020's roster rules, but a map fit on earlier seasons doesn't carry to later ones. It moves the crowded tenths more than it fixes the thin ones.
  - The shipped chance stays (rule k), and I200 is killed.
- **Star tag:** products show it, as a story. Read as "star tag" (the message says "start tag"). If "start" was meant (start/sit), that belongs to fantasy-projections, not aging.
- **The 2025 vault stays closed.**
- **No vetoes** on decision 0056's calls 1-31. Calls 32-33 (the spot-check's scale, I200's recalibration) were made after the answer and are listed for the CEO.
- **The spot-check of snaps left:** in SPOT_CHECK.md. It changed what ships at three positions (QB, DB, LS), and left one question (below).

The follow-up answers, word for word: "Scale it at every position as a units fix." and "leave it as a known pattern." Merge approved once they are in ("yes you may merge").

- **The scale ships on the chain at every position** (call 32's exception to rule k, recorded so it can be reverted). K and P keep the unscaled life table; LS keeps the scaled one. History saved again as run `4118d457`.
- **The below-40% miss** is a known pattern (Where it misses, the interface card). I200 stays killed; nothing goes to `career-snaps` for it.

## Open questions for the CEO (after the spot-check, answered above)

1. **Snaps left's scale: everywhere, or only where it's clear?** The branch has rule k's way: QB, DB and LS scaled, the other 8 positions as before.
   - Why it matters: unscaled, a dynasty or career-snaps user who adds snaps up reads a mean 10-17% high at RB, WR, TE and OL.
   - Options:
     - **everywhere:** the bias falls to within ±5% at 6 of 11, and squared error ties at the other 8;
     - **only where clear:** rule k's tie goes to the simpler, unscaled forecast.
   - Claude's view: a units fix with a tie on squared error is a fair case for everywhere, but it's a departure from rule k, so it's your call.
2. **The still-playing chance below 40%:** no map fixes it out of sample. Leave it as a known pattern (F142, in the interface card), or route a model of low-chance players' exits (contract year, draft round) to career-snaps with I205?

## The first open questions (2026-11-27, answered above)


1. **Specialists:** the life table ships for kickers, punters and long snappers (about 5 seasons left at 26-31 for kickers, 3 after 32). Does that match your sense of kickers' careers, or should aging leave specialists out of seasons left?
2. **The still-playing chance below 40%** (F142): fix it now in this build (an hour, I200), or leave it for `career-snaps`?
3. **Stars are real but don't pay** (F144). Should fantasy and dynasty products show a star tag anyway, as a story beside the number?
4. **The vault:** it stays closed as you asked. Do you want to open it for aging before the merge, with the odds above, or keep it for later?
5. **Your spot-check:** which one? My suggestion is F146 (snaps left beats the life table by 32-45% but is biased high), because it's the most-used output and the one with a known flaw.

## At the merge (2026-11-28)

Merged into main on the CEO's yes ("1; yes you may merge. Scale it at every position as a units fix."), after the snaps-left spot-check and the scale shipped at every chained position (call 32). Status: done. History run 4118d457.
