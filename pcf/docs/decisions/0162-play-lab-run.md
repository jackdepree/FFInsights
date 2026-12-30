# 0162: the running-play lab's first world

**Date:** 2026-12-30 · **Decided by:** Claude (technical calls, open to the CEO's veto) · **Applies to:** `projects/play-lab/run/` (exploration only) · **Asked by:** the CEO, "how can we start to build the running plays?"

Rules: [`RULES.md`](../../projects/play-lab/run/RULES.md), committed before any run. Results: [`RESULTS.md`](../../projects/play-lab/run/RESULTS.md).

1. **A separate, small simulator, one play at a time in plain Python,** not the passing lab's array code. Another session is editing that lab, and a run has 17 bodies with jobs that change. It runs about 1,000 plays in under a minute.
2. **Movement and body rules are copied from the passing lab** (burst, braking, contact jolt, top speeds from combine 40s), not imported.
3. **All dice are drawn before the play,** so different backs see the same blocking and luck.
4. **The back and a free tackler skip the braking approach rule** (added after gate run 1).
5. **The free end's charge was left as ruled,** although it beats the pulling guard: changing it is a football choice.
