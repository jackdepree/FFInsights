# Retro 15: the plan (started 2026-12-24)

**The CEO, 2026-12-24:** "Please start retro 15 as that audit". On the brain: "The most interesting questions I would ask now revolve around causal relationships. So I would want the brain to have more causal understandings. The next page should probably the run game, because the defense is quite difficult to explain due to the data constraints."

**What the CEO asked for, 2026-12-24:** "I would still like to continue to explore workflows that continuously build our knowledge base and create a brain. We need to audit almost everything we do and analyze our processes ... I want to leverage both of our strengths where I control the vision and vibes and you control the technical and orchestration."

**What it is:** the retro now, with the audit as its main job, then a new workflow chosen from what it finds. Kickoffs wait until after it. By the usual rule it's one build early: player-opportunity's round three is done, and fantasy-projections is building.

## The audit
1. **What each way of working cost and gave back,** since retro 13: builds, explorations, night batches, dreams, the funnel, the search loop, the pass map. Cost in tokens. Return counted two ways: gains that shipped, and findings that later work used.
2. **What survived a second look:** how often a result changed when it was re-run or reviewed, by way of working.
3. **Which rules earn their place:** for each rule in the charter, whether it has caught a mistake or changed a decision. Rules that never have are proposed for cutting.
4. **Who is good at what:** the CEO's claims and Claude's ideas, scored by kind, so each of us does more of what works.
5. **Does the brain work?** The pass map's test: two fresh readers forecast results neither has seen, one with the map and one with today's lists. Claude's odds that the map's reader does better: 40%.

6. **How causal is what we know?** (from the CEO's direction above). Sort the findings by how they were tested: something changed and we compared before and after or with matched others; the same person followed to a new team; other things held fixed; or two things that simply go together. Then: which kind survived a second look, and which "X drives Y" sentences on the pass map rest only on things going together.

## Claude's odds, written before anything ran
| Claim | Odds |
|---|---|
| Ordinary projects cost the fewest tokens per idea that held | 65% |
| At least a third of the charter's working rules have no recorded case of catching a mistake or changing a decision | 60% |
| Under a fifth of the findings rest on a change, a move or matched comparisons | 55% |
| Findings from those designs changed less often at a second look than the rest | 45% |
| The CEO's football claims held more often than the CEO's method suggestions since retro 13 | 70% |
| The pass map's readers forecast better than the lists' readers | 40% |

## Who does what
Two Sonnet sessions, each writing only its own files. Neither edits `IDEAS.md`, `HUNCHES.md`, `FINDINGS.md`, `RETRO.md`, `NIGHT_BATCHES.md` or the charter: closures and cuts are proposals. No season from 2025 on is opened.

**Session A, the counts** → `retro/retro15_draft.md`, scripts `retro/explore/retro15_*`
- The retro's steps 1, 2 and 5 and the list for step 3, as `retro14_draft.md` did them, over everything since that draft. Step 9's list of what's proven but not shipped.
- Audit parts 1, 2 and 4. Cost comes from the local session transcripts, totals only. An idea is charged to where it was born; one found in one place and built in another is shown as both, not counted twice. A gain already built elsewhere isn't a new gain. Small counts are shown as counts, not percentages alone.

**Session B, the rules, causes and the brain** → `retro/retro15_audit.md`, `retro/brain_test/`
- Audit part 3: every working rule in `CLAUDE.md`, with the recorded cases where it caught something or changed a decision, what following it costs, and keep, shorten or cut. "No recorded case" isn't "useless": a rule may prevent what never shows, so say which kind it is. The rules the CEO set as limits (free data, the vault, `old/`, no pushes, whose hunches they are) aren't up for cutting.
- Audit part 6.
- Audit part 5, the brain test, below.

**The strategy chat (Opus)** checks both, then writes patterns, dreams, pitches, new ideas and the workflow proposal. Sonnet writes the dreams' tests; a fresh reader scores them blind.

## The brain test
- **The exam:** 20 to 30 yes-or-no questions, each settled by a result found after the pass map was frozen (de81f071, 2026-12-23): its 18 tests, after the review (`maps/pass/REVIEW.md` stands over `RESULTS.md`), and other passing results found later. Worded without hinting at the answer, with close to half yes. No result, no odds and no "after freezing" in the wording. A row marked unclear isn't a question.
- **Three kinds of reader,** two fresh ones each, same model: the frozen map; the lists as they stood at the freeze (`FINDINGS.md`, `IDEAS.md`, `HUNCHES.md`); and nothing at all. Each gives a chance for every question.
- **Taken out of both packets:** everyone's odds and confidences on the tested rows. Nothing dated after the freeze goes in.
- **No peeking:** packets are plain files outside the repo. A reader opens only its packet, runs no search and reads nothing else, and its log is checked for that. A reader that looked elsewhere is thrown out and replaced.
- **Fixed before the readers start:** the questions, the answers and the scoring are committed first. Score is the average squared gap between the chance given and what happened; saying 50% to everything scores 0.25.
- **Reads as "the map helps"** if its readers beat both others on average, and a 90% interval from resampling groups of related questions is clear of zero against the lists. With this few questions a lean is the likeliest answer: say so.
- **What it can't show:** the map was written from the same lists, about passes only, so this tests the page, not the idea of a brain.

## The first count (rough, by script, ideas numbered 1000 and up)
| Where the idea came from | Tested | Graduated |
|---|---|---|
| Projects | 22 | 9 |
| The search loop | 22 | 1, already built elsewhere |
| The pass map | 7 | 4, none improved a forecast |

The largest forecast gain of the stretch, a team's players adding up to the team (F1050, +3.46%), came from the funnel pilot and then a normal build.

## The workflow to judge against it: the brain
- **One page for each part of football** (the pass map is the first), saying how it works, how sure we are, and what we don't know.
- **Causes first** (the CEO, 2026-12-24). Each arrow on a page says what would change if you changed the thing before it, and how we know: a change, a move, a match, or only things going together.
- **The next page is the run game** (the CEO). Defense waits: free data can't explain enough of it.
- **The CEO** says how the football works and which gap is most interesting. **Claude** turns it into tests, runs them and rewrites the page.
- **Every test names the line on a page it could change.** If no line would change, it isn't run.
- **It's kept only if** a reader with the pages forecasts new results better than one without.
