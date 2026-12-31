# Results: play-caller v1 (`play-caller`)

**Date:** 2026-12-31 · **Brief:** [BRIEF.md](BRIEF.md) · **Rules written before scoring:** [BUILD_BETS.md](BUILD_BETS.md) · **MLflow:** the build's own store, `data/outputs/play-caller/mlflow`, run `94c5ef9e515f4540b66d7cf6845a1778` · **Champion:** none (nothing beat the baseline)

## In short

Adding the head coach's and coordinator's histories **does not beat the unit's own last season** on the whole set of calls, on either side, so both sides ship the baseline and every habit share is labelled **"no signal"**. One narrower claim passed as run, and just misses with a staff-table error corrected (the review): **a defense's blitz rate is better forecast from its coordinator's earlier seasons than from the team's last season** (11% less squared error; 16% after a coordinator change). The review found that the gain after a change comes from dropping the old coordinator's number, not from knowing the new one's.

The "no signal" labels come from a flaw in the label rule as much as from the football. **The flaw was found using fake coaches only, before any real score.** A habit share is one weight divided by the sum of two; with fake coaches both weights are near zero and the ratio lands anywhere from 0 to 1. No real share could ever stand outside that range on the two cheap rungs.

**Against the frame** (the brief's "What we expect"):
- **Bigger than expected:** the blitz-rate card. Expected +0.4% on all seasons and +1.6% after a coordinator change; got +11% and +16%.
- **As expected:** the shares (offense 0.32 against 0.3 to 0.4; defense 0.91 against 0.75 to 0.8), a blend that beats last season by little or nothing, and weak or no signal for "who calls".

| Check | Result |
|---|---|
| Beats the baseline | No rung does, either side. The blitz-rate card (I892) does |
| Range coverage (80% ranges) | Offense 79% to 82% of outcomes inside (R0, R1); defense 74% |
| Leakage | Forecasts move by 0 when later seasons are deleted or the target season is scrambled |
| Planted-effect gate | R1 passes both sides; R2 and R3 fail both sides |
| Football sanity (CEO review) | Not done |
| CEO spot-check | Not done |

**Vault:** not opened. **Versions scored:** 1. The first two score runs crashed (a blitz split with too few seasons to fit; rows with no team). The first had already printed the offense ladder. Neither fix touched a rule or the ladder's numbers.

## The ladder

Gain is the cut in squared error against the rung named, with the 90% interval, walk-forward on 2019-2024. Positive is better.

| Rung | Offense (31 unit-seasons) | Defense (43) | Takeaway |
|---|---|---|---|
| R0, own last season | ships | ships | The floor |
| R1, fixed blend, against R0 | +0.7% (-8 to +8) | +1.1% (-9 to +9); does not beat its shuffled copies | A tie. Not shipped |
| R2, per-unit share, against R1 | +5.6% (-7 to +16) | +0.3% (-2 to +2) | A tie, and failed the planted gate |
| R3, latent class, against R2 | -0.1% (-5 to +7) | +2.6% (-1 to +7) | A tie, and failed the planted gate |

**Earlier seasons** (2012-2018): R1 against R0 is +11% (-11 to +31; 16 unit-seasons) on offense and -0.3% (-6 to +6; 66) on defense. No reversal. The blitz and box measures can't be fit before 2019 (no earlier charted seasons).

**Read the ties as "can't tell".** Using only earlier seasons leaves 31 and 43 test unit-seasons. An effect of the size the brief expected would be found about 1 time in 10 on offense and 1 in 40 on defense.

**Gains per season** (% cut in squared error):

| Comparison | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|
| Offense R1 over R0 | +11 | -31 | -20 | +18 | +3 | 0 |
| Defense R1 over R0 | -1 | -3 | +2 | +7 | +8 | +5 |
| Offense R2 over R0 | +5 | -20 | -13 | +7 | +7 | +14 |
| Defense R2 over R0 | -1 | -2 | +6 | +1 | +6 | +3 |
| Coordinator blitz card over team | 0 | +1 | +11 | +18 | +26 | +4 |

The blitz-card gain is mostly 2021 to 2023. In 2019 the two forecasts were identical.

## Findings

| # | Finding | Evidence | Confidence | Applies to |
|---|---|---|---|---|
| F2040 | A blend of the head coach's and coordinator's histories ties the unit's own last season on its calls | Offense +0.7% (-8 to +8), defense +1.1% (-9 to +9), with low power | weak (a tie) | Calls, 2019-2024 |
| F2041 | A defense's blitz rate over expected is better forecast from its coordinator's earlier seasons than from the team's last season or the head coach's seasons | Over the team +11% (1 to 19; 160 unit-seasons; no earlier season means the league average), after a coordinator change +16% (0.2 to 27; 48), over the head coach +13% (1 to 22). Best of 19 shuffled cards +2% | suggestive (three seasons carry it) | Defense, blitz, 2019-2024 |
| F2042 | F2041 weakens to a tie when the coordinator's card is cut to other teams, so how much is the man and how much continuity isn't settled | Other teams only, against the team: +5% (-1 to +11). The full card still beats the team's own long history by 15% (5 to 22), and that long history is worse than last season (-4%) | suggestive (checked after the score) | Same |
| F2043 | An offense's calls carry less from one season to the next under a new head coach than under a new offensive coordinator | Pass rate over expected, season-to-season r: new head coach 0.14, new coordinator 0.53, both kept 0.50. Averaged with readability the gap is +0.23 (0.07 to 0.38) | suggestive (readability alone ties) | Offense, 2006-2024 |
| F2044 | A share made from two fitted weights can't be labelled: fake coaches give any value from 0 to 1 | R1 fake-coach band 0.00 to 1.00 both sides; 62% of offense draws and 33% of defense draws have no defined share | strong (method) | R1 and R2 |
| F2045 | The calls don't say who calls the plays | The latent class recovers 0.29 (offense) and 0.06 (defense) of a planted 0.50 difference. Under defensive head coaches the offense reads 0.39 "coordinator-called", short of the 0.70 asked | strong (as a limit of this data) | Both sides |
| F2046 | The coordinator blitz card adds nothing that counts to the forecast of a team's yards | +0.26% of squared error (-0.07 to +0.63) | suggestive | Next game, 2019-2024 |

## The review (the build chat, 2026-12-31, after the score)

**I892 no longer holds, by a hair.** The staff table names Vic Fangio as Miami's 2022 defensive coordinator; it was Josh Boyer (the table's own end-of-season column says so, and Fangio came in 2023). With that one row corrected (`review_staff_fix.py`), the card beats the team's last season by +11.4% (0.1 to 20.5) but the head coach's by +12.9% (**-0.6** to 23.1), and the rule needs both above zero. It is the only defensive row from 2006 to 2024 where the opening and final names disagree with no change marked. The numbers outside the review sections come from the first run, on the uncorrected table.

What the gain means is also narrower than "the coordinator brings his blitz with him" (`review_checks.py`, uncorrected table; the corrected one reads the same within 4 points except where noted below):

| Forecast of next season's blitz rate | All (160) | Coordinator stayed (112) | New coordinator (48) |
|---|---|---|---|
| Coordinator card over the team's last season | +11% (1 to 19) | +6% (0 to 12) | +16% (0 to 27) |
| **No card: only trust last season less when the coordinator is new** | +5% (-2 to +11) | -6% (-11 to -1) | **+16% (6 to 24)** |
| Coordinator card over that simple rule | +6% (-3 to +14) | +11% (6 to 17) | 0% (-18 to +14) |
| The league's average over the team's last season | -28% | -81% | **+23% (6 to 35)** |

- **After a change, the gain is forgetting the old coordinator, not knowing the new one.** The team's last season is then worse than the league's average, and the fitted card gives it a smaller weight. The card adds nothing beyond that.
- **Whether a coordinator brings his blitz rate to a new team can't be told:** 18 cases on 2019-2024, card over the simple rule +2% (-36 to +21).
- **When he stays, his own several seasons beat last season alone by about 6%** (4%, -2 to +11, with Miami corrected)**.** The simple rule loses there, because its slope for coordinators who stayed is fit on few early seasons.

### The rerun on the corrected table (2026-12-31)

The CEO had the Miami 2022 row corrected, in the table and in its builder. The whole build was rerun: run `56813cbfae3d4e1d8ddee6cf9dc92662` replaces `94c5ef9e515f4540b66d7cf6845a1778`. **No verdict changes.**

- **The ladder and the gate are the same** past rounding (offense +0.7%, defense +1.1%; no rung passes), and every habit share is still "no signal". Defense's R1 share is 0.89 (0.73 to 1.00), was 0.91; R3's 0.75, was 0.79.
- **I892 still just misses.** Over the team's last season +11.6% (0.5 to 20.7), over the head coach +13.1% (**-0.3** to 23.2), with 100,000 resamples. The build's own 1,000 resamples put that lower end at +0.1, which would pass; over 40 seeds of 2,000 resamples it is above zero in 8. The finer interval decides.
- **After a coordinator change** the card still adds nothing to the simple rule: 0% (-19 to +16).
- **The yards forecast** still doesn't count: +0.27% of squared error (-0.06 to +0.63).

## The habit shares (description only)

One fit over all seasons, the coordinator's share from 0 to 1, 80% interval. All labelled **no signal**; 214 offensive and 237 defensive unit-seasons are testable, 295 and 287 are not (a man has no history elsewhere).

| Side | Share (R1) | Fake-coach band | R3's share and band |
|---|---|---|---|
| Offense | 0.32 (0.13 to 0.48) | 0.00 to 1.00 | 0.35 (0.27 to 0.44), band 0.52 to 0.63 |
| Defense | 0.91 (0.74 to 1.00) | 0.00 to 1.00 | 0.79 (0.64 to 0.94), band 0.43 to 0.66 |

R3's offense share sits below its band, but R3 failed the gate, so it is still "no signal". With earlier-season histories only, the R1 defense share is 0.62, not 0.91: the 0.91 is the less stable number.

**"Who calls" is not shipped** in the outputs (the CEO's rule: only if its label isn't "no signal").

**The defensive coach card is unchanged.** No label is strong.

## The backlog

| Idea | Result |
|---|---|
| I892, blitz rate belongs to the coordinator | Held as run (F2041); **just misses** with Miami 2022 corrected (the review) |
| I893, coordinator's share smaller under offensive head coaches | The sign matches (0.00 against 0.21), so the written rule is met. **Not to be leaned on:** 18 and 4 unit-seasons, from a rung that failed its gate |
| I894, offense carries less through a new head coach | **Held** (F2043) |
| Yardstick read of the blitz card | Doesn't count (F2046), as expected. Report only |
| H262 re-read (no new verdict) | 27% (16% to 46%) of 67 offensive coordinators called most of their seasons, as this stand-in reads it. Reads **no signal** |
| H264 re-read (no new verdict) | The defensive coordinator's share is 0.79 under head coaches the CEO labelled offensive (57) and 0.82 under defensive ones (22). Reads **no signal** |

**Not run:** I782 (needs the simulator's pass-or-run harness), I780, I781, I783 (coaching-choices' policy rungs, home `game-simulator`), I419 (efficiency, not calls; N21), I411 and I382 (team-strength's walk; N21), I786b and I789b (N23).

## Where it misses

The shared miss lenses were **not run**: nothing beat the baseline, and no scorecard is saved at this grain. By measure instead:
- **Offense R1:** pass rate over expected -2%, readability 0%, shotgun +10%, no-huddle -8%, fourth-down go +5% (0.4 to 10, the only interval above zero, one of eight offense and defense measures looked at).
- **Defense R1 on 5 charted unit-seasons:** blitz +39%, box count -530%. Five is too few to read; box count is a warning against pooling weights across measures.
- **Untestable units** (first-time coordinators and head coaches) are more than half of all unit-seasons and get no share.

## The case against

- **The blitz result may be staff continuity rather than the man.** A coordinator's card includes his seasons with this team, and cut to other teams it ties (+5%, -1 to +11). After a change only 1 of 44 new coordinators had been at the team before, so there the two cards are nearly the same and the drop (16% to 6%) comes from the fitted weight, which is learned mostly from coordinators who stayed. 23 of those 44 had no earlier season at all.
- **It is carried by 2021 to 2023**, and the charting source changes in 2023. z-scoring within a season handles the league's level, not a change in how blitzes are charted by team.
- **It is bigger than planned by a lot.** Planted tests found a +5% gain only 30% of the time, so an observed +11% is likely to be an overstatement of the true size.
- **The defense may be roster:** a new coordinator often brings new players.
- **Eight or so comparisons were read;** one or two intervals clearing zero by chance wouldn't be strange. I892 was named first and beats every shuffled copy.

## Pitfalls

- **A ratio of near-zero weights is not a measure.** Run the label rule on fake data before writing it into a brief.
- **A fake coach must be handed history the way a real one is:** leaving the receiving team's seasons in gave a false slope of +0.11.
- **The brief's sample sizes (204, 221) were for all seasons.** A forecast from earlier seasons only leaves 31 and 43. Count the walk-forward rows before setting odds.
- **Game ids keep old franchise codes** (OAK, SD, STL); the team column doesn't.

## Not looked at

The miss lenses; how consistent a share is from season to season; a hand list of play-callers (version two); any 2025 data; any betting use.

## Could be improved

1. **A later version's rule, not applied to this run:** replace the ratio with the difference of the two weights (coordinator minus head coach), which is near zero with fake coaches and has a band that can be beaten. Or label on the forecast's gain first and give a share only where the weights sum well above zero.
2. Split F2041 by how long the coordinator has been with the team (I2121).
3. More testable rows: let a man's history include seasons shared with the other man, flagged.

## Don't redo

- The same blend over all calls pooled, with these 31 and 43 test rows: it can't see the effect.
- A share label built from a ratio of weights.
- The latent class for "who calls" on free data.

## Terms

As in the brief. Added: **coordinator blitz card:** the defensive coordinator's blitz rate over expected from his earlier seasons, at any team, pulled toward the league when thin.

## Interface card

| | |
|---|---|
| **Inputs** | `interim/coordinators`, `game.schedule`, `play.pbp` and `play.participation` through the gateway; coaching-choices' situation model |
| **Outputs** | `outputs/play-caller/<run_id>/`: `shares.parquet` (season, team, unit, hc, coordinator, method, share_coordinator, q10, q90, label, thin_flag), `history.parquet` (walk-forward forecasts, mean, q10, q50, q90, train_end), `gains.parquet` (per test season), `gate.json`, `summary.json`, `checks.txt` |
| **Level of detail** | Unit-season: team, season, offense or defense |
| **Interval** | 80% per share and per forecast |
| **Cadence** | retrospective |
| **Known at** | March after the season. The staff table is prose written afterwards; no row is a live feature |
| **How to use it** | Don't read a share as a finding: every one is "no signal". No card is re-keyed. The blitz result (F2041) is a finding for a later build, not a saved output |
| **Feeds** | Nothing yet |

## Open questions for the CEO

1. **Should the defensive coach card forecast blitz rate from the coordinator's seasons?** The brief's rule (re-key only on a strong label) says no. The blitz-rate result alone says it would help. The review's answer: no. After a change the card adds nothing over simply forgetting last season; test that simpler rule instead (I2122).
2. **Is a version two worth it,** with the changed share and the hand list of known play-callers (I895)?
