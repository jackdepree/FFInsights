# Working notes (not the deliverable; DEEP.md is)

## Step 1 so far (haiku 2019-2020 first, sonnet 2021-2022 reads counted in reads.jsonl)
- The play discount alone does nothing (-0.02% / +0.02%); it only helps beside the base.
- Its weight in the line is negative (-0.24 carries RB): not a discount.
- Every column that is ~ the shipped forecast beside the base gives the same +1.0%: shipped as its own column (+1.12 / +1.21), role-rank flags that sum to shipped (+1.15), p_snap or p_active times shipped (p ~ 1 for 77% of rows). Multipliers far from 1 (usual snap share, snap_hat) get +0.4-0.6. Injury report flags: nothing (-0.07, -0.14). A planted null (shipped x hash split) finds 0.
- Cause: the scorer fits the line on 2016..s-1, and the shipped forecast (so every base column) is empty in 2016. Fit from 2017 on: pd -0.04 (haiku) / +0.03 (sonnet), shipped col +0.12 (haiku); the base alone rises to +4.4 / +4.7 (vs the real shipped line). base+ship col = +4.68 / +4.64 ~ base fit from 2017.
