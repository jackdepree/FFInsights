# The search loop (W69)

**Status: parked 2026-12-24** (the CEO: "We can park the search loop as not too helpful based on your audit"). Accepted 2026-12-22 (the CEO: "We can proceed with the loop format"), tried for three laps. **The trial is over (2026-12-23):** no lap gave a new gain that held on unseen games, and the rule asked for two of three, so no lap 4 is planned ([why, and what to keep](lap3/LEARN.md)). **Name:** the scrimmage (the CEO, 2026-12-22: "our scrimmage workflow loop"); one round is one scrimmage, and files keep `lap<N>`. **Does it find real edges?** The [hidden test](HIDDEN_TEST.md) says yes for big ones: two of three, no false claims. The proposal and its evidence: [`PROPOSAL.md`](PROPOSAL.md).

**What the CEO asked for, 2026-12-22**
- "I think we should focus on weekly betting first."
- "I think we should also focus on the most verifiable proofs and ideas and findings."
- "Please keep track of possible improvements to our loop." → [`IMPROVEMENTS.md`](IMPROVEMENTS.md)
- "Please keep track of tokens used so that we can audit the loop later." → [`COSTS.md`](COSTS.md), made by `cost.py`
- "Please continue to ask for my takes and ideas and less about orchestration and management."

**What success looks like** (the CEO, 2026-12-22): "I would be very proud of this pcf project if we have found a small betting edge or a small fantasy decision gain."

## One lap

| Step | Who | What | Leaves behind |
|---|---|---|---|
| 1. Aim | the CEO | One forecast to improve, and one to three beliefs about how football works there | hunch rows, word for word, with the CEO's confidence |
| 2. Card | Opus | One page: target, locked scorer, what's known, what's closed, pass rule, odds | `lap<N>/CARD.md` |
| 2b. Scorer, if the target has none | one Sonnet session | Data and the locked scorer, proven on planted effects and fakes, before any idea is tried | `lap<N>/scorer/` |
| 3. Search | one Sonnet session | At most 40 tries: the CEO's beliefs first, each in several forms, then its own. Freezes at most two | `lap<N>/SEARCH.md`, every try logged |
| 4. Exam | Opus | Reads the code, then unseen games once | `lap<N>/EXAM.md` |
| 5. Learn | Opus | What held goes to a build; what failed is closed on the next card; one page to the CEO | rows in `IDEAS.md`, `HUNCHES.md`, `FINDINGS.md`, `CONSISTENCY.md`, checked off in `LEARN.md` before the lap counts as done; `COSTS.md` |

**Scouts, on trial:** four Haiku sessions of six tries before step 3, each restarted before 100,000 tokens. Kept only if a finalist comes from a scout.

**Stop** a target after two laps with nothing, until there's new data. **Keep the loop** if at least two of three laps give a gain that holds on unseen games.

**The usual rules hold:** no hunch is tested before the CEO's confidence is written; every new null gets a planted check; a tie goes to the simpler side; nothing ships from a lap without a build.

## Laps

| Lap | Target | Status |
|---|---|---|
| 1 | Weekly player props: the result against the closing line ([card](lap1/CARD.md)) | **done 2026-12-22: nothing passed 2025, so no exam** ([what we learned](lap1/LEARN.md)). First empty lap on this target; a second one stops it |
| 2 | Next game's receiving yards, then the line ([card](lap2/CARD.md)) | **done 2026-12-23: no exam.** One solid gain, rookies' draft place, and it was already built in N27; none of the six beliefs improved the forecast ([what we learned](lap2/LEARN.md)) |
| 3 | Splitting credit on a pass: VOE and WAR's design ([card](lap3/CARD.md)) | **done 2026-12-23: no exam.** The best stack gained 2.8% in search and lost it on 1,017 unseen moves. One lead for VOE: take interceptions out of a receiver's value, I1116 ([what we learned](lap3/LEARN.md)) |
