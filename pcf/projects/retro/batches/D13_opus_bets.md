# Night batch D13, Opus's three dreams (I901, I905, I907): design calls, odds and pass rules

Written and committed **before any run** (2026-12-18, a session started by the build chat, the CEO's night run of D13). The tests are the ones in [`retro/dreams13/opus.md`](../dreams13/opus.md), used as written except where this file says so. The odds and sizes in the dream file are retro 13's and are what the retro scores, **except I901, whose claim and test are rewritten here** (retro 13: "rewrite on the offseason tight-end change"), so it carries new odds. Looked at before writing (no result read): the three dream entries, retro 13's blind scores, `IDEAS.md`, coaching-choices' code (`data.py`, `situation.py`, `card.py`), D12's shared frames, the column names of the play, roster and staff tables.

**Common.** Every script starts with `seal()`; every season stops at 2024 at the read (the 2025 vault stays closed). Reads come through `coaching_choices.data` and the gateway viewed at 2025-03-01. D12's cached plays (`interim/d12`) are read, never written; this batch's own caches go outside the repo's data folder. Copies: 19 of each (seed 20261218 + k). Intervals: 90%, clusters resampled (2,000 draws, fixed seeds). A tie goes to the simpler side. **W37:** each pass-rule test is first run on a world where a known effect is planted and on the same world with none; a null is only written "no" if the plant comes back at about its size, else "can't see effects under X".

---

## I901 (rewritten): a team's tight-end change before the season, against a new coach

**Why rewrite.** The dream's test used the second tight end's snap share *this* season as the cause of the change in 12-personnel rate. That share **is** 12 personnel (a second tight end on the field is what makes the personnel group), so the test was circular (retro 13's blind read, 2 of 6). The rewrite uses only what is known before week 1.

**Claim (rewritten).** **A team's change in 12-personnel rate (1 RB, 2 TE, 2 WR) from one season to the next follows the tight-end room it has in week 1, measured by what those tight ends did the year before, more than it follows a new head coach or a new offensive coordinator.**

**Design calls**

1. **Rows:** team-seasons 2017-2024 (the change from the season before; participation starts in 2016), 12-personnel rate on scrimmage pass and run plays with a personnel string (400+ such plays in both seasons). Rate from `personnel.offense_group`.
2. **Tight-end change, known before week 1.** Each tight end's *expected use* is last season's offensive-snap share: the sum over his games of `offense_pct`, divided by the season's games (16 before 2021, 17 after), at any team; a rookie or a tight end with no prior season is 0. For the team: this season's week-1 roster's top two tight ends' expected use (`te1_in`, `te2_in`) minus last season's top two actual (`te1_out`, `te2_out`, the team's own tight ends that season). The block is **two variables, ΔTE1 and ΔTE2**.
3. **Coach block:** a new head coach (opening head coach differs from last season's final one) and a new offensive coordinator (opening, `oc_changed` off, the name differs from last season's final). Two variables.
4. **Controls:** last season's 12 rate (mean reversion) and a season dummy.
5. **Measure:** the **partial R²** of each block: the R² gained by adding the block to a model that has the controls and the other block. The **gap** is TE's partial R² minus the coach block's. Interval: teams resampled (all their seasons together).
6. **Sanity (must hold or the test is void):** ΔTE2 predicts the *realized* second tight end's snap share this season (r above +0.30); this season's 12 rate is higher where the realized share is higher (the circular link, expected to be large; it is the reason the rewrite exists).
7. **Null:** 19 copies with the TE block's rows shuffled among team-seasons of the same season; the real TE partial R² must beat the best copy.
8. **W37:** plant +5 points of 12 rate on team-seasons with a new head coach or coordinator (on top of the real data's change, tight-end block left as real). The coach block must recover about +5 (4 to 6, in points of rate) and the TE block's partial R² must not rise by more than 0.02. Second plant: +3 points per sd of ΔTE2 on a world with the real ΔTE2 shuffled; the TE block must recover about +3.

**Pass rule (new, written now).** The TE block's partial R² exceeds the coach block's, **the gap's 90% interval lies above zero**, **and** the TE block beats the best of 19 copies. (The first half is the dream's rule, kept; the other two are the null and the sanity the rewrite needs.)

**Odds:** **40%** (the dream said 55% for a circular test; the honest one is harder and the dream's own evidence, F720 and the play-caller exploration, says coaches move little but not that rosters move much). Middle: TE block's partial R² 0.06, coach block's 0.02, gap +0.04 (80% -0.03 to +0.12). 20% that the coach block's own partial R² has an interval above zero.

**Home:** `participation` and `player-opportunity` if it pays (a roster-known predictor of the personnel mix, a feature, not a model).

---

## I905: fired coaches go for it

Used as written. Details the dream leaves open:

1. **Coach-seasons:** (team, head coach) stints 2006-2023 (the label needs the next season's staff, and 2024's next season is sealed). A stint needs **20+ go-or-kick fourth downs in weeks 1-9 and 20+ in weeks 10-18** (the closing weeks run to 17 before 2021). That drops coaches who left before week 10 (their firing is not "about to").
2. **Fired:** the team's next opening head coach is a different man (resignations and retirements are in the label, which makes it noisy; **sensitivity**: drop the retirements and step-asides I could name from memory: Cowher and Parcells 2006, Gibbs 2007, Dungy and Holmgren 2008, Coughlin 2015, Kubiak 2016, Arians 2018, Carroll 2023. These come from my memory, not a source, so the sensitivity is a reading, not the main test).
3. **Go rate over expected** from the league situation model fit on earlier seasons (`situation.walk`), averaged over each stint's fourth downs on go-or-kick calls. **Late rise** = weeks 10-18 minus weeks 1-9, in points.
4. **Test 1:** mean late rise, fired minus kept, with the stints resampled (90%). **Test 2:** a logit for being fired on win share and point margin per game, with and without the late rise, scored by leave-one-season-out log loss; the gain's interval comes from stints resampled.
5. **Null:** the fired label shuffled among stints in the same record band (five bands of win share), 19 copies; the real difference must beat the best copy.
6. **W37:** plant +5 points of late go rate on the fired stints (late fourth downs flipped from kick to go at random, so the rate rises by 5 points); Test 1 must come out about 5 above its unplanted value (3.5 to 6.5). Nothing planted must give the real, unplanted number.

**Pass rule (the dream's, kept):** the fired coaches' late rise is **+4 points or more** above the kept coaches' with the interval above zero, **and** the rise adds to the record's firing logit (log loss gain interval above zero).

**Odds:** both **12%**; the rise alone 30%; middle +2 points (80% -2 to +6). About 6 firings a year puts only ~100 fired stints into it, so a pass would be near the noise, and the interval says so.

---

## I907: how many seasons a coach trait needs

Used as written, with these definitions:

1. **Traits (per team-and-head-coach, season):** pass rate over expected, readability (pass or run), go rate over expected, fourth-down decision value (win-chance points per game, from coaching-choices' graded `decisions.parquet`, run `2f4aaa9e`). Mins as the card's: 200 pass-or-run and 30 fourth-down calls; half-season mins 100 and 15. Each trait is centred within its season.
2. **Reliability, k = 1:** the odd-week against even-week r of the trait for the same coach-season, stepped up by Spearman-Brown for two halves: ρ₁ = 2r/(1+r).
3. **Forecast for k seasons pooled:** ρ_k = kρ₁ / (1+(k-1)ρ₁). It is the carry the law expects between two pools of k seasons if the trait itself never moves.
4. **Seen carry at k:** the r between a coach's mean of k consecutive seasons and his mean of the next k seasons (the same team and head coach throughout), over all such windows; k = 1, 2, 3. k = 3 needs six seasons with one team and is reported only if there are 30+ windows. Interval: coaches resampled.
5. **Pass rule (the dream's, kept):** for **3 of the 4 traits**, |forecast − seen| ≤ 0.10 at **both** k = 1 and k = 2.
6. **Null:** 19 signal-free copies (every call redrawn from the situation model, so no coach effect); forecast and seen carry should both be near zero.
7. **W37:** plant a coach effect in the pass-or-run and fourth-down calls that is constant over a coach's seasons and carries **30% of the season-level spread** (true variance = 0.3/0.7 of the sampling variance). The law must forecast the seen carry within **0.05** at k = 1 and k = 2, averaged over 5 planted draws.

**Odds:** **60%** (dream file). Middle: |forecast − seen| averaging 0.06 (80% 0.02 to 0.15). The law assumes perfect stability, and coaches do move (F847), so the likeliest miss is a forecast above the seen carry. If it misses, the shortfall is itself the coach traits' drift and is reported as a number.

---

## Graduation and kill rules (all three)

- Graduate (flagged small if the effect repeats in under 6 of the test seasons): the pass rule holds, beats the copies, and the planted check recovered its plant.
- Kill: the pass rule fails with a planted check that recovers its plant.
- "Couldn't be tested": the planted check fails; the report says under what size an effect is invisible.
- Numbers: findings F912-F917, ideas I974-I976 only.
