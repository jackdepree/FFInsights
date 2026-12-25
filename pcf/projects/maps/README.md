# Football maps (W70)

**What a map is:** one page on how a piece of football works, step by step: what happens, who owns it, what we know (with the finding behind it), what free data can't see, and where our findings disagree. It explains; [`FINDINGS.md`](../FINDINGS.md) stays the record. The CEO agreed the first one on 2026-12-23: "Okay, let's do the football map for how a pass works."

**Done:** the pass map ([`pass/PASS_MAP.md`](pass/PASS_MAP.md), frozen 2026-12-23). **Planned, the CEO's list:** runs, defensive pass schemes, defensive run schemes. **Next: runs** (the CEO, 2026-12-24: "The next page should probably the run game, because the defense is quite difficult to explain due to the data constraints"), with causes first ("I would want the brain to have more causal understandings").

**The second try's rules** (W71 and W72, the CEO, 2026-12-24: "I approve of your three workflow proposals"; the pass map's readers forecast no better than readers with nothing, [`retro15_audit.md`](../retro/retro15_audit.md)):
- **Every arrow carries a size, the kind of evidence, and what would move if you changed it.** Look first for times football changed the cause for us; if there are none, the arrow says "goes together".
- **The exam is written before the page.** Fresh readers then take it with the page, or with a summary of the lists of the same length.
- **A test runs only if it could change a line on the page.**
- **If two pages in a row lose, we stop making them.** Claude's odds that the run page wins: 45%.

The CEO's account of a run is in [`run/CEO_ACCOUNT.md`](run/CEO_ACCOUNT.md). The page is drafted, [`run/RUN_MAP.md`](run/RUN_MAP.md), and frozen 2026-12-24 (the CEO: "Seems like the run page is right."). Its exam came out **unclear** ([`run/EXAM_RESULT.md`](run/EXAM_RESULT.md)): a hair better than the summary, inside the noise, so it is neither a win nor a loss.

**Next for the brain: chains** ([`CHAINS.md`](CHAINS.md), the CEO's question, 2026-12-24): learn from the order we found things in, forecast the next findings, then check them ([`chains/PLAN.md`](chains/PLAN.md); stage 1 started 2026-12-24).

## How one is made
1. **Two starts.** Two Sonnet sessions get the same goal and two different, vague starting thoughts. Each reads the findings, ideas and hunches and writes its own case (`<map>/debate/case_a.md`, `case_b.md`) without seeing the other's (the CEO: "2 slightly different and vague prompts, and they should debate each other on where and how to use the data").
2. **The debate.** Each reads the other's case and the CEO's account, attacks what is weakest, says what it now concedes, and lists what is still open.
3. **The map.** Opus checks the cited findings and writes the page. Unsettled arguments stay on it as open questions, each with the test that would settle it.
4. **The CEO** corrects the football. Then the map is frozen, with its date.

**No tests during the debate:** reading files, and counting rows or missing values, is fine. Scoring an idea against outcomes isn't: the CEO's confidences come first, and unseen seasons are scarce.

## How we'll know it works
**From the run page on, the second try's rules above replace this.** Two fresh readers forecast the same untested hunches and ideas, one with the frozen map and one with today's lists. Keep maps if the map's reader forecasts better over at least 20 results. Claude's odds: 40%.
