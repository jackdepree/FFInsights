# Brief: <project name> (`<id>`)

> Written with the CEO **before building**: drafted at the idea stage, agreed after the exploration. One page plus the opening sections. Copy to `projects/<id>/BRIEF.md`.
> Before writing it, read `projects/KNOWLEDGE.md` and the RESULTS.md of every project this one depends on.

**Status:** draft | agreed (date) · **Layer:** expert / composite / product · **Cadence:** in_season / retrospective / offseason_events

## The usual way
*Claude, before any research.* How professionals usually do this, in 3–4 sentences. No recommendation.

## Analogies
*Claude.* 1–2 problems from other fields with the same shape (physics, ecology, markets, other sports), and what each suggests looking at. Skip if the football is clear enough on its own.

## CEO hunches
*The CEO's words, recorded as said, before Claude's research.* Each hunch gets an id (H1, H2, ...), is tested in the exploration, and gets a verdict in [`projects/HUNCHES.md`](../HUNCHES.md).

State the football claim on its own, apart from any method for testing it. Before the test, the CEO gives each hunch a confidence (low, medium, high: roughly 60%, 75%, 90%) and an expected size in the target's units, and Claude writes its own expectation beside it.

| # | Hunch | CEO's confidence and expected size | Claude expects | What the usual way says | How the exploration will test it |
|---|---|---|---|---|---|
| H1 | | | | | |

## Methods
*Claude, after the hunches.* Two or three ways to test or build this, one of them exploratory (from outside the usual toolbox), each with what it assumes and what it costs. The CEO takes part in the choice.

## What we expect
*Claude, after the CEO's hunches (W16).* One analogy that sums up what this expert should find and how it will sit with the other experts: what it feeds, what it overlaps, what it shouldn't redo. Then the few results we expect, in plain units. Reports explain in detail only what goes against this.

## The noise ceiling
*Filled in by the exploration, before the hunches are tested.* How much of the target's error anything could remove (hindsight oracle, split-half repeatability), and how large the model's own fitting noise is (seeds, row order). Every gain below is read against these.

## The question
One or two sentences, in plain football language.

## Why it matters
What it unlocks: which products or experts get better, and how a user would notice.

## Terms
- **Standard terms used:** list them, linking to `docs/GLOSSARY.md` (e.g. EPA, target share, CLV).
- **New terms this project introduces:** define each one here, in plain language: what it means, how it's computed, and why we need it. They move into the glossary when the project is done.

## Builds on
| Project | What we use | Why |
|---|---|---|
| `<id>` | outputs `<quantity>` / model version / finding `<id>#F2` | |

**Already tried:** what earlier projects or dead ends tell us not to repeat.

## Assumptions
What has to be true for this to work: football assumptions and data assumptions. Each one gets tested or flagged.

## Goals
What we're looking for.

## Tests
The defaults are in `docs/VALIDATION.md`. List only what's specific to this project, and any default it changes (with the reason).
- **Success looks like:** the specific results that would mean it worked (e.g. "beats the shuffled null on 2016–2024 held-out weeks; q10–q90 coverage 75–85%").
- **Failure looks like:** the results that would mean it didn't, or that it should be a dead end.
- **No-noise target** (experts): the downstream target and simple baseline this expert is tested against. **CEO approves.**
- **Baselines** (composites and products): which ones from VALIDATION.md section 6.
- **Seasons:** training start, and the vault (the last season's worth of games, rolling weekly; name the last open week; `docs/VALIDATION.md` section 1).

## Inputs and outputs
- **Inputs:** tables and expert outputs, each with its known-at rule.
- **Outputs:** quantity, level of detail (e.g. player-game), and uncertainty.

## How it will be used
Where its outputs go, and what decision they help with.

## Plan
Which rungs of the ladder are planned (`docs/ARCHITECTURE.md`), and the time box.
