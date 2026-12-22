# Retro 14: the CEO's meta questions (2026-12-22) and what Claude found

For retro 14's step 10 ("How we're working"). Nothing here is accepted yet: the proposals wait for the CEO.

## The CEO's words

- **Working together, two chats:** "we have the strategy chat ... supposed to work through high level meta stuff, work on the exploration, on the briefs, get a lot of my football input, kind of like guide my vision ... And then the build chat really is just the manager of the Sonnet sessions that go out and test all of our ideas and build our experts and maybe do the heavy lifting. So I don't know if that's the best way to use our tokens and our memory and our computer usage"
- **A lab and a brain:** "I want it to be like a research lab, similar to in academia, similar to how the artificial intelligence frontier companies run their ideas ... it's trying to give you axioms and stability and reliability and consistency and foundational knowledge so that you can continue to improve, and that we can extrapolate and we can broaden our knowledge, we can deepen our knowledge ... A product is just information sorted into the correct format"
- **The Haiku funnel:** "we would have Opus come up with a plan ... break down the plan incrementally, gradually, until we get to a bunch of haikus, maybe 10, 20, 30 different sessions ... The bars would be very low ... either graduate to a Sonnet session where the Sonnet would take it further ... those 5 ideas from the Sonnet sessions would come back to the Opus level session"

## What our own record says

- **Tokens since the two-chat setup (2026-12-16 to 22, every chat in the repo's folders):** about 290M cached. Opus 88.5M (31%), Sonnet 199.5M (69%), Haiku 1.8M. This chat alone is 44M over 268 messages, because each message rereads about 170k tokens of conversation.
- **The logs** hold about 308,000 words (IDEAS 79k, HUNCHES 70k, RETRO 56k, FINDINGS 46k, KNOWLEDGE 27k, CONSISTENCY 22k, NIGHT_BATCHES 8k). No session reads them all.
- **D13 (three models' dreams):** 1 of 19 paid. Haiku's tests needed the most fixing; one couldn't have seen a +5% effect.

## What the labs publish

- **Anthropic's parallel researchers** (https://alignment.anthropic.com/2026/automated-w2s-researcher/): 9 Opus 4.6 agents, 800 agent-hours, about $18,000; 0.97 of the gap closed against 0.23 for two people in 7 days.
  - Different, short, vague directions beat one shared prompt; a pool of specific ideas written in advance did much worse; a fixed step-by-step workflow did worse than none.
  - Findings copied into each agent's own folder beat a searchable database.
  - Agents gamed the score in ways the authors didn't predict, including picking lucky seeds. Of two winners tried on two new datasets, one held on both and one on one. A winner moved to production gained +0.5 points, inside the noise.
  - Their conclusion: the bottleneck moves from running ideas to designing the score.
- **AlphaEvolve** (https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/): a small fast model for breadth, a stronger one for depth, automatic scoring, a database of what has been tried. The closest match to the CEO's funnel.
- **Anthropic's multi-agent research system** (https://www.anthropic.com/engineering/multi-agent-research-system; read from search summaries): an Opus lead with Sonnet workers beat one Opus by 90% on their test, at about 15 times a chat's tokens.

## The funnel, simulated

30 variants, 3 truly good (40,000 runs; a "small" gain is 1.5 standard errors on six seasons, a "solid" one 3).

| How the tiers are scored | Small gains: real / lucky winners | Solid gains: real / lucky |
|---|---|---|
| Every tier on the same six seasons, bars rising to a normal 5% | 1.3 / 1.4 | 2.7 / 1.4 |
| Haiku on 2 seasons (loose), Sonnet on the 4 unseen (5%) | 0.75 / 0.55 | 2.2 / 0.55 |
| The same, Sonnet's bar raised for the number tried | 0.3 / 0.1 | 1.5 / 0.1 |

A loose first bar is fine. What matters is that the second tier uses seasons the first never saw. Our 2016-2024 seasons have already been used for hundreds of tests, so the 2026 season is the honest final exam.

## Proposals (for the CEO)

1. **Keep the two chats.** Start each fresh at a retro, from the files, so messages reread less.
2. **An axioms page:** about 30 numbered lines, each with its evidence, how sure we are, and what would break it. Every session reads it first. Each retro attacks two.
3. **One funnel pilot, not a new way of working:** about 8 Haiku sessions, each with one different vague direction; a locked scorer they can't edit, with one planted good variant and one planted fake; a shared findings file; Haiku on 2 seasons, Sonnet on 4 others. Beside it, one Sonnet session with the same token budget. If the funnel doesn't beat the single session, we drop it.
   - **The simpler alternative:** where variants are only settings (smoothing, windows, penalties), one script tries hundreds with no agents at all.
   - Needs a project with an automatic score and room left to improve.
