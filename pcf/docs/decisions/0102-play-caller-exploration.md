# 0102: how play-caller's exploration measures whose calls a unit makes

**Date:** 2026-12-17 · **Decided by:** Claude (technical calls, open to the CEO's veto) · **Applies to:** `projects/play-caller/explore/` only; no package code · **Asked by:** play-caller's kickoff

1. **A call's expectation** is coaching-choices' situation model (boosted trees, up to 4 earlier seasons), fit for each measure on earlier seasons only, with no minimum of 3 (the defense's charting starts in 2016).
2. **Neutral snaps** for offense and the blitz and box measures: downs 1-3, win chance 20% to 80%, more than 2 minutes left in the half. Fourth downs use all of them.
3. **A man's history** is his team-seasons as head coach or that unit's coordinator, at other franchises, never shared with the other man, shrunk by (1 - r) / r with r the measure's season-to-season repeat (clipped 0.1 to 0.7). Histories may include later seasons (this attributes, it doesn't forecast); the earlier-only run is reported beside it.
4. **Predictors are compared on calibrated error** (each gets a slope fit on the other seasons), because a longer history has a larger spread. The nearest-history count is reported but isn't used for a verdict: with fake coaches it isn't 50%.
5. **In-season coordinator changes** are dated only where the staff table's own words date them (16); no new source.
6. **H262's "caller"**: a coordinator whose mean latent-class probability is over half across his testable seasons.
