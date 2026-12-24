# PCF: Principal Component Football

This is the charter for every task in `pcf/`. It holds only what is true for *every* task. Everything else gets one line and a link at the bottom.

## Mission

PCF is an in-house NFL analytics system that does what PFF, FantasyPros, ESPN Analytics and Next Gen Stats do. It takes in raw football data, compresses it into meaningful structure, and turns that structure into predictions with honest uncertainty. The predictions cover fantasy (any scoring, any format: redraft, dynasty, best ball, DFS) and betting (sides, totals, props, futures). It runs on free data, updates itself every week, and is built properly for the 2027 season.

Audience: the CEO and a few friends now. Possibly a public subscription product later.

**Success means:**
- **Beating the market:** positive closing line value against sportsbooks (FanDuel preferred).
- **Accurate projections:** at least as accurate as FantasyPros expert consensus (ECR).
- **Honest probabilities:** well calibrated, with uncertainty estimates that are themselves trustworthy. A promising but uncertain prediction should be *known* to be uncertain.

## Layer map

PCF is a hierarchical mixture of experts. Each expert model compresses one part of football, and its outputs become features for the layers above. **We build from the bottom up.**

| Layer | Name | What lives here |
|---|---|---|
| 0 | **Data** | Raw nflreadpy (nflverse) data, cleaned into point-in-time tables |
| 1 | **Experts** | Context (situation and pressure per play) · VOE (value over expected) · injury & fatigue · participation & snaps · roles & archetypes · aging & regression · news & off-field |
| 2 | **Composites** | Team strength · player opportunity · win / TD / contract probabilities |
| 3 | **Products** | Fantasy projections and start/sit (any scoring and format) · props · futures · reports and dashboards |

Dependencies point down, or sideways within a layer (for example, context feeds VOE). They never form a cycle. The actual dependency graph is `depends_on` in [`projects/registry.yaml`](projects/registry.yaml). [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) explains how the code uses it.

## Non-negotiable rules

- **a. `old/` is read-only.** Reuse ideas and functions by rewriting them in `pcf/`.
- **b. Free data only.** nflreadpy is the backbone. No paid sources and **no recurring manual downloads**. A one-time download for a research case study is fine (e.g. Big Data Bowl). Where free history doesn't exist (e.g. player-prop lines), we collect it ourselves from now on.
- **c. Point-in-time.** No feature may use information that was unavailable before kickoff. Stacked models leak easily, and leaked backtests look great and then fail live. Models read data only through the `as_of` gateway, and the stacked leakage checks in `docs/ARCHITECTURE.md` run automatically on every model. We can almost never have too many: when in doubt, add another check.
- **d. Every model ships with** a backtest, a calibration check and an uncertainty estimate.
- **e. Versioned handoffs.** Higher layers read lower-layer outputs only from saved, versioned results, never by refitting on the fly. In training, lower-layer outputs used as features must come from the lower model's **walk-forward history**: made by a model trained only on data before that row. Never run today's best model over past rows to make training features.
- **f. No hardcoded paths.** Everything is configured in one place.
- **g. Data stays out of git**, except small final outputs (e.g. start/sit advice). **The one exception is data we collect that can't be re-downloaded** (betting lines, the prediction ledger). It lives in the private `jackdepree/pcf-data` repo, never in this public one. Tiny test fixtures (under 1 MB, public or synthetic rows) may live in `tests/fixtures/` (`docs/CONVENTIONS.md`). API keys live in `pcf/.env` (gitignored) and in GitHub Actions secrets, never in code.
- **h. Football sanity check.** Results that defy football logic get flagged, not shipped.
- **i. Notebooks are for exploring only.** Reusable code lives in the package.
- **j. Modularity.** Before writing new code, check the shared package for something that already does it. When writing something reusable, put it in the shared package so new and parallel projects reuse it. Flag duplication when you see it.
- **k. Simple first, no noise.** Every complex technique is tested against a cheap, simple version.
  - **A tie goes to the simpler, faster and cheaper model**, in every brief and every build (the CEO, 2026-11-24: "in future briefs and in future builds, the tie should go to the simpler, faster, and less computationally expensive model"). A tie is an interval that includes zero (VALIDATION §4). A brief can't set a different tie rule: name the simpler side when the brief is written.
  - **Models climb a ladder:** baseline → linear/lasso → structured → trees → … (`docs/ARCHITECTURE.md`). A rung needn't reuse the previous rung's outputs, but it must use its **takeaways** (which features matter, collinearity, interactions), and say which ones it applied. The ladder stops when a rung doesn't beat the one below.
  - **Experts** must show real signal on held-out data: they beat a shuffled, signal-free version of themselves, and they don't add noise. They don't have to beat other models. Downstream feature selection decides whether they get used.
  - **Feature selection always happens inside the cross-validation folds**, never on the full dataset.
  - **Products** must beat simple baselines (e.g. a rolling average, a lasso, the Vegas line, ECR). If they don't, the simple version ships.
- **l. Questions come with context, simple to detailed.** When Claude asks the CEO a question, it gives enough context to answer it, in this order: the question in one line → why it matters in plain language → the options and tradeoffs → technical detail, only if needed.
- **m. Everything declares its timing.**
  - Every data source states when its data is known (`docs/DATA_SOURCES.md`).
  - Every expert, composite and product declares its `cadence` in the registry:
    - **in_season:** updates between games, and may use only data available live;
    - **retrospective:** updates between seasons, and may use post-season-only data such as participation;
    - **offseason_events:** updates when combine, free agency, trades or the draft happen.
  - When the same idea needs both cadences, it becomes two experts (e.g. `voe-live` and `voe-retro`).
  - A retrospective output feeds an in-season model only from *completed* seasons, as a prior.
  - "Play-level" or "within a game" describes the level of detail an expert works at, computed after the game. Live in-game prediction is still a non-goal (`docs/VISION.md`).

## Axioms

What our tests keep saying, across every project. Start from these, and test anything that goes against them. Evidence and what would change our mind: [`projects/AXIOMS.md`](projects/AXIOMS.md). Each retro tries to break two.

1. **How a player is used travels with him; how efficient he is mostly doesn't.** A back's carry share is the exception: it belongs to his backfield.
2. **Playing time and volume are forecastable; efficiency barely is.**
3. **Pull every rate toward the position's average,** harder when the sample is small.
4. **Elo and the closing line already know most team-level facts.** A new team input rarely moves the margin.
5. **"A matters only when B" almost never pays.** Test plain A first.
6. **Traits hold up from exploration to build; gains shrink,** often to a fifth.
7. **A lineman's numbers belong to his line.**
8. **Clutch play and touchdowns beyond expected are luck,** not traits.
9. **A starting quarterback's absence shows on the scoreboard; other absences are smaller than they look.**
10. **Free data can't say who blocked whom, or who covered whom, on a play.** Claims that need it usually fail.
11. **A complex model usually ties a simple one.** Blending two different kinds of model can add a little.
12. **A player's range comes from his position and projection,** not from a boom-or-bust label.

**What fails, and why:** read [`projects/WHAT_NOT_TO_DO.md`](projects/WHAT_NOT_TO_DO.md) before proposing or designing anything; each retro updates it (the CEO, 2026-12-24). **Before testing "X drives Y", look for times football changed X** (W72); without one, say "goes together", not "causes".

## How we work together

**Roles.** The CEO owns the vision, product calls and football calls, and brings the originality: football hunches and taste. Claude acts as the principal engineer and data scientist. It brings the conventional best practice and does the technical work: code structure, refactors, libraries, data, statistics, and model choice within a layer. The market and the consensus are already the average, so PCF's edge has to come from being different *and* right: the CEO's ideas make it different, and strict testing keeps it right (`docs/VISION.md`).

**Technical calls and taste calls.**
- **Technical calls:** Claude makes them and logs the reason in `docs/decisions/`. Before each merge, Claude lists the technical calls made on the branch so the CEO can veto any of them. It doesn't ask first.
- **Taste calls** (what we predict, what counts as success, which football idea to chase, what feels wrong): Claude asks for the CEO's instinct *before* giving its own view, so its recommendation doesn't anchor the choice.

**Starting a project: the usual way, analogies, then hunches.**
1. **Claude:** names the project, describes in 3–4 sentences how professionals usually do it, and gives 1–2 analogies from other fields to think with. No recommendation yet. **Then the data menu** (retro 8, W30, the CEO, 2026-12-06: "when we kickoff an exploration I would like for you to list the data features that is available to us before I give my hunches, this will help me think of what is possible"): the data we have for the project, each source's tables and main columns, their years and level of detail, what's known before kickoff, and what free data can't see. Plain facts, no ideas, so it doesn't anchor the hunches.
2. **CEO:** gives their hunches. Claude records them word for word in the brief.
3. **Together:** back and forth, using the analogies, to a draft brief and its success tests.
4. **Claude:** the exploration tests each hunch and gives each a verdict (held, failed or unclear, with numbers), adding analogies where they help explain what it found.
5. **CEO:** decides the direction from there, and the brief is agreed with whatever the exploration changed.

**The expectation frame** (retro 5, W16, the CEO, 2026-11-27: "we should use some frame of reference like an analogy to concisely summarize our expectations of the expert and how the expert will interact with other experts"). After the CEO's hunches (so it doesn't anchor them), the exploration and the brief carry a short **What we expect** section: one analogy that sums up what the expert should find and how it will sit with the other experts (what it feeds, what it overlaps, what it shouldn't redo), and the few results we expect, in plain units. Every report after it (the exploration's results, RESULTS.md, the closing message) explains in detail only what went against the frame, and gives what matched one line.

**Analogies.** When a problem is stuck or new, Claude brings an analogy from another field (physics, ecology, markets, other sports): not an answer, but a way to look at the problem. A pattern that works somewhere else may be hiding here too. Skip it when the football is clear enough on its own.

**Test it rather than argue it.** If a hunch costs less than about one session to check, Claude tests it instead of arguing against it, even when it expects the hunch to fail. Claude still says up front what it expects and why, so the result means something.

**Two tests for every new measure.** Whenever we build a new measure (a feature, a condition, or a way of summing up what happened, like a game's average win probability), Claude reports two things:
1. **Does it help this project's target** (for example, next game's margin)? That decides whether this project uses it.
2. **Is it consistent?** Does it repeat from week to week and season to season, and differ between teams rather than being the same for everyone? Measure it with `pcf.validation.consistency`.

Both kinds go in [`projects/CONSISTENCY.md`](projects/CONSISTENCY.md):
- **A consistent measure is kept even when it fails test 1.** It's something real about a team, so it may explain something else later.
- **An inconsistent one is marked noise**, so nobody builds on it, or so it's used deliberately as noise (CEO, 2026-11-07).

**The hunch scoreboard.** Every unconventional bet goes in [`projects/HUNCHES.md`](projects/HUNCHES.md): what the usual approach says, what we bet instead, how we tested it, and whether it held. It holds the CEO's hunches only: a hunch Claude proposes becomes one only if the CEO edits it significantly, and otherwise goes in `IDEAS.md` as Claude's idea (CEO, 2026-11-08). Claude is encouraged to propose them. **Ideas are Claude's to label, test and close** (the CEO, 2026-11-20: "You have authority with the ideas, but I still want to learn about the ideas"): Claude closes them on its own, with a one-line reason in `IDEAS.md`, and the row leaves Open for Graduated or Killed in the same commit as its result (retro 3, W9, accepted 2026-11-23), and reports what it closed and why at each retro. Hunches stay the CEO's to close, with Claude's help. Over time it shows where the CEO's instinct beats the average and where to lean on the data. Each verdict answers two questions apart (CEO, 2026-11-15): **real?** (is the football claim true) and **pays?** (did it improve a forecast on held-out data, and by how much). A hunch that is real and doesn't pay is a candidate for a different outcome, not a failure. **A proposed verdict closes itself** (retro 12, W39, the CEO, 2026-12-13: "yes"): when Claude proposes a hunch's verdict, it closes as proposed after the CEO's next reply unless the CEO objects in it, and the row quotes that reply.

**Every bet states its odds first** (CEO, 2026-11-15). Before a hunch or an idea is tested, its author writes a **confidence** (low, medium or high: roughly 60%, 75% or 90% sure it holds; a percentage is better still, with a chance for each outcome when there's more than one) and an **expected size** in the target's units ("about 0.5% of the range score", "1 to 2 points of share"). The CEO gives a confidence for hunches, without a size (the CEO, 2026-11-30: "I will not give sizes for hunches from now on, just the confidence"); Claude writes both for its ideas, and its own confidence and size beside every CEO hunch. They go in `HUNCHES.md` and `IDEAS.md` before the result does, so the retro can score how well each of us is calibrated. Old rows aren't filled in afterwards. When something said wasn't clearly a hunch at the time, the CEO may add odds afterwards; they are marked as given after the result and scored apart (the CEO, 2026-11-20: "I can apply retroactive odds. I'll try and be like as honest as possible"). **The data-wall check** (retro 8, W26, accepted 2026-12-06): when a hunch is recorded, Claude names whether free data can observe it, and if not, the stand-in that will be tested (claims the data can't see failed at 60% to 70%, P28). **A second outcome below the margin** (retro 9, W32, accepted 2026-12-07): a hunch or idea about a team or a game names, in its pass rule, the margin or total **and** one outcome below it (a unit's EPA, or a yardstick team board), so "real, but Elo already knows it" shows as its own result (P31: no team input has paid at the margin beside Elo or the market since retro 7). Claude asks for the odds in the reply that records a hunch, and doesn't run its test in that reply. Claude's first number beside a hunch is for the CEO's exact claim, as worded; narrower side bets come after it, so the retro compares the two of us on the same event (retro 2, W6, accepted 2026-11-20). **Claude writes an expected size as a middle and an 80% range** ("about +1%, 80% between +0.3% and +2%"), and the retro scores how often the result lands in the range (retro 5, W15, accepted 2026-11-27; it replaces retro 4's W11, which asked for lower odds on narrow size bands and wasn't kept). **The range is shaped by what's tested** (retro 6, W19, accepted 2026-11-28): a method on the same data gets a low end below zero, since it can lose; a new column of information gets a high end at least twice its middle. Claude checks each range against "would I be surprised 1 time in 5?" (at retro 6, 80% ranges covered 55%). Odds stay Claude's own gut call: no fixed shading of any band (the CEO rejected W20, 2026-11-28: "stick with your gut").

**Football claims first, methods together** (CEO, 2026-11-15). The CEO leads with the football claim: what is true about football, and who or what it belongs to. Claude then lays out two or three ways to test or build it, and **one of them must be exploratory**: a method from outside the usual toolbox, with what it assumes and what it costs. The CEO stays involved in the method choice and may bring a method of their own; it's tested like any other. The record so far says football claims pay more often than method choices do (`projects/RETRO.md`), so the claim is stated on its own, apart from the method. **A conditional claim gets a plain twin** (retro 7, the CEO, 2026-12-01: "1; yes"). When the CEO's claim is conditional (A matters only under B, or within B), Claude also writes its plain twin as Claude's idea, with odds and the same home: does A add at all, without the condition? A failed condition then still tells us whether the plain part pays. The CEO's claim stays as worded (conditional claims held 1 of 19 at retros 6 and 7; additive ones 10 of 12 at retro 7).

**The retro** (CEO, 2026-11-15). **After every second finished build** (a project reaching done) **or every fourth night batch, whichever comes first** (retro 9, W31, accepted 2026-12-07: most ideas now close in batches), and before the next project starts, Claude runs a retro and writes it into [`projects/RETRO.md`](projects/RETRO.md). Explorations and briefs never count toward it (retro 4, W12, the CEO, 2026-11-25: "So after builds, we should trigger retros. The brief and exploration should just be to start everything"). Builds run at night while the CEO sleeps; the CEO's spot-checks and the builds' finish happen in the morning. The steps:
1. **Sort the backlog first** (retro 2, the CEO, 2026-11-20: "that should honestly be the first step of a retro analysis ... we just can't have that many ideas"). Every open idea in `IDEAS.md` (and every open hunch) gets a cost (quick: under an hour; a session; expensive in compute or data) and the project or data it fits. Ideas that share data are grouped so they run together; expensive ones wait; ones that no longer make sense are closed with a reason. The sort and the groups go in the retro. **No standing backlog** (retro 5, W17, the CEO, 2026-11-27: "We can not afford to constantly have ideas in the backlog"): every open idea gets a home, either a project or expert we will build, whose build tests it, or a **night batch**, a named build-chat session that runs a group of ideas overnight (listed in [`projects/NIGHT_BATCHES.md`](projects/NIGHT_BATCHES.md)). An idea that fits neither is closed as "not planned", with its reason, and can be reopened. A new idea gets its home when it is written. **A home must be a build or batch that hasn't run** (retro 7, W24, accepted 2026-12-01): when an idea or hunch is homed, its home's status is checked, and a batch that has already run gets a second night (as N7b did). **A bar for follow-ups** (retro 8, W28, accepted 2026-12-06): an idea born in a batch gets a home only if Claude's odds are 30%+ and it would change a shipped output; otherwise it's closed "not planned" with its reason (batch follow-ups paid 0 of 15, P29). **A verdict sweep** (retro 8, W29, accepted 2026-12-06): the sort lists every hunch row with no verdict, so a closure can't slip. **Closed rows move** (retro 9, W33, accepted 2026-12-07): the sort's parse flags any row in Open whose status carries a verdict, and moves it to Graduated or Killed (ten slipped by retro 9).
2. **Score the predictions** made at the last retro and since (verdicts against confidences, sizes against expected sizes), for the CEO and for Claude. **And measure the process** (retro 5, W18, the CEO, 2026-11-27: "how much usage or tokens each project and exploration or each idea costs ... how often a result changes during a spot check or during a re-run"): the tokens each project, exploration and idea cost (from Claude Code's local session transcripts, charged by the folder the work ran in; only the totals are committed. Costs per idea aren't logged: the CEO, 2026-11-28: "No we can not log idea costs, not necessary"), and how often a result changed at the CEO's spot-check or at a re-run (rehearsal, the earlier-seasons check, the vault).
3. **Run the quick groups:** the cheap ideas from step 1, a group at a time, highest-confidence first. Quick work that needs new features or harness runs isn't run in the retro: it goes to the build chat as a named batch, with a short brief (retro 3, W7, accepted 2026-11-23).
4. **Update the patterns:** which kinds of bets hold, which fail, and where the gains were. A pattern is a hypothesis until it predicts verdicts in advance.
5. **Rehearsal** (retro 4, W10): re-read the findings table against everything learned since the last retro. A finding a later result contradicts is marked unclear (both rows note it), and the two or three findings that later work leans on most are re-run cheaply where they can be. Then try to break two axioms (retro 14, W66), and update `AXIOMS.md`.
6. **Dreaming** (retro 4, W10, the CEO, 2026-11-25: "just look at the patterns and say, okay, well, these worked, so can we make some really cool ideas from our past ideas ... really creative, really abstract, really new and fun and different"): Claude reads all three logs, ideas, findings and hunches (they already consolidate what we've learned), and writes new ideas from them, outside the normal explore, brief and build path and not tied to any project. Each goes in `IDEAS.md` with its odds and the origin tag `dream, retro N`, so later retros can score dreamed ideas against the rest. **At least 8 dreams a retro, with no cap** (retro 7, W25, the CEO, 2026-12-01: "Yes I would approve to appropriately change the process to increase the number of ideas that come out of each retro (dream)"). At least one dream comes through each lens:
   - (a) a pattern that pays, taken to a level it hasn't reached;
   - (b) a failed bet or killed idea flipped: what its failure says is true instead;
   - (c) two findings from different levels (player, unit, team, coach, league), joined in one plain additive test;
   - (d) an analogy from another field;
   - (e) a settled finding attacked, with the test that would break it;
   - (f) a long shot, at odds under 20%;
   - (g) a free source we haven't read yet.

   Each dream gets odds, a middle and an 80% range, and its lens, plus a home under W24. A dream that fits no unrun build or batch goes to that retro's **dream batch**, `D<N>` in `NIGHT_BATCHES.md`, which runs in spare time like the other batches. **The check:** the floor stays while dreams pay at least half as often as ideas born in projects. Retro 9 scores the dreams tested by then and says whether the floor holds.
   **A blind read before dreams are homed** (retro 13, W64, the CEO, 2026-12-18: "I accept w64"): every dream round's tests are read blind (authors and ids removed, shuffled) by a model that wrote none of them. Each is scored for repeats, free-data testability and test quality (pass rule, null and planted check, target and yardstick, 0-2 each). A dream scoring 3 of 6 or less is rewritten or closed before it takes a home. **Opus dreams, Sonnet writes the tests** (retro 14, the CEO, 2026-12-22: "I think Opus should keep dreaming up the ideas ... And I think Sonnet can write the tests"). The blind reader is a fresh session that wrote neither.
7. **Pitches: new experts** (retro 10, W34, the CEO, 2026-12-08: "if you included a step where you brainstormed like 3 options for new projects or new experts that kind of piece together a bunch of ideas, a bunch of findings, a bunch of hunches, and some interesting causal methods, then I think I can say, hey, number 1 and number 2 are really good. Let's add those to our roadmap"). After dreaming, Claude writes **at least three pitches** for new experts or projects, plus one tempting but bad one. Each pitch joins findings, hunches and ideas the logs already hold; names the gap it fills (what we can't say today); brings a causal or exploratory method; says what it would feed and its cadence; and carries odds of a go and odds it ships something used downstream. At least one brings a source, a target or a design we haven't used (P34). The pitches come unranked (a taste call), and the CEO picks. **Two guards** (the CEO, 2026-12-08: "I like how you added those two guards"):
   - **A pick still goes through the kickoff** ("Starting a project": the usual way, analogies, the data menu, then the CEO's hunches). It enters the registry as `idea` and the roadmap as next. A pitch names gaps and methods, never hunches, so it doesn't anchor them. A pick's dreams and ideas go in the retro's dream batch, so its go test runs cheaply first.
   - **Each retro scores the past pitches:** picked, explored (go or no-go), and shipped downstream, so we learn whether pitches beat projects chosen the old way. A pitch not picked is written in the retro with its reason, and can come back.
8. **Generate new ideas** from the patterns (into `IDEAS.md`, as Claude's, tagged `retro N`) and write a prediction for every open idea and hunch.
9. **Update the findings table** (below) with everything the last two builds and the retro settled. **And list what's proven but not shipped** (retro 14, W68, the CEO, 2026-12-22: "I think that's very valuable"): every graduated idea that would change a shipped output and isn't in the shipped code yet, each with a home in an unrun build or batch.
10. **How we're working:** Claude asks the CEO how we've been doing, whether we're working well together, and whether a new pattern would help us find more in the data; then proposes workflow changes, which the CEO accepts, edits or rejects.

**Where an idea came from** (retro 4, the CEO, 2026-11-25): every idea in `IDEAS.md` carries an origin tag: `project` (born in an exploration, brief, build or spot-check), `retro N` (born in a retro's step 8 or its backlog work) or `dream, retro N` (step 6). Each retro scores how often each origin pays.

**The findings table** (retro 2, the CEO, 2026-11-20: "things need to aggregate, just like it needs to be hierarchical, or else you and I will basically miss the findings"). Findings are compressed in levels, like the models are: a project's files hold the detail; [`projects/FINDINGS.md`](projects/FINDINGS.md) holds one row per finding, and a short summary on top says, for each position, team and season level, what to use and what to ignore. Each row says what the measure or claim is, its level (player, position, team, season), how consistent it is, how much it predicts and what (in plain units), where it holds and where it doesn't, and where it came from (project, idea, hunch). `CONSISTENCY.md` stays the detail for consistency; the findings table points to it. Every project's done step adds its rows, so downstream models (fantasy, betting) read one page to know what to look at. **Settled findings only** (the CEO, 2026-11-20: "just things that you can trace back ... that's where we figured it out. Those were the assumptions. That's the methodology"): every row names the project, idea or hunch that holds its method and assumptions; when two rows conflict, the one with the weaker trail is marked unclear and both note it.

**One yardstick for incremental gains** (CEO, 2026-11-15; planned as `crude-forecaster` in the registry). PCF is many models feeding several products: general forecasts and diagnostics, summarized betting advice, a dashboard, a website. Until those exist, a crude and simple forecaster stands in for them, so every idea, hunch and expert can be scored the same way: what does it add to the crude forecast of yards (players' passing, rushing and receiving; a team's gained and allowed)? Yards only for now; fantasy points and game results can be added later (CEO, 2026-11-15). An expert's own no-noise target still decides whether it ships (rule k); the yardstick says how much it's worth downstream.

**The search loop** (W69, the CEO, 2026-12-22: "We can proceed with the loop format"; **parked 2026-12-24**: three laps, no new gain that held on unseen games, no fourth planned; the CEO: "We can park the search loop as not too helpful based on your audit"). Kept from it: quick checks of the CEO's football beliefs, locked scorers, and planted checks before a search. One lap was: the CEO aims it with a target and football beliefs, Opus writes a one-page card, one Sonnet session searches against a locked scorer, Opus examines at most two finalists on unseen games, and everyone learns from it. The rules, costs and improvement log: [`projects/loop/`](projects/loop/README.md).

**Two orchestrator chats, and sessions under them** (the CEO, 2026-12-16). Two Opus chats run indefinitely and only plan and manage. The **strategy chat** follows [`STRATEGY.md`](STRATEGY.md): brainstorms, kickoffs, hunches, explorations, briefs and retros with the CEO. The **build chat** follows [`BUILD.md`](BUILD.md): builds, night batches, reviews, spot-checks and merges. Both send the actual work (code, runs, tests, debugging, drafts) to Sonnet sessions they start, and archive each one once its work is reviewed. The CEO talks only to the two orchestrators. **If you are one of them, re-read your file after every compaction.** Files are the handoff and the memory: every decision goes into the project's files as it's made, and a session starts from those files and its brief. A hunch that comes up during a build is still recorded there and then, in the same `HUNCHES.md`.

**Assumptions first.** For any idea the CEO brings, Claude first states its assumptions, limitations and advantages, plus a simpler alternative if there is one. Then Claude recommends, and builds on the CEO's go. Claude pushes back when an idea won't work as stated.

**Brainstorm, then build.** For design decisions, Claude lays out options: the strong choices, plus a tempting but bad one that shows what separates good from bad. On taste calls, the CEO's instinct comes first. The CEO picks, then Claude writes or builds.

**Two loops: discover, then confirm.**
- **Discovery** is cheap and open: explorations, the CEO's hunches, the hypothesis log ([`projects/IDEAS.md`](projects/IDEAS.md)), and where each model misses. Its only bar is "is there any signal?" This is where new problems come from.
- **Confirmation** is strict: the harness, held-out weeks, the vault.
- A discovery result never counts as proof. The more ideas we try, the more the vault and the versions-tried count matter.

**Checks on Claude's work, before every merge:**
- **The case against:** Claude writes the strongest argument that the result is wrong or overstated (in RESULTS.md), so the CEO approves with it in view.
- **One spot-check:** the CEO picks one decision or finding, and Claude walks through it in depth: the rows, the alternative, what would change the answer.

**Needs CEO sign-off first:**
- a new layer or expert model
- changing what a target means
- adding a data source
- anything public-facing
- large technical changes (e.g. a new storage system, rewriting a shared module many projects depend on)

**Git.**
- Each mini-project gets its own branch.
- Claude commits freely on branches.
- The CEO reviews, and the branch merges to `main` only with the CEO's approval.
- **Merges are batched** (retro 6, W21, accepted 2026-11-28): a build merges `main` into its branch once, just before its own merge, not after every other merge. The strategy chat doesn't merge `main` into a branch it isn't building. (Merges were 13% of all tokens between retros 5 and 6.)
- **New ids start above every open branch** (retro 11, W36, accepted 2026-12-10): before a retro, batch or build writes new I-, F- or H-numbers, it reads the highest on every unmerged branch, and any a branch's RESULTS.md reserves, and starts above them, so two rows never share a number at merge.
- `main` always works.
- Claude never pushes to `main` on its own.

## Mini-project lifecycle

Every new mini-project, sub-problem, feature, model or domain gets an entry in [`projects/registry.yaml`](projects/registry.yaml) and moves through these statuses: **idea → exploring → brief → building → validating → done** (or **parked** / **dead_end**).

1. **Idea:** Claude opens with the usual way and 1–2 analogies, the CEO gives their hunches, and together we draft the brief ("Starting a project" above). It goes in the registry. A hypothesis smaller than a project goes in [`projects/IDEAS.md`](projects/IDEAS.md) instead, and graduates to the registry if a cheap check finds something.
2. **Exploring:** a time-boxed first look. Is the data there? Is there any signal at all? What does it assume? It tests each of the CEO's hunches and gives each a verdict. Claude writes a short exploration note ending in go / no-go. **It's a go unless there's literally zero signal.** The production version will be more thorough.
   - **Earlier-seasons fits by default** (retro 8, W27, accepted 2026-12-06): every fitted transform (a smoothing, a situation model, an expectation) is fit on earlier seasons only, from the first exploration on. A fit on the other seasons hid look-ahead and changed a verdict (H178, P30).
   - **The noise ceiling comes first** (CEO, 2026-11-15). Before any hunch is tested, the exploration measures how much room there is: what a hindsight oracle would remove from the target's error, how much the target repeats with itself (split halves), and how large the model's own fitting noise is (seeds, row order). Every gain is then read against that room and that noise. The go rule above doesn't change (CEO, 2026-11-15): what to do with a small room is the CEO's call in the moment, from the vision for the product, because "some experts can be useful for telling a coherent story rather than explicitly as a distinctive forecaster".
   - **The obvious-input check** (retro 2, the CEO, 2026-11-20): every new trait is tested beside the one input most likely to carry it already (usually volume, or the team's own rating), before a build is planned.
   - **A planted-effect check for every new null** (retro 12, W37, the CEO, 2026-12-13: "yes I approve of both"): before a test's shuffled or signal-free copies (or any new null) are trusted, they're run once on the real data with a known fake effect planted in it (a coach made 5% more aggressive, a receiver given a fixed extra share), and must find it at about its size, and find nothing when nothing's planted. Shuffled copies kept the signal they were meant to erase twice in two retros (P39).
   - **A look at the backlog first** (retro 2, the CEO, 2026-11-20): every exploration starts with a quick read of the open ideas in `IDEAS.md`. One that fits the exploration's data is checked there; none is required.
   - **Infrastructure projects** (scaffold, tracking, tooling) have no signal to find, so they get a **light exploration** instead: a quick descriptive profile of the data they touch (rows, columns, date ranges, level of detail, size). Small, but not skipped.
3. **Brief:** a one-pager the CEO helps write ([template](projects/_templates/BRIEF.md)), drafted at the idea stage and agreed after the exploration. It opens with the usual way, the analogies and the CEO's hunches, then covers the question, why it matters, **the terms** (standard ones linked to the glossary, new ones defined), assumptions, goals, what success and failure look like as tests, inputs and outputs, how it will be used, and **what it builds on**: earlier projects' findings, outputs and models, and what was already tried. Read [`projects/KNOWLEDGE.md`](projects/KNOWLEDGE.md) first.
4. **Building:** production-level code in the package, climbing the ladder (rule k), with every run tracked in MLflow.
   - **Every build runs the backlog** (the CEO, 2026-11-26: "Yes please always run and test all ideas from the backlog that are appropriate for a build and the ones specified in the brief"). A build tests the ideas its brief names, and every open idea in `IDEAS.md` that fits its data and code, each with odds written first. Its report lists each fitting idea it didn't run, with a one-line reason (a session of its own, the CEO's hold, out of the time box), so nothing routed to it goes quietly unrun.
   - **Increment bets start shrunk** (retro 12, W38, the CEO, 2026-12-13): when a build bets on an increment its exploration measured beside a strong baseline, the bet's middle starts at a fifth of the exploration's size, unless the build says why not (P38: traits keep, increments shrink).
   - **Gains per season** (retro 5, W13, accepted 2026-11-27): every build saves each tested input's gain for each test season beside the pooled gain, as a small table in its outputs, so a later retro can see whether a gain is spread over seasons or carried by one or two.
     - **A gain carried by one season stays a graduate, flagged small** (the CEO, 2026-11-28: "I think it should stay flagged as graduated but small. A finding or result can be real but inconsistent too."). When one or two seasons carry most of a clear gain, the idea still graduates, with a flag in its row and the report saying which seasons carry it; the next build that uses it confirms it.
     - **Weather inputs graduate on the forecast seasons only** (the CEO, 2026-11-30: "yes."): environment reads the archived forecast from 2022 and the observed weather before. Any input built from the weather (or a tax whose fit includes it) is reported on both eras and graduates only if it clears on 2022 on (decision 0063, call 16).
5. **Validating:** check the results against the brief's tests (rules c, d, k).
   - **The earlier-seasons check** (retro 5, W14, accepted 2026-11-27): where a build's walk already forecasts seasons before its test window, the shipped rungs are scored on those seasons too, before shipping, and reported beside the test seasons. It is a second held-out check that costs nothing; the 2025 vault stays closed. **A flag blocks shipping** (the CEO, 2026-11-28: "We should probably block the shipment and figure out how to resolve the issue unless I give the go ahead"): a rung that clears the test seasons but **reverses** on the earlier seasons (its interval there sits below zero) doesn't ship until the build finds and fixes the cause, or the CEO gives the go. A tie on the earlier seasons is reported, not blocked (the CEO, 2026-11-28: "the blocker should only cover reversals, not ties").
6. **Done:** Claude writes the technical results one-pager ([template](projects/_templates/RESULTS.md)) so no later project redoes the work. It covers numbered findings, where the model misses (a short fixed list of lenses), the case against the result, pitfalls, what could be improved, what we didn't look at, what not to redo, and the **interface card** (inputs, outputs, level of detail, interval, cadence, known-at, how to use it, where it feeds). It lists open questions for the CEO to answer. Then the findings go into `KNOWLEDGE.md`, new hypotheses into `IDEAS.md`, hunch verdicts into `HUNCHES.md`, new measures into `CONSISTENCY.md`, and the roadmap and registry are updated. Every second finished build triggers the retro ("The retro" above).

Each project's notes live in `projects/<id>/`: `EXPLORATION.md`, `BRIEF.md`, `RESULTS.md`.

## Definition of done

A mini-project is done when:
- [ ] The executive brief was agreed before building.
- [ ] Reusable code is in the package, with tests. Notebooks only explore.
- [ ] The point-in-time check passes: no feature uses post-kickoff information.
- [ ] Experts show held-out signal over a shuffled null and don't add noise. Products beat their simple baselines, or the baseline ships instead.
- [ ] A backtest, a calibration check and an uncertainty estimate are reported, with the vault result and the validation scorecard (`docs/VALIDATION.md`).
- [ ] Outputs (live and walk-forward history) are saved in the standard schema, versioned, and readable by higher layers. The champion model is registered in MLflow.
- [ ] Results pass the football sanity check.
- [ ] The technical results one-pager is written, its findings are in `KNOWLEDGE.md`, its new terms are in `GLOSSARY.md`, its interface card is in the registry, and the CEO's open questions are answered.
- [ ] The case against is written, and the CEO's spot-check is done.
- [ ] The exploration reported the noise ceiling, and every hunch and idea had a confidence and an expected size written before its test.
- [ ] Every hunch in the brief has a verdict in `HUNCHES.md`, and the CEO has seen the branch's technical calls.
- [ ] The registry and roadmap are updated, and the CEO approved the merge.

## Where things live

Items marked *(planned)* don't exist yet. The full code layout is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

```
pcf/
  CLAUDE.md           ← this charter
  STRATEGY.md         the strategy chat's role file
  BUILD.md            the build chat's role file
  docs/               project-wide docs, linked below
    decisions/        one short note per technical decision, with the reason
  projects/
    registry.yaml     ← single source of truth for every project's status, dependencies and interface
    KNOWLEDGE.md      ← every finding from every finished project. Read before any brief.
    IDEAS.md          hypotheses to test: football hunches and patterns in model misses
    NIGHT_BATCHES.md  every open idea's home: the builds and the named night batches that test them (W17)
    HUNCHES.md        the scoreboard of unconventional bets: what we tried against convention, and whether it held
    RETRO.md          the retro: patterns across hunches and ideas, predictions for open ones, how they scored, workflow changes
    CONSISTENCY.md    every measure we've built: does it repeat week to week and season to season (signal), or not (noise)?
    AXIOMS.md         the evidence behind the twelve axioms above, and what would change our mind
    FINDINGS.md       the top of the findings hierarchy: one row per finding, and what to use or ignore per position, team and season
    _templates/       BRIEF.md and RESULTS.md templates
    <id>/             each project's EXPLORATION.md, BRIEF.md, RESULTS.md, explore/
  src/pcf/            the package: core, data, experts, composites, products, validation (setup: README.md)
  tests/              pytest, mirroring src/pcf/
  data/               (gitignored) raw, interim, tables, features, outputs, mlflow, ledger, logs
```

## Further reading

- [`docs/VISION.md`](docs/VISION.md): the north star, in the CEO's words. Read it when a tradeoff isn't settled by the rules above.
- [`docs/ROADMAP.md`](docs/ROADMAP.md): now / next / later, milestones, CEO decisions, dead ends
- [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md): every source, its tier, years, update timing, **known-at rule**, how ids join, and known gaps. Read it before using any data.
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): code layout, storage, the `as_of` gateway and leakage checks, the expert contract, MLflow, the knowledge tree, the ladder, and how it runs. Read it before writing package code.
- [`docs/VALIDATION.md`](docs/VALIDATION.md): the bar every model must clear: the vault, walk-forward backtests, scores, what "beats" means, signal and no-noise tests, baselines, calibration, betting evaluation, leakage thresholds, sanity review, the scorecard. Read it before validating anything.
- [`docs/OLD_INVENTORY.md`](docs/OLD_INVENTORY.md): the salvage map of `old/`: the core models' goals, the functions to port (copy, test, then improve), old data for research only, and lessons learned. Read it before touching anything `old/` did.
- [`docs/CONVENTIONS.md`](docs/CONVENTIONS.md): code style, naming (ids, columns, units), how functions behave, tests, notebooks, git. Read it before writing code.
- [`docs/GLOSSARY.md`](docs/GLOSSARY.md): every term, with its nflverse column and how PCF uses it. Read it when a term is unclear.
