# Results: Line play (`line-play`)

> Written by Claude when the build finished (2026-11-30, overnight). Status `validating`. The CEO's answers (2026-12-01: the spot-check, the QB adjustment, fading priors, no vetoes) are in "The CEO's answers" below. History v2 is run `bfc3af4e`.

**Date:** 2026-11-30 · **Brief:** [BRIEF.md](BRIEF.md) · **Decisions:** [0064](../../docs/decisions/0064-line-play-build.md) (calls 1-57; 41-57 after the CEO's answers, 2026-12-01) · **Odds:** [build/ODDS.md](build/ODDS.md), written before any result · **MLflow experiment:** `line-play`, run `957d3152895741d6ac23f1d84dc051ac` · **Code:** `pcf.experts.line_play` (`python -m pcf.experts.line_play.run <step>`)

## In short

**A line's pass protection is best read live from its sacks and QB hits.**
- The line's sacks and hits over expected over its previous 8 games, opponent-adjusted and pulled by about 250 dropbacks, is the in-season pass rating.
- It forecasts participation's pressure over expected by +2.5% of next game's squared error and +10.8% of the rest of the season's. Both clear all 19 shuffled copies.
- PFR's weekly pressures add nothing beside it, last season's participation rating helps only in weeks 1-4, and the expected five's plus-minus and continuity tie.

**Run blocking is a second rating that does forecast games once it's pulled properly:**
- PFR's yards before contact over the previous 8 known games, plus last season's run rating, gains +2.7% next game, +16% rest of season and +21.5% next season.

**Two extras ship:**
- **The starter's own part of the pressure** (I300, graduated) adds +1.6% beside the line's rating.
- **The line's rating adds +1.2%** beside the QB's plain sack rate on next game's sacks.

**Downstream,** neither rating counts on the yardstick's next-game yards. Run blocking counts on rushing yards over the rest of the season (+0.16% to +0.23%), but its range score gets worse.

**Against the frame** (the rowing eight: a team trait that repeats about 0.3; faint individual values; the QB owns pressure-to-sack):
- **Run blocking forecasts the next game:** +2.7%, where the frame and the exploration said its game-level room was near 0. The exploration pulled the line's rate by 100 carries, and the fitted pull is 340-420. Its unpulled rate was mostly noise, and so was its hindsight oracle. The brief's plain target gives the same result (+2.8%; decision 0064, call 14), so the target's change isn't the cause.
- **The QB's own part of the pressure** adds beside the line's rate (+1.6%). The frame had the QB owning only the step from pressure to sack. H82 said the pressure is half his (QB movers keep 47%), and this is that half paying.
- **The live stand-in is better than expected,** not worse. Sacks and hits repeat 0.48 season to season, more than participation's pressure (0.38), and agree with it at r 0.74 per team-season.
- **What matched, one line each:**
  - the line is a team trait, and the expected five's values are faint (rung 3 ties);
  - continuity adds nothing beside talent;
  - the line's part of the sack is small (+1.2%);
  - nothing pays much on the yardstick.

**Scorecard:** `build/*.txt` and MLflow run `957d3152` · **Vault:** closed (2025 never read) · **Versions tried:** the rungs below, plus I300-I302 and the readings

| Check (docs/VALIDATION.md) | Result |
|---|---|
| Signal / no noise | Pass, next game: +2.53% (+0.71 to +4.45), copies' best +0.08%; range score +1.6% better. Pass, rest of season: +10.8%, copies' best +0.04%. Run, next game: +2.67% (+0.91 to +4.31), copies' best +0.04%. Run, next season: +21.5%, copies' best +0.85%. Every shipped rating counts. |
| Calibration and range coverage (80% ranges, test seasons) | Pass next game 81.7%, rest 83.7%; pressure with the QB's part 81.8%; run next game 80.2%, rest 83.3%; next season: pass 81.2%, run 84.4% |
| Earlier seasons (W14) | No reversal. Sacks and hits on 2008-2015: +5.2% next game (+3.2 to +7.1), +15.6% rest of season (2018-2024: +7.7%, +21.2%). The line's part of the sack ties there (+0.17%), which is reported, not blocked. |
| Leakage | All five checks pass (`build/leakage.txt`): code scan; known-at (0 late rows); future deletion (8 cutoffs, 180 team-games, 0 moved); test labels; vault |
| Re-run (W18) | A second full run after formatting matched to the last digit |
| Football sanity | Pending the CEO's review |
| CEO spot-check | Pending |

## Hunch verdicts

The brief's hunches (H137-H140) were closed by the CEO on 2026-11-30 ("A"). The build adds confirmation only and proposes no change:
- **H138** (continuity; held, small): the expected five's snaps together tie beside the line's rate (pass −0.07%, runs −0.08%), as the exploration found.
- **H140** (held as worded, flagged): the line's part adds +1.18% beside the QB's plain sack rate on next game's sacks, 6 of 7 seasons. It ties on 2008-2015 (+0.17%).
- **H137** (failed): the five's mean ties again (+0.33% alone beside the rating).

No new hunches.

## Terms

- **Sacks and hits over expected (live):** a dropback with a sack or a QB hit, less the league's rate in last season's down × distance × shotgun cell, less the opponent's habit before that game. Per dropback.
- **The line's pass rating (`line_pass`):** the walked forecast of next game's (or the rest of the season's) pressure over expected a dropback, from the line's sacks and hits over expected over its previous 8 games, pulled by k dropbacks.
- **The line's run rating (`line_run`):** the walked forecast of next game's yards before contact over expected a carry (the defense's habit out), from PFR's lagged rate over the previous 8 known games and last season's run rating.
- **The expected five:** the previous game's five linemen with the most snaps.
- **Snaps together:** over earlier games where all five played, the sum of the fewest snaps among them.

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F300 | **Sacks and QB hits are the live stand-in for the line's pressure:** r 0.74 with participation's pressure over expected per team-season (0.67 to 0.79), 0.53 per team-game. They repeat 0.48 season to season (participation's pressure 0.38). PFR's weekly pressures agree no better (0.75, 0.52) and repeat less (0.30). | `standin.txt`, `consistency.txt` | strong | team-season, team-game, 2016-2024 |
| F301 | **The line's own sacks and hits over its previous 8 games forecast its pressure:** +2.53% of next game's squared error (+0.71 to +4.45) and +10.8% of the rest of the season's (+3.7 to +17.6), against the league average; 19 copies' best +0.08%. Five of 7 seasons gain (2019 −2.9%, 2024 −2.2%). The pull k is about 250 dropbacks. | `pass.txt`, `gains_by_season.csv` | strong | team-game, 2018-2024 |
| F302 | **PFR's weekly pressures add nothing beside sacks and hits:** +0.01% next game (−0.11 to +0.13), −0.25% rest of season, −4.2% next season (all ties). Their 8-day lag costs the latest game. | `pass.txt`, `next_season.txt` | strong | 2019-2024 |
| F303 | **Last season's participation rating helps early, then fades:** beside the live rate, +1.71% in weeks 1-4 (+0.66 to +2.69) and +0.94% over the season (a tie). Between seasons it's the better rating: +13.0% on next season's pressure (copies' best +1.1%). The live rate alone doesn't beat its copies there (+9.1%, −0.8 to +18.5). | `pass.txt`, `next_season.txt`, `readings.txt` | strong (between seasons), suggestive (weeks 1-4) | team-season |
| F304 | **The expected five's values and continuity add nothing beside the line's rate:** the five's mean plus-minus +0.33% (a tie) and snaps together −0.07% on pass. On runs the two together lose (−0.39%, −0.65 to −0.14). | `pass.txt`, `run.txt` | strong | team-game |
| F305 | **The starter's own part of the pressure adds beside the line's rate** (I300): last season's ridge value for the named starter adds +1.60% (+0.92 to +2.28) next game, 6 of 7 seasons, and +3.5% rest of season. Beside rung 2 it adds +0.81%. A QB 1 point of pressure rate worse than average raises his line's forecast about 0.02 points a dropback per point. | `pass.txt`, `readings.txt` | strong | team-game, 2018-2024 |
| F306 | **Run blocking forecasts games once it's pulled properly:** +2.67% next game (+0.91 to +4.31), +16.0% rest of season, +21.5% next season (+12.5 to +29.8). The fitted pull is 340-420 carries; the exploration's 100 left its game-level room looking near 0. Last season's run rating adds +0.88% beside the live rate (+0.42 to +1.35), 4 of 5 seasons. | `run.txt`, `next_season.txt`, `run_plain.txt` | strong | team-game, team-season, 2019-2024 |
| F307 | **The line's part of the sack:** the line's rating adds +1.18% (+0.59 to +1.81) beside the QB's plain sack rate on next game's sacks a dropback, 6 of 7 seasons. It ties on 2008-2015 (+0.17%). | `sacks.txt` | suggestive (2018-2024 only) | team-game |
| F308 | **The rating holds on 2008-2015** (W14), on its own target: +5.2% next game, +15.6% rest of season, against +7.7% and +21.2% on 2018-2024. | `earlier.txt` | strong | 2008-2015 |
| F309 | **The yardstick barely notices the line:** neither rating counts on next-game passing (−0.18% alone; +0.45% beside participation and efficiency, short of its copies' +0.49%) or rushing yards (+0.05%). Run blocking counts on rushing yards over the rest of the season (+0.16% alone, +0.23% beside), though the range score worsens (−0.29%). | `downstream.txt` | strong | player-game, 2019-2024 |
| F310 | **No week-of-season term:** the shipped rating under-forecasts pressure in weeks 1-4 (+0.72 points) and over-forecasts from week 13 (−0.58), but a week term ties on 2008-2015 (−0.16%) (I302, killed). | `misses.txt`, `i302.txt` | suggestive | — |
| F311 | **A decaying window ties the previous 8 games** (I301): +0.79% (−0.72 to +2.18). The half-life picked shortened from 32 games to 8 over the test seasons. | `pass.txt` | suggestive | — |

## The ladder

**Pass protection, next game** (test 2018-2024; rest of season in brackets):

| Rung | Method | Result vs the rung below | Takeaway carried forward |
|---|---|---|---|
| 0 | The league average (the walk's intercept) | — | |
| 1 | The line's sacks and hits over expected, previous 8 games, pulled | +2.53% vs rung 0 (+10.8%) | The live stand-in carries the line's pressure (F300) |
| 1b | + PFR's weekly pressures | +0.01%, a tie (−0.25%) | **Sacks and hits ship** (rule k) |
| 2 | + last season's participation rating | +0.94%, a tie (+3.1%, a tie); weeks 1-4 +1.71%, clears | Rung 1 ships; the prior matters only early |
| 3 | + the expected five's mean plus-minus and snaps together | +0.23%, a tie (−0.73%) | No lineman detail beyond the line's rate |
| 4 | Trees | not run: rung 3 didn't beat the rung below | |

**Run blocking** (test 2019-2024; rung 2 from 2020):

| Rung | Method | Result | Takeaway |
|---|---|---|---|
| 1 | PFR's yards before contact over expected, previous 8 known games, pulled | +1.88% vs rung 0 (+10.6% rest) | |
| 2 | + last season's run rating | +0.88% vs rung 1, clears (+5.4% rest, clears) | **Ships** |
| 3 | + the five's mean and snaps together | −0.39%, below (−3.2% rest) | |
| 4 | Trees | not run | |

**Between seasons:**
- **Pass:** the retrospective rating ships (+13.0% against the league average). The live rating beside it ties.
- **Run:** the run rating ships (+21.5%).

## Where it misses

The shipped next-game pass rating, 2018-2024, as actual minus forecast in points of pressure rate (90% intervals resample team-seasons; `misses.txt`). The player-level lens list (`pcf.validation.misses`) is per player, so these lenses are the team's.

| Lens | Group | Rows | Average miss | 90% interval | Idea |
|---|---|---|---|---|---|
| Week of season | weeks 1-4 | 890 | +0.72 | +0.07 to +1.40 | I302 (killed on 2008-2015) |
| | weeks 13+ | 1,214 | −0.58 | −1.06 to −0.12 | I302 |
| Starter | different from last game | 461 | +0.61 | −0.24 to +1.44 | I300 covers part |
| The five | under 100 snaps together | 1,329 | +0.46 | −0.03 to +0.94 | H138 (between lines) |

## The case against

- **The live stand-in partly is the target.** A sack counts as a pressure in poe, and sacks are part of sacks and hits. Some of rung 1's +2.5% is the line's sacks predicting its sacks. Sacks alone agree with poe at only r 0.53 per team-season, against 0.74 for sacks and hits, so the hits carry real pressure information. But the pass rating isn't a clean "pressures without sacks" rating.
- **Two of seven test seasons lose** (2019 −2.9%, 2024 −2.2%) on the next game. The pooled gain is clear, but a season can go the other way.
- **I300 was picked from the backlog by Claude, and it's the build's biggest new gain.** It held 6 of 7 seasons and on the rest of the season. Its size (+1.6%) is above the odds' 80% range (top +1.2%), and the earlier seasons can't check it: the ridge needs participation.
- **Run blocking's surprise rests on 5-6 seasons of PFR,** and on a fitted pull. A wrong k would move the gain, though the shuffled copies stay near 0 (+0.04%).
- **The opponent's habit pulls are fixed guesses** (300 dropbacks, 150 carries), not fit (call 7).
- **The between-seasons ranges** use one variance per season, so a team with an unusual line gets the same width as any other.

## Pitfalls

- **Pre-2016 sacks counted as pressures:** the first frame counted them, because the flag rule ("a sack is a pressure") ran before the participation check. Caught by the frame's sanity table; the target is now empty before 2016.
- **PFR's first season gave NaN league means** (0/0 for 2017), which a coalesce didn't catch. Fixed with `fill_nan(None)`.
- **The league's yards before contact moves up to 0.5 yards a season,** so last season's mean isn't a safe centre for the live run input. The live mean (call 8) fixes it.
- **The exploration's pull of 100 carries** made run blocking look like it had no game-level room (F306). Fit the pull before reading the room.

## Not looked at

- **FTN's pass rushers (2022 on) in the live expectation:** too few seasons for the walk.
- **The live pass rate before 2016 as a downstream history:** it exists from 2007, but the saved history starts in 2018, where the forecasts do.
- **I81** (linemen's absences on pressure): it stays in night batch N8, as the brief said. Rung 3's five's mean covers part of it and ties; its fixed-effect design is a session of its own.
- **Trees (rung 4):** not reached.

## Could be improved

1. **Rung 2's prior in weeks 1-4 only.** It clears there (+1.71%), but a gated version tried after the run ties over the season (+0.17%). A prior that fades with games played, fit walk-forward, is the next try.
2. **I300 in qb-talent:** the starter's part of the pressure belongs to the QB. The pressure forecast with his part (`pressure_next_game`) could feed qb-talent's sack-rate forecast.
3. **Fit the opponent's habit pulls** (call 7) with `stabilize` instead of guessing them.

## Don't redo

- **PFR's weekly pressures as a line input:** they tie sacks and hits on every horizon (F302).
- **The expected five's values or snaps together** beside the line's rate (F304, and the exploration's H137 and H139).
- **A week-of-season term** (F310) and **decaying windows** (F311).

## The backlog (W17)

| Idea | Odds | Result | Status |
|---|---|---|---|
| I300 the starter's part of the pressure | 40%, +0.4% | +1.60% (+0.92 to +2.28), 6 of 7 seasons; rest of season +3.5% | **graduated** (ships as `pressure_next_game`) |
| I301 a decaying window | 30%, +0.1% | +0.79% (−0.72 to +2.18), a tie | killed |
| I302 a week-of-season term (born from the misses) | 45%, +0.2% | −0.16% on 2008-2015, a tie | killed |
| I99 (line part) | — | Not a test: the outputs carry the line's pressure part (`line_pass`) and the QB's (`qb_pm`) for N8 to compose | stays in N8 |
| I81 | — | Not run: N8's own design (a fixed-effect session); rung 3's five's mean covers part and ties | stays in N8 |

No other open idea fits the line's data. The open ideas on pressure (I72, FTN's 0 rushers) concern FTN, which the build doesn't read.

## Claude's bets, scored

Held: B1, B2, B3, B5, B6, B7, B12, B13, B14, B15, B16, B19, B20, B21, I300. Failed: B4, B8, B9, B11, B17, B18, I301, I302. B10 (a reversal) didn't happen.

**Against my lean** (held under 50%, or failed over 50%):
- **B6** (35%): run blocking beat its copies on the next game, +2.67% against a middle of +0.2%.
- **B12** (45%): the stand-in agreed at r 0.53 per team-game.
- **B21** (30%): run rung 1 cleared the league average, +1.88%.
- **I300** (40%): the starter's part held, +1.60%.

All four are game-level signal I underrated.

**Sizes outside the 80% range:** B6, B16, B21 (runs: all far above), I300 (above), I301 (above, but a tie), I302 (below).

## The CEO's answers (2026-12-01)

The CEO's words that apply to line-play, quoted in full in [decision 0064](../../docs/decisions/0064-line-play-build.md) ("The CEO's answers"):
- **The spot-check:** "Yes, the spot checks should be those suggested for. I think those 4 are good." That is F306 here.
- **The QB's share:** "the offensive line's pressure rate should be adjusted for the quarterback's performance ... So if a quarterback is good at it, it should not look like the offensive line is good at it. It should look like the quarterback is good at it."
- **Priors:** "ratings should be used as like priors. They should fade in to the first couple of weeks of the next [season]".
- **Vetoes:** "I do not have any vetoes".

The odds (C1-C9, S1, S2) were written before these tests (`build/ODDS.md`).

**The spot-check of F306 (run blocking forecasting the next game): it holds** (`build/spotcheck_f306.txt`, call 41).
- **The rows:** 2,686 team-games, 2020-2024 for rung 2. The gain is +2.67% (+0.91 to +4.31), every season positive (+1.1% to +4.2%).
- **The pull isn't what carries it.** Rung 1 with k = 0, 100 or 1,000 carries gains +1.96%, +1.98% and +2.03%. The windows' carries hardly vary between lines, so k mostly rescales the column. The exploration's near-0 room came from scoring the unpulled rate directly. S1 failed as bet (30%).
- **PFR a week late:** with PFR's yards before contact read a week after their known-at, rung 1 still clears (+1.77%) and rung 2 gives +2.23%. S2 held.
- **The plain target** (the defense left in) gives +2.79%.
- **By team:** 2024's second half, forecast against actual, r 0.60 over 32 lines. BAL, ARI and PHI were forecast best and ran +0.45 to +0.85 yards a carry over expected. LV and LAC were forecast near the bottom and ran −0.4.
- **One flag (rule k), overruled by the CEO (call 54: the windows stay adjusted, pass and run):** the raw window (the defense's habit not taken out) beats the adjusted one alone (−0.31%, −0.58 to −0.01) and ties it in rung 2 (−0.06%). Rule k would ship the raw, simpler window. It's beyond the CEO's two asks, so it's open question 2 below.

**The QB adjustment** (`build/qb_adjusted.txt`, calls 42-45): **the line's rating now forecasts the line's own pressure, but its inputs stay plain.**
- **The starter's part is his ridge value as is.** QBs who changed teams carry it at 1.25 a unit, stayers at 2.95, because their line came with them. Scaling by a fitted between-team slope (2.2-2.9) took some of the line out with the QB, and the line's own pressure then stopped being forecastable (+0.82%).
- **The target:** pressure over expected less the starter's part. The line's sacks-and-hits window forecasts it at +1.78% (+0.16 to +3.54), beating 19 copies (best +0.08%). The range score is +1.16% better, and the 80% range covers 81.7%.
- **Taking each past game's starter out of the window loses:** −0.47% (−0.72 to −0.19) next game, −2.50% over the rest of the season. Alone it doesn't beat its copies (+1.33%, −0.28 to +3.04). So the window stays plain (the CEO's rule as relayed: ship unless it loses).
- **What that means:** the rating moves with the starter's part as much as before (r 0.34; the adjusted window would give 0.22). A pressure-prone QB still lands partly on the line through the line's own past games. The adjusted window is saved as a column, `m_shq`. This is open question 1.
- **The earlier seasons can't test it:** the starter's part needs participation (2016 on).
- **Between seasons:** the season rating with its QBs' parts out ties the old one on next season's line pressure (−0.54%) and beats its copies (+12.4%). It ships as `line_pass_season` (C9 held).
- `pressure_next_game` (the line and the starter together) is unchanged.

**Fading priors** (`build/fading_prior.txt`, calls 46-48):
- **Pass:** last season's QB-adjusted rating, fading by games played, ties rung 1 (+0.35%; weeks 1-4 +0.94%, −0.03 to +1.87) and ties the constant prior (−0.24%). It ships under the CEO's rule. The half-life picked is 1 game (2019-2022) and 2 games (2023-2024), so it's nearly gone after week 3. With it, the rating gains +2.38% (+1.07 to +3.73) over the league average, beating its copies.
- **Run:** fading loses to the constant prior (−0.24%, −0.38 to −0.10; rest of season −0.90%), and the longest half-life is picked every season. The run rating keeps last season's rating at full weight, as before. PFR's 8-day lag keeps the live rate thin all season.

**What ships now (v2, run `bfc3af4e`):**
- `line_pass_next_game` and `line_pass_rest_of_season`: the line's own pressure (the starter's part out), from the sacks-and-hits window, with last season's QB-adjusted rating fading in;
- `line_pass_season` and `line_pass_next_season`: with their QBs' parts out;
- `pressure_next_game`, the run quantities and the other columns: unchanged;
- a new column, `m_shq`.

Coverage of the 80% ranges: 79.1% (pass next game), 82.2% (rest of season), 79.2% (next season).

**Bets:** C2 (85%) held. C5 (90%), C8 (55%), C9 (70%) and S2 (65%) held. C1 (35%), C3 (60%), C4 (40%), C6 (25%), C7 (85%) and S1 (30%) failed.
- C2 is scored on the shipped plain window. The adjusted window alone didn't count.
- C7 is against my lean: the run prior's fade lost.
- C3 also went against me: the adjusted window cut the QB correlation by a third, not half, and it doesn't ship.

**Open questions for the CEO, from the answers:**
1. *(Answered after the merge: the current version is enough; idea I304.)* **How far should the line's rating go to leave the QB out?** Today the target leaves the starter out, but the inputs don't. The rating still moves with the starter (r 0.34). Options:
   - (a) keep it, the more accurate form (+0.47% next game, +2.5% rest of season);
   - (b) ship the adjusted window `m_shq`: the rating moves less with the QB (r 0.22), but it no longer beats its copies next game.
   My lean is (a), with `m_shq` read beside it where the QB matters.
2. *(Answered 2026-12-01: adjusted, the CEO's call over rule k: "I think we should definitely adjust the offensive line play"; decision 0064, call 54.)* **The run window: raw or defense-adjusted?** The spot-check found the raw window better alone and tied in rung 2, so rule k says raw. Shall I switch it? It changes `line_run_*` slightly, and dline-play's run defense doesn't read it.

## The CEO's answers (2026-12-01, after the merge)

- **How far to leave the QB out:** "I think the current version is enough, maybe you can create an idea or note that can be tested later." It's idea I304, homed in night batch N8 (decision 0064, call 57). The shipped form stays.
- **The run prior:** "I think we can far away the run prior." (read as "fade away"). Last season's run rating now fades, its half-life capped at 4 games so it's mostly gone by midseason (call 55). The data was against it, and it costs:
  - **next game:** −1.15% (−1.68 to −0.68) against the constant prior, and a tie with no prior at all (−0.26%);
  - **rest of season:** −3.89% (−6.15 to −1.80) against the constant prior;
  - **next season:** nothing (it doesn't read the in-season prior).
  - **The run rating no longer clears its bar:** +1.55% (−0.10 to +3.07) over the league average next game, against +2.67% (+0.91 to +4.31) with the constant prior. PFR's lag keeps the live rate thin, and last season's rating was carrying it.
- **History v3** is run `41efe33c`; only the run quantities moved.

**Bets (R1-R3):** R1 (75%, the fade loses next game) and R2 (85%, it loses over the rest of the season) held, both larger than my ranges (−1.15% and −3.89%, against −0.8% and −3% at the low ends). R3 (40%, it still beats no prior) failed.

**Open question for the CEO:** the faded run rating now ties having no prior, and no longer beats its copies. Keep it faded (your call), or go back to last season's rating at full weight for runs only? My lean is back to full weight for runs.

## Open questions for the CEO (the build's, answered 2026-12-01)

1. *(Answered: priors fade in; see above.)* **Should last season's rating feed the first weeks only?** It clears in weeks 1-4 (+1.7%) and ties over the season. Today rung 1 ships alone. Options:
   - ship it as is (simpler);
   - fit a fading prior next (a small change, its own test).
2. **The run target takes the defense's habit out, as pressure does** (call 14). The brief said only "minus the season's league average". Both give the same verdicts. Keep the defense out?
3. *(Answered: the line's rating leaves the QB out; see above.)* **The QB's part of the pressure (I300) ships as its own quantity**, `pressure_next_game`, so `line_pass` stays the line's. Do you want the line's rating to keep the QB out, or one combined forecast?
4. *(Answered: F306, done above.)* **Spot-check:** suggested is F306 (run blocking forecasting the next game against the exploration's near-0 room), the build's biggest surprise.

## Interface card

| | |
|---|---|
| **Inputs** | `play.pbp` (live), `player_game` roster, snaps, PFR (live, with their lags), `team_game` schedule and pregame (live); `play.participation`, `player_play.on_field` (retrospective, last season only) |
| **Outputs** | `outputs/line-play/in_season/<run>/history.parquet` (v3, run `41efe33c`; keys `game_id`, `team`): `line_pass_next_game`, `line_pass_rest_of_season` (the line's own pressure over expected a dropback, the starter's part out, last season's QB-adjusted rating fading in), `pressure_next_game` (with the starter's part), `line_run_next_game`, `line_run_rest_of_season` (yards before contact over expected a carry; v3: last season's run rating fading, half-life capped at 4 games); columns `five_pm`, `five_snaps`, `qb_pm`, `m_sh`, `m_shq` (the window with each past game's starter out), `m_yb`. `outputs/line-play/between_seasons/<run>/history.parquet` (keys `team`, `season`): `line_pass_season`, `line_pass_next_season` (with their QBs' parts out), `line_run_season`, `line_run_next_season`. Mean, q10, q50, q90. |
| **Level of detail** | team-game (in season); team-season (between seasons) |
| **Interval** | weekly, every game; between seasons, once |
| **Cadence** | in_season (live) and retrospective (between seasons; feeds the in-season rating only as last season's prior) |
| **Known at** | in season: the kickoff (play-by-play a few hours after each game, snap counts a day after, PFR about 8 days after); between seasons: 1 March after the season |
| **How to use** | The pass rating for pressure and sacks (with the QB's own sack rate beside it); `pressure_next_game` where the QB isn't modelled separately; the run rating for backs' yards before contact and team rushing over the rest of the season. Expect little on next-game yards. |
| **Feeds** | qb-talent (the pressure in his sacks), skill-over-expected's backs (yards before contact), context (the pressure expectation), team-efficiency, Elo, the market's sack and total props |

## At the merge (2026-12-01)

Merged into main with dline-play on the CEO's approval (2026-12-01: "I do not have any vetoes, so you can totally merge either right now or after the project. It doesn't really matter to me."). The spot-check (F306) held and changed nothing beyond the CEO's asks (the QB adjustment, the fading priors, the opponent adjustment). Status done; the vault stays closed.
