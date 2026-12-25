# The CEO's direction after the retro 15 audit (2026-12-24)

A log of the conversation that followed [`retro15_audit.md`](retro15_audit.md), in the Session B chat. No test was run in it.

**For the strategy chat:** fold what you keep into `HUNCHES.md`, `IDEAS.md`, the registry and the charter. None of those was edited here, so that ids don't collide with work on other branches.

## Said by the CEO (decided)
- **The goal:** "a semi-automated research lab to produce a valuable nfl analytics product."
- **The brain** is several connected systems, not only a page: "memory, constant simple safety and expectation processing, executive processing, and semantic processing", with "top-down and bottom-up processing".
- **Exploration comes first:** "less about constantly reviewing our published results and more about improving our knowledge and techniques ... increase its knowledge by trying new ideas and techniques."
- **Live tracking is wanted, but as one part:** "I definitely think we should build a system to track our live expectations and live surprises to improve our experts, but I think overall it should be broader to appropriately understand football as much as possible given our data constraints."
- **Most worth opening: VOE and WAR.** "the pinnacle of data science for football and the most black box-like product we have. If perfected, voe and war could touch everything else we do."
- **What "we understand it" means:** "when we can predict and know what changes something."
- **Technique mix:** "I want bold techniques balanced with robust and proven methods."
- **Big Data Bowl:** "Yes we can use big data bowl in the future." This changes the answer of 2026-12-06 on the download (I504, which stays closed as written). The CEO still approves each download when it happens (file, source, size).

## Proposed by Claude, not yet agreed
**The question to go after:** how much of a player's value is the player, and how much the team around him.

1. A tougher fake league with player, team and coach effects all planted, in a few versions of how football might work.
2. A tournament on it between proven and bold methods (about two thirds and one third of the effort).
3. Winners go to real data: forecast players who change teams, and what a team loses when someone sits.
4. What survives feeds WAR.

| Proven | Bold |
|---|---|
| plus-minus with shrinkage (today's bar) | genetics methods that separate family from individual |
| multilevel models with contract and draft priors | learned player profiles with the team removed |
| games with and without a player | grouping plays with similar players (the CEO's idea, from pausing VOE) |
| players who move | models trained on tracking data (Big Data Bowl) |

**Claude's odds, before any run:** some method clearly beats today's at separating player from team in the fake league 40%; it then forecasts real movers better 25%.

**What this rests on** (read from `IDEAS.md`, not from the code):
- On the fake league (real lineups, planted skill), a ridge on the teacher's read recovered about 71-74% of a true difference (I845, I853). Big gaps show in a few hundred plays; small ones need two seasons of a starter's snaps.
- On real plays, year-to-year credit carries r +0.29 for stayers and +0.10 for movers (I847).
- That fake league, as described, planted no team or coach effects.
- The keyword search found no test of the CEO's grouping idea. For a linear model, averaging identical lineups adds no information; a flexible model might gain.

**Also proposed, earlier in the chat:**
- A weekly loop on one product (forecast, log before kickoff, score, list the surprises). Fantasy projections v1 is the candidate; it is built on its own branch and not merged.
- A technique is judged on a proving ground of known answers before it is believed. Progress counts questions settled either way, not the number of findings.

## Open questions for the CEO
1. Is the tougher fake league the first VOE and WAR project?
2. Which position first: quarterback, skill players or defenders?
3. When a good player changes teams, what travels with him and what stays behind? (A hunch if the CEO answers, with a confidence.)
4. Should the weekly product serve fantasy or betting first?

## One thing to know
While checking status, this chat opened the run exam's sealed answers (`maps/run/exam/answers/`, on `claude/run-exam-1d35da`). None was repeated or written anywhere. This session shouldn't serve as a reader or edit the run page.
