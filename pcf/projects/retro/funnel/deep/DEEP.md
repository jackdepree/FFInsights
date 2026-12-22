# Funnel deep dive (Sonnet 5.5): DEEP.md

Stages used: `haiku` (2019-2020) and `sonnet` (2021-2022) only. `final`, `final/`, `outcomes.parquet`, raw data and anything from 2023 on were never opened. Everything below is a gain over the shipped forecast of next week's targets and carries (RB/WR/TE), in percent of its squared error removed, 98% interval from resampled weeks unless said.

## The answer in five lines

1. **The "play discount" is not football.** The scorer fits its line on 2016-(s-1), and the shipped forecast is empty in 2016, so every column built from it is 0 in a fifth of the training rows. The discount only repairs those rows. It does nothing alone (haiku -0.02, sonnet +0.02) and the same +1% comes from the shipped forecast as a plain extra column (+1.12 / +1.21) or from fitting from 2017 (the discount then gives -0.04 / +0.03).
2. **The two leads do not hold.** The room kernel (+0.35 on 2021-22, -0.00 on 2019-20) is carried by 2021 and about ten running backs: leave the ten out and it is -0.07. The shrunk position mix (+0.16 / +0.06) is a small target gain for TE and RB targets that does not survive the by-player check either. Both are ties on the pooled four seasons and are dropped.
3. **The smallest set is three pieces**: the carry pie among those likely to play, the position-mix target pie, and the shipped forecast as its own column. Haiku +4.00 (2.80 to 5.11), sonnet +4.16 (3.22 to 5.09); targets +0.98 / +0.48, carries +5.49 / +5.70. It beats the shipped forecast in both pairs of seasons, in 2021 and 2022 and in 2019 and 2020 separately.
4. **The gain is mostly the carry pie for running backs** (RB carries +5.6 to +6.1, WR and TE carries about 0). The carry split ("c_act") adds +0.64 on haiku but only +0.27 on sonnet, and by player it rests on about ten backs, so it stays a borderline fourth piece (candidate 2), not part of the smallest set.
5. **Most of this is a repair of the scorer's training window**, so how much of it carries to 2023-2024, where 2016 is a smaller share of the training rows, is what the final read will show. I could not settle that without the final seasons. Candidate 3 is built to test exactly that.

## Why each piece works, and the test that shows it

| Piece | What it is | Test | Verdict |
|---|---|---|---|
| Shipped as its own column | `t_ship`, `c_ship` | Beside the base: +1.12 haiku / +1.21 sonnet, and it absorbs the discount (discount beside base+ship: -0.02 / +0.01). Shipped squared +0.58. A hash-split null of the same column: +0.01. Fitting from 2017: +0.12. | Repairs the empty 2016 rows. Needs no chance-to-play. |
| Carry pie (`c_pie`) | shipped carries / team sum of shipped carries x chance to play, x team carries forecast | Without chance to play in it: +2.62 (vs +4.00). With his own chance set to 1: +4.22. Team carries forecast alone, no split: +1.15 (about the same as no pie at all, +1.16). | The split of the team's carries is the gain; chance to play helps it a little. Nearly all of it is RB. |
| Position-mix pie (`t_pos`) | the team's recent target mix by position, spread over the position's players by shipped targets | Without it: +3.31 (vs +4.00). Replaced by a plain target pie: +3.47. Without chance to play: +3.66. | Targets only; small (+0.7 on haiku), WR and TE. |
| Carry split by usual share (`c_act`) | his usual carry share x chance to play | +0.64 haiku, +0.27 sonnet (tie). Pooled +0.45 (0.15 to 0.78) but with players resampled too, -0.12 to +0.99; leave the ten helping most out: +0.05. | Fragile. |
| Dropped: goal-line carries, sharp pie, per-snap rates, rank share, the play discount | | Increments in the full stack on haiku: -0.04, 0.00, -0.10, +0.03, +0.03. | Ties or worse; the discount and the shipped column substitute for each other and the column wins on simplicity. |

Explanations tested for the discount (all on haiku first, then sonnet): "plays fewer snaps when in doubt" (refuted: the weight is negative and actual/shipped is about 1 across chance-to-play bins), "the shipped forecast misuses p_active" (no: the discount adds nothing beside the shipped forecast alone, and the base is calibrated), "it separates fringe from regulars by usual snap share" (usual snap share gets half, +0.38 / +0.58, and adds nothing beside p_snap), "the injury report alone does as well" (-0.07 / -0.14). p_active, p_snap and snap_hat each give a version of it (+1.07, +0.99, +0.55), in proportion to how close to 1 the multiplier is, which fits the repair story, not a football one.

## The smallest set

Candidate 1: carry pie, position-mix pie, shipped column (4 columns). Versus the shipped forecast, no `--beside`.

| | targets | carries | both |
|---|---|---|---|
| haiku 2019-2020 | +0.98 | +5.49 | **+4.00** (2.80 to 5.11) |
| 2019 | +0.95 | +5.29 | +3.74 |
| 2020 | +1.01 | +5.66 | +4.24 |
| RB / WR / TE (haiku) | +1.65 / +0.70 / +1.19 | +5.57 / +0.96 / -0.51 | +5.81 / +0.70 / +1.17 |
| sonnet 2021-2022 | +0.48 | +5.70 | **+4.16** (3.22 to 5.09) |

Both shuffled-copy checks beat 19 of 19. With players resampled too, haiku is +4.00 (2.49 to 5.73). Leaving out the ten players who help most: +2.69 haiku, so the gain is spread, not carried by a few. 2021 is above 2022 on the sonnet pair (5-piece set: +5.14 vs +3.59).

Piece increments inside the 4-piece set (haiku): carry pie +2.88, shipped +3.54, position mix +0.71. Dropping any one loses a clear amount, so none is a tie.

## Who carries it

- By position: running-back carries (about 85-95% of the saving). WR carries and TE carries are noise-sized (TE carries on sonnet +11.7 is noise-sized; WR carries negative on sonnet in the fuller set).
- By season: both pairs, 2021 > 2022, 2019 and 2020 about equal.
- By player: the smallest set holds with ten helpers removed (+2.69 / +2.40 of ~+4). The fuller set's carry split does not (leave-ten-out +0.05).
- Planted-effect check (`plant_check.py`, `out/plant_check.txt`): nothing planted gives 0; a broad 1% effect is found and survives leave-ten-out; a 1% effect sitting in five players is found by the weeks-only interval (0.19 to 0.49) but gone with ten left out (0.00) and the two-way interval widens (0.03 to 0.79). So the by-player tools tell broad from concentrated effects, and they say the kernel and the carry split look concentrated.

## What was dropped, and why

Room kernel and shrunk position mix (ties, concentrated); play discount (the shipped column replaces it, simpler, needs no p); goal-line carries, sharp pie, per-snap rates, rank share (ties or worse); target-side split by usual share ("v3", +0.14, -0.03 to +0.31: a tie); v1 (kernel over games with the current team only: about half, adds nothing beside the kernel); v2 (16-week mix: not equivalent, +0.08 / +0.06); and the 12-version budget is only partly used.

## Versions tried (budget 12) and reads

Changed versions with their reason written before the score: v1 same-team kernel, v2 16-week mix, v3 target-side split, v5 pies filled with the last-eight mean where shipped is empty (haiku +4.29), v5b the same with only carry pie and position mix (haiku +3.69, sonnet +3.98). That is 5 of 12. The step-1 controls (x1 to x8: play-discount variants, flags, shapes, ablations of the pies) are explanations tested, not tries toward the improvement budget; none was tuned on a score. No grid over constants.
Reads of 2021-2022: **31 sonnet scores logged in `deep/reads.jsonl`**, plus the scorer's runs of the candidates on haiku only. Everything else was decided on 2019-2020 first. 2023 on was never read.

Step 5 finding: the fix of the root cause (v5b: fill 2016 with last-eight means, no shipped column) gets most of the gain (+3.69 / +3.98) and the shipped column adds a further +0.25 (0.15 to 0.35) haiku / +0.20 (0.11 to 0.31) sonnet. So the repair is real and the column is a better repair than the fill.

## The case against

- The headline is a repair, not a discovery: it says the scorer's line was mis-trained on a year of empty columns. If the final read fits with 2016 as a smaller share (2023-2024 train on 2016-2022), the repair shrinks. I expect the haiku/sonnet +4% to land nearer +2 to +3 there; I could not check it.
- Candidate 1's gain is nearly all RB carries (+5.6 to +6.1); the targets side is +0.5 to +1.0, and WR/TE carries are zero. A real gain for backs and a small one for pass catchers.
- The seasons 2021-2022 were read about 30 times. Choices between ties (dropping the kernel, mix, carry split, the discount) were mine and were judged on pooled intervals and by-player cuts, not pre-registered. The two leads' by-player failure is a statement about the two seasons I could see.
- 2019-2020 are two small seasons; the data are on the same disk; the baseline line is refit each season.
- The smallest-set rule (a piece must help in sign on both pairs) is my own reading of "a piece must help on both pairs of seasons in sign": the carry split passes in sign but is a tie in size, so I called it borderline.

## Candidates (frozen, one file each, each returns extra columns)

1. `cand1_carrypie_posmix_ship.py`: simplest. Carry pie, position-mix pie, shipped targets and carries as columns. Haiku +4.00 / sonnet +4.16.
2. `cand2_plus_carry_split.py`: candidate 1 plus the carry split by usual share. Haiku +4.62 (3.08 to 6.11), sonnet +4.42. Take it only if the final read shows the carry split beating candidate 1 beside it (`--beside cand1_...`); on my reads it is a tie.
3. `cand3_filled_no_ship.py`: a test of the explanation, not a bet. Carry pie and position-mix pie with the last-eight mean standing in where the shipped forecast is empty, no shipped column. Haiku +3.69 / sonnet +3.98. If the repair story is right, candidates 1 and 3 should be close and both should shrink toward 2023-2024; if candidate 1 stays at +4 there, the gain is real football and not a training-window artifact.
The room kernel and the shrunk position mix are not candidates (ties on four seasons). Opus can score them beside candidate 1 with `--beside` if wanted.

Files here: `lib.py` (toolkit, reproduces the scorer exactly), `pieces.py`, `s*.py` and `x*.py` (the analyses), `v*.py` (versions), `plant_check.py`, `out/` (outputs), `reads.jsonl` (every sonnet read), `NOTES.md` (working notes).
