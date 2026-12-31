# Retro: what the record says, and what to try next

> The loop that learns from our own log (CLAUDE.md, "The retro"). After every second finished build (W12, retro 4) Claude reads every hunch, idea, finding and verdict, and writes here: how the last predictions scored, which kinds of bets hold, a prediction for every open idea and hunch, new ideas, and proposed changes to how we work.

- **A pattern is a hypothesis, not a finding.** It was fitted after the fact, on a few dozen verdicts that come in clusters (one project can supply most of a pattern). It earns trust only by predicting verdicts before they're known, which is what the predictions table is for.
- **Confidence means:** low, medium, high: roughly 60%, 75%, 90% sure the stated outcome happens. A retro scores them by counting how many in each band came true.
- **Where things go:** new ideas go in [IDEAS.md](IDEAS.md) as Claude's (I46 on); the CEO's edits can turn one into a hunch ([HUNCHES.md](HUNCHES.md)). Accepted workflow changes go in `CLAUDE.md`.
- **Next retro:** after the second project finished from 2026-11-15 on. That point came on 2026-11-19 (`crude-forecaster` and `context-live`). **The CEO postponed it** the same day: "I would personally like to hold off on the retro analysis number 2 ... I want to do VOE and maybe one other cousin, or maybe even some explorations first ... So I would like to push out retro number 2. We can do that later after we learn a lot from VOE and some experiments." Retro 2 runs after VOE and one or two of its cousins (`projects/voe/BRIEF.md`). **The CEO started it on 2026-11-20**, when VOE was paused: "let's start the retro 2 now, the retro analysis, and kind of look back. Keep asking me questions, keep telling me the limitations, keep telling me the constraints, the assumptions, because anytime I can push back, then we're getting value, and anytime you push back on me, then we're hopefully getting value and we're staying true and we're staying valid." Retro 3 comes after the next two finished projects. **Retro 3** came due on 2026-11-22 (`context-retro` and `opportunity-quality`) and the CEO started it on 2026-11-23. **Retro 5** ran 2026-11-26 to 27, after `vacated-opportunity`, `skill-over-expected` and `stabilization`, and was closed by the CEO on 2026-11-27 ("Yes you can merge, retro can be closed and you can tidy up!"); retro 6 comes after the next two finished builds (W12). **Retro 6** ran 2026-11-28, after `environment` and `aging` (the CEO: "Retro 6 now please."); retro 7 comes after the next two finished builds. **Retro 7** ran 2026-12-01, after `qb-talent`, `line-play`, `dline-play` and `player-opportunity` (four builds: it was due after the second; the CEO: "Can we do another retro now, shouldn't it trigger after this morning's builds?"); retro 8 comes after the next two finished builds. **Retro 8** ran 2026-12-06, after `game-replay`, `voe` and `player-opportunity`'s second round. **Retro 9** ran 2026-12-07, called early by the CEO after four night batches (no build had finished). **Retro 10** ran 2026-12-08, due by W31 after five night batches; it trialled the CEO's new step, pitches for new experts (W34).

**Set for retro 13 (the CEO, 2026-12-15):** "For the next retro, I think it would be very interesting to look at Haiku versus Sonnet versus Opus for dreaming tests. And I would also be curious about the testing of the ideas. So can Haiku create a good test and a good measurable process for the idea?"
- **The design.** Haiku 5.5, Sonnet 5.5 and Opus 5.5 each dream from the same logs (IDEAS, FINDINGS, HUNCHES) with the same lenses (a-g) and the same floor (8 dreams). Each dream must carry a test: its pass rule, the data, the null and the W37 planted check.
  - Rows are tagged `dream, retro 13, <model>`, so the record scores the models apart. Opus, as the retro's writer, reads the other two only after writing its own.
- **Scored at retro 13, before anything runs:**
  - repeats (already tested or killed in the logs);
  - testable on free data (no data wall);
  - test quality: a pass rule fixed before the run, a null that a planted effect could pass, and the right yardstick (W32 where it applies). Read blind to the model.
- **Scored when they run:** paid against odds, by model.
- **Claude's odds, 2026-12-15:**
  - Haiku's dreams pay at least half as often as Opus's: 35%.
  - Haiku's tests pass the quality read as often as Opus's: 25%.
  - Sonnet within 10 points of Opus on both: 55%.

---

## Retro 17 (2026-12-31)

**Why now:** five builds finished since retro 16 (fantasy-projections, game-simulator, team-capital, play-caller v1, scorekeeper v1). The CEO: "can you focus on always the causal methods and the play lab and how we can improve BOE and core ... how can we make this principal component football project easy for you, being Claude, to orchestrate and manage?" ("BOE and core" read as VOE and WAR.)

**How it ran:** in the strategy chat. Ideas were scored by rule from their own rows, with nine fixed by hand ([`ideas.csv`](retro/retro17/ideas.csv)). The rehearsal's odds were committed before its numbers ([`RULES.md`](retro/retro17/RULES.md)).

### In short
- **WAR forecasts better than it did; VOE got cleaner, not better at forecasting.** WAR's gains came from putting our own experts into it and from knowing the opponent.
- **Causal tests that compare plays inside one game settle questions. Tests built on absences and team changes mostly can't see.**
- **The play lab has not improved VOE or WAR.** Its best use so far is testing our methods where the truth is known.
- **61% of the CEO's closed hunches couldn't be answered with our data.** That is the biggest waste, ahead of anything a tool can save.
- **Built: `pcf brain`,** which reads and writes the logs a row at a time. It sends back a quarter of the text.

### The predictions, scored
| | Closed | Couldn't tell | Settled | Held | Average odds |
|---|---|---|---|---|---|
| The CEO's hunches (counted by hand, about) | 41 | 25 | 16 | 7 (44%) | 37% |
| Claude's ideas | 283 | 55 | 220 | 88 (40%) | 45% |
| of which play lab building bets | 168 | 9 | 151 | 59 (39%) | 44% |

Eight ideas had no odds on file, and 16 closed before retro 16 but merged after it are left out.

**Claude's odds are close to right:** ideas given 25% or less held 7% of the time; 26-40%, 30%; 41-60%, 50%; above 60%, 68%. The top band is still a little high.

### Causal methods
23 cause ideas closed. 16 couldn't tell, and 4 of the 7 that settled held (two halves count as one).
- **What settled:** half of what a hit costs a throw is the worse throw itself (I1678). Beyond the shorter distance, a good run earns nothing on the next pass (I1723). Losing an interior lineman mid-game costs about 0.29 yards a run (I1268, no comparison group).
- **What couldn't:** planned rest, mid-game exits and lineup swaps, for lack of clean cases.
- **So:** start from changes inside one game, and pool positions before asking about one.

### The play lab
$61 of the $335, 18%.
- **It gave:** believable runs and pass rushes by the CEO's eye, and one real measurement (pressure rises with each extra rusher at the same hold time, F1802).
- **It also tested a credit method against known truth (I2000).** Half sacks and half pressures beats pressures alone only if finishing is a big skill.
- **The rehearsal then checked that skill on real careers.** For edge rushers it isn't there (F1942). Lab and real data together answered what neither could alone. That is the pattern to repeat.
- **It hasn't given:** a joined 22-man pass play, a receivers lab that fits, or a gain in VOE or WAR.

### VOE and WAR
- **WAR:** version 5, quarterback seat, +1.18%. Version 6, knows the opponent, +9.60% of the defense's error. Version 7, backs' catches.
- **VOE:** version 3, run defense. Version 4, half each on a pass, so no pass is paid twice.
- **Not shown:** one pass rush rating from both, pressures alone, capping big plays, holding back the opponent step.
- **Next for VOE:** I2030, credit hits and pressures but not finishing.
- **Next for WAR:** I1277, opposing receivers who are out.

### The backlog
12 ideas closed: five we can't see, seven tied to a lab with no next version. 14 hunches have no verdict: H18, H141, H370, H371, H381, H385, H389 to H393, H395, H410, H411. H410 and H411 still need the CEO's confidence.

**Proven, not shipped:** nothing new. I1277 is unrun, not proven.

### Patterns
- **P43 (combining pays more than one more column): holds, thin.** 3 of 5 against 0 of 1.
- **P44 (results change in new designs): not counted this time.**
- **P46 (at most 4 of the next 20 columns and methods hold): failed.** Already 6 of 14.
- **P47 (under a fifth of hunches end unsettled): failed badly.** About 25 of 41. The check saves the run, not the session around it.
- **P48 (new): the design decides whether we get an answer.** Of the next 10 cause tests, those inside one game settle at least twice as often as those built on absences or moves. Claude's odds: 65%.

### Rehearsal ([`rehearsal.txt`](retro/retro17/rehearsal.txt))
- **F1956 attacked, stronger for edge rushers.** Across careers, sacks per pressure repeat at +0.01 (-0.22 to +0.24). Claude gave 60% that a career would show some skill: wrong. For interior men it's unsettled (+0.18, -0.22 to +0.51).
- **Axiom 1 attacked, one exception.** Edge rushers keep 82% of their season-to-season link after a move, interior men 59%. Claude's 75% that movers keep 70%: right for edge, wrong inside (F1943).
- Only two were attacked. Retro 16's three were not re-run.

### Where the tokens go
$335 at list prices since retro 16: new text read in 45%, re-reading what's in memory 29%, writing 25%.
- **Every session starts about 79,000 tokens full,** before it does anything. That standing load is 44% of all the text processed.
- **The strategy chat is 32%.** Session notes started 43% of its spending ($47, 109 notes), against $60 for the CEO's own messages.
- **Coming back after an idle hour, or after a compaction,** re-reads everything: $27, 8%.
- **The logs were 42% of what this chat's tools read.**

### The brain, as it stands
| Part | In the project | State |
|---|---|---|
| Memory | hunches, ideas, findings, decisions | `pcf brain` finds one row without opening the book |
| Reflexes | the vault lock, the visibility check, `brain check` | code only, no Claude |
| Senses | the experts, each trained and tested alone | work apart |
| Judgment | VOE and WAR, reading the experts | WAR reads our quarterback expert; most other seats don't |
| Imagination | the play lab, the game simulator | tests methods; not wired in |
| Attention | strategy and build chats | expensive; should see less |

**The missing part is translation:** experts speak in different units (yards, points, rates), so joining two takes a custom script each time. Pitch W is that part.

### Dreams
Eight: [`dreams17/opus.md`](retro/dreams17/opus.md). Two earlier sets still wait for tests and a blind read. See W81.

### Pitches (unranked; the CEO picks)
Retro 16's T, U and V were all picked. T became WAR's quarterback seat and U the `shifts` tests; V is unbuilt.
- **W. `translator`: one shared table for every expert.** Player or team, week, the rating in points a game, its range, and how well it carries to a new team. **Gap:** joining two experts takes custom code. **Feeds** VOE, WAR and the simulator. Go 80%; used downstream 65%. **Against:** some ratings lose meaning when forced into points.
- **X. `pressure-chain`: one pass rush followed step by step.** Rush, time, hit, decision, throw, result, all inside one game. **Joins** I1678, F1802, F1942. **Feeds** VOE's pass rush and WAR's defense. Go 50%; downstream 35%. **Against:** we can't see who blocked whom.
- **Y. `method-exam`: the play lab as an exam for credit methods.** Known credit goes in; VOE's and WAR's methods must find it, one job at a time. **Feeds** ranges in both. Go 65%; downstream 40%. **Against:** passing in the lab doesn't prove it on real plays.
**W, X and Y are all picked** (the CEO, 2026-12-31: "I love all 3 expert proposals. I think we should start with the translator."). In the registry as `idea`.

- **The tempting bad one: train VOE on a million play lab plays.** It would learn our assumptions and hand them back as findings.

### How we work: proposals
- **W77: every chat and session reads and writes the logs through `pcf brain`,** and a session starts from `brain start` instead of whole files.
- **W78: the play lab's building bets stay in the lab's own file.** Only claims about football or method get a row in `IDEAS.md`. They were 59% of the ideas closed.
- **W79: check what we can see before a session starts.** If the planted effect can't be found, the hunch is parked the same day, with what data would settle it.
- **W80: a session reports once, at the end, in 15 lines or fewer,** unless it is blocked.
- **W81: dreams go straight to the autopilot's cards,** where the visibility check and written rules replace the blind read that the last two retros skipped.

**W77 to W81 are all accepted and in force** (the CEO, 2026-12-31: "I accept all workflow proposals").

### More ways to be a brain (the CEO asked before closing the retro; proposed)
Measured first, on the scripts and transcripts since retro 16.
- **W82, muscle memory: one shared test kit.** Sessions wrote 474 new scripts (3.0 million characters). By a word search, 138 mention a planted check, 106 deal with movers, 88 shuffle, 75 draw resamples; 8 import our shared test code. Turn the most repeated tests into tested functions: did it follow him to a new team, does it repeat, can we see it, is the gain real. A script becomes a few lines, and every test uses the same math. Claude's odds that it halves the characters written per test: 60%.
- **W83, surprise gets attention.** Every test already has odds and a range. A result inside its range is filed by code; only surprises, failures and blocks go to the Opus chat. It goes further than W80.
- **W84, sleep.** Once a retro, boil the 858 findings down to one short page a topic (pass rush, quarterback, coverage): what we believe, how sure, what would change it. Sessions read the page; the rows stay as evidence. **Risk:** a tidy summary can hide a disagreement, so each line names its rows and conflicts are listed first.
- **Smaller working memory, not proposed as a rule yet.** Keeping every chat under 120,000 tokens would save at most $35 of the $335, before the cost of restarting. Sessions already start at 79,000, so there is little room until that shrinks.
- **The tempting bad one: a swarm of agents that talk to each other.** It looks like a brain, but each agent loads 79,000 tokens before it thinks, and talk between sessions is already a large cost.

**W82 to W84 are accepted** (the CEO, 2026-12-31: "Accept all three"). The kit's brief: [`test-kit/BRIEF.md`](test-kit/BRIEF.md). The first topic page: [`topics/pass-rush.md`](topics/pass-rush.md).

### What we expected, and what went against it
- **Expected:** combining pays; absences are hard to see.
- **Against:** new methods held about half the time, far above the 1 in 8 retro 16 predicted. Claude expected some finishing skill over a career and found none for edge rushers.

### The case against this retro
- The CEO's hunches were counted by one reader, by hand.
- `pcf brain`'s saving is a replay, not yet a week of real use. Lookups by id are only part of the cost: about 0.55 million tokens in five days, a few percent at most.
- "Couldn't tell" may hide small real effects.
- 55 edge men can't rule out a small finishing skill of 3 points or less.
- P46 was scored on 14 bets, not the 20 it named.

---

## Retro 16 (2026-12-26)

**Why now:** four night batches since retro 15 (N20, N28, N29, D14), and the CEO: "can you start the next retro and report findings here?"

**How it ran:** in the strategy chat. Every bet closed since retro 15 was scored from its own row ([`scores.csv`](retro/retro16/scores.csv), sorted by hand). The CEO's mixture-of-experts question got its own test, rules and odds first ([`MIXTURE.md`](player-or-team/MIXTURE.md)).

### In short
- **The CEO's odds matched the results on average:** 32% held, at an average confidence of 32% (retro 15: 24% at 33%).
- **Claude's ideas held 21% at average odds of 40%.** Far too hopeful, mostly on new stats and new methods.
- **Joining what we already have pays; adding a stat or a method almost never does.**
- **A third of the CEO's hunches couldn't be settled.** We ran tests too weak to see the answer.
- **The mixture idea is half right, and the half that's right is worth having:** our quarterback expert in WAR's quarterback seat takes 1.56% off the offense's error, 4.2% when a backup starts.

### The predictions, scored

| Who | Closed | Settled | Held | Average odds | Average squared gap |
|---|---|---|---|---|---|
| The CEO's hunches | 53 | 34 | **32%** | 32% | 0.249 |
| Claude, on the same 34 | | | | 41% | 0.159 |
| Claude's ideas | | 72 | **21%** | 40% | |

- **Two different skills.** The CEO's average is right, but their higher odds don't mark the better hunches: above 40% confidence, 1 of 6 held. Claude's average is too high, but Claude sorts them better (gap 0.090, 90% 0.037 to 0.144).
- **Where the CEO's eye is best:** whose a thing is, the player's or the team's: 7 of 15 held at 33%.
- **Claude's 80% ranges** caught 27 of 40 results (68%).

| Claude's ideas, by kind | Held | Average odds |
|---|---|---|
| Combine what we have | **3 of 4** | |
| Football claims | 7 of 20 | 44% |
| Causes | 2 of 5 | |
| One more column | **4 of 34** | 36% |
| A new method | **1 of 13** | 43% |

Dreams, counted across those kinds: 3 of 9. **N28, wiring in what was already proven, is scored apart: 6 of 7 shipped**, against 3 expected.

### The CEO's question: should VOE or WAR be a mixture of experts?
"should we think of either voe or war as a mixture of experts to help strengthen the two respective models and experts?"

- **Yes, by position.** WAR already has one reader for each position group. Swapping in our best expert at quarterback gains 1.56% (1.08 to 2.03), in all five seasons, and a separate rebuild gives 1.51%.
- **No, as a referee.** A model that learns when to trust VOE and when WAR loses to WAR alone (-0.24%).
- The two line experts: +0.16%, not shown.

### The backlog
Six closed rows left Open: I1216 to I1218 (already decided) and I1211, I1212, I1220 (no unrun home, or answered). I1221 gets a home, night batch N31. H325 has a proposed verdict: real, doesn't pay.

**Proven, not shipped:** the quarterback's seat (F1171), whose home is I1258. N28 shipped six of the seven retro 15 listed.

### Patterns
- **P43 (combining pays at least twice as often as one more column): held.** 3 of 4 against 4 of 34.
- **P44 (results change in new designs): not settled.** 7 changed results by a hand count, 5 of them in first-time designs. It needs 10.
- **P45 (a number beats a word): unclear.** The run page's exam couldn't separate the two.
- **P46 (new): a new column or method is about a 1 in 8 bet, whatever Claude's gut says.** It predicts that at most 4 of the next 20 hold. The CEO ruled out fixed shading (W20), so Claude reads this rate before writing odds and the odds stay a gut call.
- **P47 (new): unsettled hunches come from tests we could have known were too weak.** It predicts that with W74 below, under a fifth of the next 20 hunches end unsettled.

### Rehearsal ([`rehearsal.txt`](retro/retro16/rehearsal.txt), new code, 2009-2024)
- **F1, target share follows the receiver: reproduces** (0.72 stayed, 0.60 moved).
- **F15, yards a carry barely repeats: reproduces** (0.23).
- **F633, a quarterback's absence: reproduces** (-3.0 points, 2.3 to 3.6; it said 3.1).
- **Axiom 1 attacked, came out stronger.** Depth of target follows a receiver to a new team (0.60). What he gains beyond that depth doesn't (0.06).
- **Axiom 11 attacked, held:** the learned gate lost.
- **F14 is now unclear:** F661 contradicts it with a stronger test. The rest of the table was not re-read.

### Dreams
Eight, leaning on VOE and WAR: [`dreams16/opus.md`](retro/dreams16/opus.md). They wait, with retro 15's eight, for their tests and the blind read. **That step is one retro behind.**

### Pitches (unranked; the CEO picks)
**Retro 15's, scored:** Q was picked and explored; its table of causes passed 0 kinds of change, so nothing downstream uses it. R and S weren't picked.

- **T. `seats`: WAR's weekly forecast as a team of specialists.** Each position's seat goes to our best expert for it, and every seat must earn its place. **Gap:** the experts are built and WAR doesn't read them. **Joins** F1171, F1172, F1050. **Feeds** the game simulator and betting. In season. Go 85%; used downstream 60%. **Against:** after the quarterback the gains may be tiny.
- **U. `shifts`: what a defender does to the same game when he sits.** Defensive linemen rotate, so compare one defense with him on and off the field on the same day. **Gap:** we can't split a defender from his team (F752, F1144). **A design we haven't used.** Between seasons, since it needs who was on the field. Go 40%; downstream 25%. **Against:** coaches rest men on certain downs, and one game holds few plays.
- **V. `lineup-odds`: a forecast that knows who might not play.** Draw many Sundays from the injury report, each with its own lineup, and pass the whole spread down. **Gap:** we treat the starter as known, and backup weeks are where the quarterback's seat gained most. **Joins** F53, F633, F1171. In season. Go 65%; downstream 55%. **Against:** outside quarterback, most absences barely move the score (axiom 9).
**T, U and V are all picked** (the CEO, 2026-12-26: "All three of the proposed experts from the retro are interesting and I would love to pursue them."). In the registry as `idea`; each still gets its kickoff and the CEO's hunches.

- **The tempting bad one: one big network that weighs every expert on every play.** It's the textbook mixture of experts. We have about 500 team-games a season, the small version just lost, and it would hide which expert was wrong.

### How we work: proposals
- **W73, the shorter charter: accepted and in force** (the CEO, 2026-12-26: "Yes we should replace the current charter with the shorter one."). It is over 40% shorter; the old wording is kept in full in [`CHARTER_HISTORY.md`](../docs/CHARTER_HISTORY.md).
- **W74, can we see it? Accepted and in force** (the CEO, 2026-12-26: "I accept all three workflows"). Before a hunch or idea is tested, plant an effect of the size we expect. If the test can't find it, say so and look for a better test, rather than run it and call it unclear.

- **W75: the autopilot, accepted** (the CEO, 2026-12-26: "Please start building the autopilot"). Code finds the gaps and runs the tests, Claude writes the cards and reasons about results, the CEO reads one page a week. Plan: [`autopilot/PLAN.md`](autopilot/PLAN.md).
- **W76: the vault rolls week by week. The CEO's rule** (2026-12-29: "I want the vault to roll with time as the new season progresses. So right now we are 16 weeks completed into the 2026 season therefore we can only see the first 16 weeks of the 2025 season."). It replaces the same day's first version, which opened all of 2025. Details and limits: [decision 0157](../docs/decisions/0157-vault-2026.md).

### What it cost
About $272 at list prices since retro 15 (33 sessions, two days). The strategy chat was 34% and the build chat 12%, so 46% together, against half at retro 15.

### What we expected, and what went against it
- **Expected:** combining pays, columns don't, Claude's odds run high. All three held.
- **Against:** Claude gave the quarterback's seat +0.9% and got +1.56%. And WAR alone matches WAR plus VOE, so for next week's game VOE adds nothing we can see.

### The case against this retro
- Outcomes and kinds were sorted by one reader, after the results. "In part" counts as half.
- Dropping 19 unsettled hunches could flatter or hurt the CEO's record; we can't tell which.
- 3 of 4 is a tiny sample for "combining pays". It leans on N28 and earlier retros.
- The quarterback expert was improved on the same seasons the seat was tested on.
- The dreams skipped their blind read again.

---

## Retro 15 (2026-12-24)

**Why now:** the CEO asked for an audit of how we work: "We need to audit almost everything we do and analyze our processes", then "Please start retro 15 as that audit". One build early by the usual rule.

**How it ran:** the plan and Claude's odds came first ([`retro15_plan.md`](retro/retro15_plan.md)). Two Sonnet sessions did the counting (`retro/retro15_draft.md`, branch `claude/retro15-counts-fad871`, aa331960) and the audit of rules, causes and the brain (`retro/retro15_audit.md`, `claude/retro15-audit-f862bf`, 74bc67b8). Both merged here 2026-12-24 (the CEO: "Yes you may merge the two branches"). The strategy chat rechecked the parts marked below and wrote the rest.

### The audit's answers

**1. What each way of working gave back since retro 13** (list prices, not what the plan charges)

| Way | List cost | Ideas that held | What it gave |
|---|---|---|---|
| Ordinary projects (explore, brief, build) | $39 | 17 of 47 | player-opportunity's new version |
| Night batches | $35 | 11 of 51 | smaller range and touchdown fixes, shipped |
| The search loop | $27 | 4 of 21 | nothing new |
| The funnel of small agents | $14 | 1 of 1 | the lead for our largest gain (F1050) |
| The pass map | $9 | 3.5 of 5 | understanding; no forecast improved |
| **The two Opus chats and their reviews** | **$135 of $273** | | direction, reviews, writing |

- **Half the cost is the two Opus chats.** That share includes the reviews, which is where wrong results get caught.
- **Cost per idea misleads.** The funnel looks worst on it and led to the largest gain. One lucky lead isn't proof of the funnel either.

**2. What survived a second look.** 15 results changed at a review or re-run (9 at retro 14, over its own window). They came from new designs: the loop 4, team capital 4, the pass map 3, the simulator 2. Builds with a written rule had none. **So review belongs where the design is new.**

**3. Which rules earn their place.** Of 61, 36 have a recorded save, 5 are guards that show nothing when they work, and 20 have no record. The charter could be about a quarter shorter, mostly by moving history out. One reader's judgement, not checked by a second.

**4. Who is good at what** (kinds were tagged after the results, so this describes, it doesn't prove)
- **The CEO's football claims held 35%, at an average confidence of 35%.** Since retro 14 the CEO's odds were also closer to the truth than Claude's (average squared gap 0.098 against 0.118, 21 hunches). Over the longer window Claude was closer on 22 and the CEO on 13.
- **"It matters only when" claims:** none of 8 held in full, two in part. Axiom 5 again.
- **Claude's ideas:** combining what we have held 13 of 25. Adding one more column held 4 of 41.

**5. Does the brain work? Not this page, not yet.** *Rechecked: the scores reproduce.*

| Reader had | Average squared gap (lower is better) |
|---|---|
| All our lists | 0.156 |
| Nothing | 0.218 |
| The pass map | 0.232 |

- The map trailed the lists by 0.076 (0.042 to 0.118) and was better on 6 of 29 questions. Against nothing it was a tie.
- **What I found in the packets:** no odds had leaked. But the lists carry a short evidence note ("seen before the odds") beside each tested hunch, picked for that very question. The map has none, and the lists are about 100 times longer. So this shows the page left out what matters, not that a brain can't work.
- **The largest single miss teaches the lesson.** Asked whether the two calls explain at least half a percent of a play, the map's readers said 75% and the lists' readers 19%. The answer was no. The page said the calls matter and gave no size.

**6. How causal is what we know? 115 of 594 findings, 19%,** rest on a change, a matched comparison or a person who moved. We're fair at **whose** a thing is and weak at **what moves what**: the pass map's arrows between steps have almost nothing under them. Findings from movers changed most often at a second look (7 of 10), because movers are few. Being causal doesn't make a finding sturdy.

**Claude's odds, scored**

| Claim | Odds | Result |
|---|---|---|
| Ordinary projects cost the fewest tokens per idea that held | 65% | Held, by almost nothing over the pass map |
| A third of the rules have no recorded save | 60% | Held at 41%; 33% without the guards |
| Under a fifth of findings are causal | 55% | Held, by four rows: a coin flip |
| Causal findings changed less at a second look | 45% | Failed |
| The CEO's football claims beat method suggestions | 70% | Held, 35% against 25%, on only 6 methods |
| The map's readers beat the lists' | 40% | Failed |

### The backlog and the predictions

57 open ideas and 9 open hunches; 93 rows closed since retro 14.
- **Claude's ideas** held 41% at average odds of 42%. **The CEO's hunches** held 24% at 33%. Claude gave the same hunches 45%, so Claude was too generous.
- **Claude's 80% ranges** held 71% of results, and only 7 of 17 in explorations.
- **New homes:** N28 (wire in what's proven) and N29 (the football checks left over). I1144 waits for 2025 deals. The ideas for the simulator's second version are decided when its first is built.
- **Moved:** I1088, I1089, I1118, I1120 and I1122 from Graduated to Killed.

### The patterns

- **P42 (Claude's middle odds are too high): retired.** 8 of the next 18 held, so its limit of 35% can't be met.
- **P43 (combining pays, one more column mostly doesn't): leaning yes.** 5 of 8 against 3 of 19 since retro 14. Ranges, which it lumped in, held 2 of 12 over the longer window, so it's combining alone. The tags it asked for were never written; they start with this retro's rows.
- **P44 (new): new designs are where results change.** It predicts that of the next 10 results changed at a review, at least 7 come from a design used for the first time.
- **P45 (new): a number on the page beats a word.** It predicts that a map whose every link carries a size ties or beats a page-sized summary of the lists.

### Proven but not shipped

Eight graduated ideas had no live home, five of them behind the parked `team-strength`. *Rechecked in the code: the QB rushing row is built, and nothing reads it.* It takes 2.8% off the squared error on QB rushing yards (F974). All go to **N28**: I961 with I1060, I185, I612, I247, I54, I41 and I384.

### Rehearsal

F1050 and F1017 both reproduce, and F1017 also holds on 2019-2024, which it never used (-14.8 points of pass share). The rest of the findings table had a keyword scan only, and no axiom was attacked.

### Dreams

Eight, leaning toward causes: [`retro/dreams15/opus.md`](retro/dreams15/opus.md). They wait for their tests and the blind read before they get rows and homes.

### Pitches (unranked; the CEO picks)

- **Q. `natural-experiments`: football's own experiments.** One dated table of everything that changed while the rest stayed put: a starter out, a play caller replaced, a rule changed, a mid-season trade. **Gap:** each causal test now builds its own table, and arrows go untested. **Joins** F656, F928, F390, I1143. **Feeds** every page of the brain and every causal gate. **Method:** each change beside matched teams with no change. Go 75%; used downstream 60%. **Against:** changes are rarely random; injured lines were often bad already.
  **Picked 2026-12-24** (the CEO: "Let's do 3 and 6 now"), with the older-seasons batch (H325).
- **R. `defense-attention`: whom does a defense fear?** Where it spends its men (the box, safeties, extra rushers) as a response to the offense in front of it. **Gap:** we treat the defense's setup as its own choice. **Joins** F414, F565, I1168. **Method:** the same defense before and after an opponent loses a star. Go 50%; downstream 20%. **Against:** axioms 4 and 5, and no data on who covered whom.
- **S. `arrivals`: the first eight games of a new man.** How fast playing time, role and results settle after a trade, signing or call-up. **Joins** F1024, F1018, I1166, I1146. **Method:** mid-season arrivals against matched men who stayed. Go 60%; downstream 40%. **Against:** `player-opportunity` may already catch most of it by the third week.
- **The tempting bad one: let an algorithm draw the cause map.** Feed every column to software that finds causes. It needs every important thing to be measured, and blocking and coverage aren't, so it would draw confident arrows that are wrong.

### How we work: proposals, all three accepted

The CEO, 2026-12-24: "I approve of your three workflow proposals." The CEO added a fourth, now [`WHAT_NOT_TO_DO.md`](WHAT_NOT_TO_DO.md): "I think it would be helpful to have a short markdown that explains what to not do just as we explain everywhere else 'what to do.' This will help us remember what fails and why." The shorter charter (W73) isn't written yet; the CEO sees it before it replaces this one.

- **W71: the brain, second try, built on causes.** One page for each part of football. Every arrow carries a size, the kind of evidence, and what would move if you changed it. A test runs only if it could change a line on the page. The exam is written before the page, and the page faces a summary of the lists of the same length. Claude's odds the run page wins: 45%. **Result, 2026-12-24: unclear** (error 0.139 with the page, 0.145 with the summary; [`EXAM_RESULT.md`](maps/run/EXAM_RESULT.md)). If two pages in a row lose, we stop making them.
- **W72: look for the change first.** Before testing "X drives Y", list the times football changed X for us. If there are none, the page says "goes together" and we don't claim a cause.
- **W73: cut the charter by about a quarter.** History and quotes move to a file of their own, linked from each rule. The CEO's limits don't change, and the CEO sees the cut version before it replaces this one.

**Technical, decided by Claude (veto any):** the Opus chats read session summaries and recheck only what would change a decision; Opus review time goes first to new designs; rows carry a kind tag (`combine`, `range`, `column`, `cause`) when written.

### The case against this retro

- The kinds, the rule records and the "changed" counts are one reader's hand sorting, much of it done after the results.
- 29 questions in 12 groups, about passing only, is a small exam.
- Costs were assigned by folder name, and fantasy projections has spent tokens without results yet.
- Claude proposes a second try at an idea that just failed its test. The reason given (no sizes on the page) was found after seeing the scores. That's why W71 has a stop rule.

---

## Retro 14 (2026-12-22)

**Why now:** the fourth-batch rule (N24, D13, N25 and N26 ran since retro 13). The CEO, 2026-12-22: "yes, let's start retro 14".

**How it ran:**
- A Sonnet session did steps 1, 2, step 3's list and step 5: `retro/retro14_draft.md` and `retro/explore/retro14_*`, on `claude/retro14-sort-9fc5ee` (195e771), merged here on 2026-12-22 with the CEO's yes.
- The strategy chat (Opus) wrote the rest. A Sonnet reader scored the dreams blind.
- N25 and N26 are counted here but still wait for the CEO's approval to reach `main`.

**What we expected (W16):** retro 13 again: ranges too narrow, dreams near the floor. **What went against it:**
- Claude's 80% ranges held 82% of results (73 of 89), against 61% at retro 13.
- The CEO's hunches held 34% at an average confidence of 29% (16 hunches), against 19% at 36%.
- D13's dreams paid 1 of 15. "At least 3" was 50%.

### 1. The backlog, sorted

51 open ideas (61 at retro 13). The table is in the draft.
- **Closed, not planned:** I630, I727 and I728. None would change a shipped output.
- **Not closed, against the draft:** I786b and I789b (25% and 8%). The draft put them under W28's bar, but the CEO asked for both reruns (2026-12-15: "leave those two nulls to be rehomed with a larger planted effect design"). They stay in N23 unless the CEO says otherwise.
- **Re-homed:** I631 to N27.
- **I892-I895** wait with `play-caller`, which the CEO parked.
- **At the merge of the two project branches:** 33 ideas closed here are still Open there. This branch is right.
- **Hunches waiting:** H18 (`money`), H141 (the game-plan part has no unrun home), H260 (needs the CEO's confidence), H275 and H276 (fantasy-projections' build), H286 and H287 (outcome-distributions' build), H214 (`pcf/scheme-ambiguity`).

### 2. How the predictions scored

| | n | Paid or held | Average odds | Retro 13 |
|---|---|---|---|---|
| Claude's ideas | 75 | 21% | 39% | 30% at 43% |
| odds under 35% | 36 | 6% | 24% | |
| odds 35-55% | 28 | 25% | 46% | |
| odds 56%+ | 11 | 64% | 68% | |
| CEO's hunches | 16 | 34% | 29% | 19% at 36% |
| Claude on the same hunches | 16 | 34% | 35% | |

- **Predictions:** P40 failed; P41 is untested (one model dreamed this time); "D13 pays at least 3" failed.
- **W25's floor:** dreams have paid 23% over all time against project ideas' 35%, so it holds. In this window it didn't: 5% (1 of 20) against 25%.
- **Cost:** 168.1M cached tokens over 1,037 messages, about the same as retro 13's window (162.4M).
- **Results changed at a review or re-run:** 9, against about 20 (counted by hand).

### 3. The ideas homed here, run

None. The quick ones have homes in unrun builds and batches, and the CEO says when those run.

### 4. The patterns, updated

- **P40 (Claude's ranges are too narrow): retired.** It failed its first forward test. The CEO's rejection of W63 (wider ranges by rule) was right.
- **P41 (models that read the same logs dream alike): untested.** It waits for the next round with more than one model.
- **P42 (new): Claude's middle odds are too high.** Ideas given 35-55% paid 25%. **It predicts** that the next 20 ideas scored in that band pay 35% or less. Odds stay Claude's gut call (W20).
- **P43 (new): combining what we have pays; one more column mostly doesn't.** At least 8 of the 16 winners blend forecasts, tie players together or fix a range (I553, I613, I965, I992, I1014, I1028, I1055, I1057). The losers of each kind weren't counted, so this is a hypothesis. **It predicts** that over the next 20 closed ideas, tagged when written, combining and range ideas pay at least twice as often as new-column ideas.
- **P38 (traits keep, increments shrink), P31 (Elo and the market are a wall):** nothing against them.

### 5. Rehearsal

- **I1028, I1014 and "R1 is 0.79% behind ECR"** all reproduce to the digit. They were re-run from the exploration's cached data, so the data build itself is unchecked.
- **New seasons:** smooth ranges also gain on 2020-2021 (+1.82%, 1.65 to 1.99). The QB-receiver tie gains +0.64% on 2020 and is unclear on 2021 (+0.40%, -0.26 to +1.03).
- **For the fantasy brief:** 0.79% used I1025's extra shape columns; with the plain ranges it is 0.86%. The brief should say which.
- **I1014's status** says its size was below its range. It was inside the first range written (fixed when the outcome-distributions branch is next edited).

### 6. Dreaming

Nine dreams (Opus): first versions in [`retro/dreams14/opus.md`](retro/dreams14/opus.md), the blind read in [`scores.md`](retro/dreams14/scores.md), the tests that will run in [`final.md`](retro/dreams14/final.md).

**The blind read averaged 3.1 of 6, against 4.7 for Opus and 5.8 for Sonnet at retro 13** (another reading session, so read the gap loosely). Six of nine scored 3 or less.
- **Closed:** I1070 (F492 already fixed it) and I1072 (too few games).
- **Rewritten:** I1075, I1076, I1077 and I1078. **Fixed:** I1071, I1073 and I1074. The new versions haven't been read blind again.

| Dream | Lens | Odds | Home |
|---|---|---|---|
| I1071 a pass rusher's pressures earn him snaps | a | 40% | D14 |
| I1073 a missing cornerback moves targets to receivers | b | 30% | D14 |
| I1074 a bold coach means fewer field goal tries | c | 40% | `kicker-dst` |
| I1075 two receivers, one quarterback, as siblings | d | 25% | D14 |
| I1076 pay his past doesn't explain says more about his next share | e | 45% | D14 |
| I1077 the opening script belongs to the coach | f | 10% | D14 |
| I1078 FanDuel's price adds to DraftKings' price | g | 45% | `outcome-distributions` |

**What the read turned up:** the shipped next-game forecast still has backs' ranges that are too narrow. The fix graduated on 2026-12-06 (I340, F492) and never went into the package; neither did the rookies' draft-capital lift (I342). Both are proposed for N27.

### 7. Pitches: new experts

**Retro 13's pitches, scored:** M (`outcome-distributions`) picked, go; K and L not picked.

Unranked; the CEO picks.

#### N. `prices`: how prices move, and where they lag
- **The gap:** we use ECR, salaries and betting lines one at a time, as bars to beat. We can't say which price reacts first to news, or which one stays wrong longest.
- **What it joins:** H270 and H273 (how ECR moves), H286 and H287 (salaries), F5 and F869 (the line after a QB change), I1078.
- **The method. Causal:** an event study: a starter ruled out is a dated shock, and each price's path around it is compared with matched players who had no news. **Exploratory:** which price leads which, week by week.
- **It feeds:** `dfs-bestball`, `start-sit`, `market`. **Cadence:** `in_season`.
- **Odds:** go 60%; used downstream 30%.
- **The case against:** free salary history stops at 2021, and ECR's history starts in late 2019, so all three overlap for two seasons.

#### O. `absence`: when a man is out, where does everything go?
- **The gap:** our answers are scattered: targets in one expert, the spread in another, linemen in a third. No single table says what one absence does to every teammate, the opponent and the price.
- **What it joins:** F100-F108, F500, F633, F869, H273, I1073.
- **The method. Causal:** each absence matched to the same team's games with the same recent form (F633's design). **Exploratory:** a synthetic team, a weighted mix of other teams that tracked this one before the absence.
- **It feeds:** `fantasy-projections`, `start-sit`, `props-board`. **Cadence:** `in_season`.
- **Odds:** go 70%; used downstream 45%.
- **The case against:** P32 says absences are smaller than they look, and participation already prices much of the playing time.

#### P. `team-intent`: what a team's money and picks say it plans to do
- **The gap:** we learn a player's role from his past use. A signing, a pick or a depth chart says what the team means to do with him before he plays a snap.
- **What it joins:** F700 (the pick prices a rookie), F85, F105, H18 (the `money` expert), I1076.
- **The method. Causal:** players just either side of a draft round's edge, who are alike but paid and treated differently. **Exploratory:** a ranking model of each position room's planned order.
- **It feeds:** `player-opportunity`'s next season, `dynasty-values`. **Cadence:** `offseason_events`.
- **Odds:** go 60%; used downstream 35%.
- **The case against:** the contract file has no signing dates, and last season's share may already carry the plan.

#### The tempting but bad one: point 30 agents at every column
- **What it is:** let a swarm try every column we hold against every target and keep whatever clears.
- **Why it's bad:** it has no claim to test. New columns on old targets have been drying up since retro 10 (P34), and in our simulation half the winners from reused seasons were luck when gains are small. The CEO's funnel is different: it starts from a plan and gives each agent its own direction.

### 8. New ideas and predictions

The dreams carry this retro's ideas; every open idea has its odds in its own row. New predictions: P42 and P43 above. For P43, new rows are tagged `combine`, `range` or `column` from here on.

### 9. The findings table

Notes added, no verdict changed: F382, F551, F561, F633, F671, F882, F895 and F908 now point to the later results that limit or finish them.

### 10. How we're working

The CEO's words, what the AI labs publish and the simulation are in [`retro/retro14_ceo_notes.md`](retro/retro14_ceo_notes.md). Proposed, for the CEO:
- **W65: fresh orchestrator chats at each retro**, started from the files.
- **W66: an axioms page** of about 30 lines, each with its evidence, how sure we are and what would break it. Every session reads it first; each retro attacks two.
- **W67: one funnel pilot**, beside a single Sonnet session with the same token budget. If the funnel doesn't beat it, we drop it.
- **W68: a graduate isn't finished until it's shipped or homed.** Each retro lists graduated ideas missing from the shipped code (two found this time, by accident).

**Questions, not proposals:**
- Opus wrote the weakest tests in the blind reads. Should Opus keep dreaming the ideas and Sonnet write the tests?
- I786b and I789b: keep or close?
- Pitches N, O and P: which, if any?

---

### The CEO's answers (2026-12-22)

- **Pitches:** N (`prices`) and P (`team-intent`) are picked and in the registry as `idea`; team intent is for later ("a very interesting expert that we should do in the future"). O (`absence`) isn't picked: "I feel like we already have an absence expert because we have the availability expert ... To me, that's not very attractive as a project."
- **Dreaming:** Opus dreams, Sonnet writes the tests. In `CLAUDE.md`.
- **W65 (fresh chats at each retro): rejected.** "I don't want to be burdened with starting chat sessions over and over ... I just want to have one chat session that just reads the Claude MD, knows what it's supposed to do". The two chats stay.
- **W66 (axioms): accepted, shorter.** Twelve lines in `CLAUDE.md`, the evidence in [`AXIOMS.md`](AXIOMS.md). The CEO, after an explanation: "you can write the 12 axioms into Claude MD and then just keep a note somewhere ... we can always change that."
- **W67 (one funnel pilot): accepted, once.** Design in [`retro/haiku_pilot.md`](retro/haiku_pilot.md).
- **W68 (list what's proven but not shipped): accepted.** "I think that's very valuable because the retros is really trying to keep us on track." In `CLAUDE.md`.
- **N27:** takes I340 and I342, has H260 at the CEO's 20%, and is cleared to run.
- **I786b and I789b stay in N23:** "Let's keep them."
- **The counting draft** is merged into this branch.

---

## Retro 13 (2026-12-17 to 18)

**Why now:** the builds rule. Two builds finished since retro 12 (`war`, merged 2026-12-15; `expectation-audit`, merged 2026-12-17), and two dream batches ran (D12, D11). The CEO, 2026-12-17: "Retro 13 now".

**Set for this retro (the CEO, 2026-12-15):** Haiku, Sonnet and Opus each dream from the same logs, with the same lenses and floor, and each dream carries its own test. The tests are scored blind before anything runs, and payoff by model when they run.

**How it ran:**
- Sonnet sessions did the counting steps and the blind read.
  - The counting draft (steps 1, 2, 3 and 5) is [`retro/retro13_draft.md`](retro/retro13_draft.md), with its scripts `retro/explore/retro13_*`.
- Each model wrote its dreams without seeing the others':
  - [`retro/dreams13/opus.md`](retro/dreams13/opus.md), written first by the strategy chat;
  - [`haiku.md`](retro/dreams13/haiku.md);
  - [`sonnet.md`](retro/dreams13/sonnet.md).
- The blind read is in [`retro/dreams13/scores.md`](retro/dreams13/scores.md).
  - The dreams were shuffled with authors and ids removed ([`dreams_blind.md`](retro/dreams13/dreams_blind.md)).
  - The key ([`blind_key.csv`](retro/dreams13/blind_key.csv)) was kept from the reader.

**What we expected (W16):** retro 12 again: Claude overconfident above 55%, dreams near the floor, and P39's null faults. **What went against it:**
- Claude's 80% size ranges held 61% of results, against 82% at retro 12. The misses were mostly results larger than the range.
- The CEO's hunches held 7 of 37 (19%) at an average confidence of 36%.

### 1. The backlog, sorted

The full table is in the draft. There are 61 open ideas.
- **5 closed as not planned** (the CEO's yes): I879, I880, I563, I570 and I730. *At the merge (2026-12-21):* EA1 had already run I879 (graduated) and I880 (killed) on 2026-12-18, so their EA1 verdicts stand; three closed here.
- **14 re-homed to the new N24**: ideas homed to the "next build" of a `done` expert failed W24.
- **Hunches still open:**
  - H18 waits for `money`;
  - H141 is kept open by the CEO;
  - H261's proposed failed verdict closes under W39 with this reply.
- **W33:** I510 sits in Open with "(b) killed, (a) held". It stays in Open for N24's (a) part. Its status already says (b) is killed.

### 2. How the predictions scored

From [`retro13_calibration.txt`](retro/explore/retro13_calibration.txt):

| Group | Held | Average odds | Brier |
|---|---|---|---|
| The CEO's hunches (37) | 7 (19%) | 36% | 0.177 |
| Claude's odds on the same hunches | 7 (19%) | 35% | 0.143 |
| Claude's ideas (80) | 24 (30%) | 43% | 0.199 |
| The builds' own bets (41) | 22 (54%) | 55% | 0.180 |

- **Claude's top band** (56% and up) held 7.5 of 15 at 71% odds. That's the third retro running of overconfidence there.
- **Sizes:** 49 of 80 inside the 80% range (61%). The count is a hand reading of each row.
- **Dreams:**
  - dreams paid 4 of 11 against project ideas' 20 of 69, so the dream floor (W25) holds;
  - retro 12's dreams paid 2 of 8.
- **Pitches (W34):**
  - WAR was picked, explored and built, but isn't used downstream yet;
  - play-caller is explored and has a brief;
  - H, J and the bad one weren't picked.
- **Cost since retro 12:** 162M cached tokens.
  - A build costs 20-37M;
  - a night batch 8-11M;
  - an exploration about 4M;
  - merges and the external runner about 14%.
- **Checks:** about 20 results changed or were qualified at a check or re-run. Most were caught by W37 or the CEO's spot-checks.

### 3. The ideas homed here, run

None ran. The quick groups and what each needs are in the draft.

### 4. The patterns, updated

- **P39 (null-design faults): holds, a third time.**
  - Since retro 12: I860 and I869's sorting yardstick kept the signal its shuffle should have erased, and D12's I786 and I789 missed a planted effect.
  - In this retro's dreams, the blind read caught a shuffled-label null that isn't a null (I924).
  - W37 did its job each time.
- **P38 (increments shrink): holds for builds; ranges are the new problem.**
  - War's rungs came out *above* their ranges, and known-truths' ranges missed 14 of 38.
- **P40 (new): Claude's 80% ranges are too narrow.**
  - Coverage went 82% then 61%.
  - **It predicts** the next 40 sized bets land inside their 80% ranges under 75% of the time unless the ranges are widened (see W63 below).
- **P41 (new): models that read the same logs dream alike.**
  - Opus (I906) and Sonnet (I940) wrote the same dream: College Football Data beside the draft pick.
  - Haiku's I926 is its neighbour (ADP beside the pick).
  - The one unread free source with a key draws every reader.
  - **It predicts** the next shared-log dream round has at least one cross-model duplicate.
- **Claude's calibration:** honest below 35%, overconfident above 55%, for the third retro running.

### 5. Rehearsal

From [`retro13_rehearsal.txt`](retro/explore/retro13_rehearsal.txt):
- **F385:** holds; the re-run is within 0.01 of N7 on every r.
- **F391:** holds; DC kept +0.22 against DC changed +0.06.
- **F441:**
  - the raw repeat reproduces exactly;
  - the neural recreation's by-position view is seed-sensitive, so it's noted on the row.
- **Tensions:** five, each with both rows, in the draft. Notes are added to F633, F848 and F849 (step 9).

### 6. Dreaming: three models, scored blind

27 dreams: I900-I908 (Opus), I920-I928 (Haiku) and I940-I948 (Sonnet), all in `IDEAS.md` with odds, ranges and their blind score.

**The blind read of the tests** (before anything runs; a Sonnet reader with authors removed):

| Model | Dreams | New (not near a row) | Testable on free data now | Test quality (average of 6) | Scored 6 of 6 | 80% range follows W19 |
|---|---|---|---|---|---|---|
| Opus 5.5 | 9 | 7 | 9 | 4.7 | 1 | 7 |
| Haiku 5.5 | 9 | 6 | 8 | 4.7 | 2 | 7 |
| Sonnet 5.5 | 9 | 7 | 9 | **5.8** | **7** | **9** |

- **Lowest marks:**
  - Opus's I901 scored 2: circular, because the second tight end's snap share *is* 12 personnel. Opus gave it 55%.
  - Haiku's I925 scored 3: too few pick-sixes to measure.
- **The reader** is itself Sonnet. A same-model lean can't be ruled out: the next round should use a different reader.
- **Closed before running, and counted as not paid in the comparison:**
  - I906, a duplicate of I940;
  - I925, untestable at this power;
  - I926, no free ADP history.
- **Fix before running:** I901 (rewrite on the offseason tight-end change) and I924 (a W37-checked null).
- **Homes:**
  - D13 (new): 14 dreams;
  - N21: I900, I903, I904 and I921 (*at the merge:* N21 ran on 2026-12-18 first, so these four moved to D13);
  - N24: I902, I908, I928 and I943;
  - `game-simulator`: I920.

**Retro 12's predictions about the models, scored on tests (payoff waits for D13, N21 and N24):**
- *Haiku's tests pass the quality read as often as Opus's* (25%): **held** (4.7 against 4.7).
- *Sonnet within 10 points of Opus on both*: the quality half **failed in Sonnet's favour** (5.8 against 4.7, 18 points of the 6-point scale). Payoff is pending.
- *Haiku's dreams pay at least half as often as Opus's* (35%): pending.

### 7. Pitches: new experts

**Retro 12's pitches, scored:**
- A (WAR): picked, go, built, not yet used.
- I (play-caller): picked, go with a changed question, brief agreed.
- H (`game-simulator`), J (end-game) and the bad one: not picked.

Unranked; the CEO picks.

#### K. `prospects`: college production for rookies (registry `idea`)
- **What it is:** the rookie prior from the pick (draft-slot) widened with college production: share of team receiving yards, breakout age, rushing share. It's now possible because College Football Data is approved.
- **Feeds:** `player-opportunity`, `dynasty-values` and the offseason board.
- **Go test:** I940 (D13).
- **Odds:** go 50%; used downstream within two builds 35%.

#### L. `coach-change`: what moves when a staff changes
- **What it is:** one expert that says, for each team-season with a new head coach, OC, DC or QB, which habits carry and which reset. It stands on F385, F391, F844, play-caller and N21's change tables.
- **Feeds:** `team-strength`'s and `player-opportunity`'s first-month forecasts. Those are the misses N4 found largest.
- **Go test:** N21 with I900, I903 and I904.
- **Odds:** go 55%; used 30%.

#### M. `outcome-distributions`: ranges that hold (registry `idea`)
- **What it is:** an expert whose only job is the width of every range: player, team and prop. It's calibrated on PCF's own misses, with volatility clustering (I945) and position and role spreads.
- **Why now:** P40 says Claude's ranges and the board's both run narrow.
- **Go test:** I945 and I202 (saved ranges).
- **Odds:** go 60%; used 45% (`props-board` and `start-sit` read ranges directly).

#### The tempting but bad one: a hot-seat firing predictor
- **What it is:** forecast which head coaches get fired, from record, fourth-down behaviour (I905) and the market.
- **Why it's bad:**
  - there are about 6 firings a year, so the test is decades of power;
  - no fantasy or betting output reads it;
  - I905 can tell us the one interesting part for a session's cost.

### 8. New ideas and predictions

- **I960** `retro 13`: rerun F441's by-position view on five seeds. Does "stayers above movers" hold for any position on the median seed? 40%. Home: N24.
- **Predictions:**
  - P40's: under 75% range coverage on the next 40 sized bets without W63; 70%.
  - P41's: one cross-model duplicate in the next shared-log dreaming; 65%.
  - D13 pays at least 3 of its 14; 50%.

### 9. The findings table

Notes added:
- **F441:** the by-position view is seed-sensitive.
- **F633:** the market's smaller move (I839); I848 is open.
- **F848 and F849:** low-power nulls (F750).

No verdicts changed.

### 10. How we're working

**Proposed W63: widen the 80% ranges.**
- Until coverage is back to 75% or better, every 80% range Claude writes is 1.5 times as wide as Claude's first draft of it, about the same middle (P40).
- Builds' own bets included.
- Scored at each retro.

**Proposed W64: a blind test read before dreams are homed.**
- Every dream round gets a blind read of its tests by a model that wrote none of them.
- A dream scoring 3 or less is rewritten or closed before it takes a home.
- This round it caught a circular test (I901) that Opus gave 55%.

**Questions, not proposals:**
- Sonnet's tests scored best blind, and Haiku tied Opus. Should future dreaming run on Sonnet alone, or keep all three until D13 shows who *pays*?
- Pitches K, L and M: which, if any, is next after play-caller's build?
- W63 and W64: accept, change or drop?
- D13 and N24 are written; the CEO says when they run.

### The CEO's answers (2026-12-18)

> "Yes start the blind scorer. Yes I accept the 5 closures and the new batch of n24. Yes I accept usage of the college football data."
- **Closed, not planned:** I879, I880, I563, I570 and I730.
- **New batch N24**, "next rounds of done experts": takes the 14 ideas homed to the next build of a done expert. The ideas are I540, I541, I591, I710 and I760 (player-opportunity), I550, I551, I552 and I612, I553, I611, I510(a), and I613. Write it into `NIGHT_BATCHES.md` when the retro lands.
- **College Football Data is approved** as a free source, for I906 and I940 (the same dream from two models). Add it to `DATA_SOURCES.md` when the retro lands.

### The CEO's answers to the retro's questions (2026-12-18)

> "Merge the three branches. Dreaming should stay on opus until d13 shows who pays. I reject w63 and I accept w64. Can you please list out the options for next kickoff?"

- **Merged:** the sort, Haiku and Sonnet branches are merged into `pcf/retro-13`.
- **Dreaming stays on Opus** until D13 shows which model's dreams pay. This is written into `CLAUDE.md`'s dreaming step.
- **W63 rejected:** ranges aren't widened by rule. P40 stays a pattern, and its prediction is scored at retro 14.
- **W64 accepted:** a blind read of the dream tests before they're homed. It's in `CLAUDE.md`.
- **H261 closes failed** under W39 with this reply.
- **Next:** the CEO asked for the kickoff options.

---

## Retro 12 (2026-12-13)

**Why now:** the builds rule. Three builds finished since retro 11: `roles-archetypes-v2` (merged 436ca0a, 2026-12-12; its own bets were scored at retro 11), `draft-slot` (merged f87eea6) and `coaching-choices` (merged 522ff70); batches C3 and C4 ran (2026-12-12). The CEO, 2026-12-13: "Yes, start retro 12 now".

**Read:** H215-H225; the 21 ideas closed since retro 11; both builds' `BUILD_BETS.md`, `RESULTS.md` and spot-checks; C3 and C4; F680-F728. Scripts in [`retro/explore/`](retro/explore/): `retro12_calibration`, `retro12_costs`, `retro12_rehearsal` (each `.py` and `.txt`).

**What we expected (W16):** retro 11 again: Claude's ideas pay about half their odds; P36 says interactions fail; and the two new things since, pre-registered causal gates (the CEO's always-explore-causality rule), were untested ground.

### 1. The backlog, sorted (2026-12-13)

**53 ideas were open** before this retro; **59 after it**: eight dreams in (I784-I791, D12), two closed "not planned" (I150, I241). W33's parse flags nothing.

**The homes (W24), checked.** Every home is an unrun build or batch except two:
- **`team-strength` is parked**, so its build isn't a home: **I380, I381, I382, I384, I411, I419, I420 re-homed to a new night batch, N21 (changes: a new QB or a new coach)**. They share the change frames (N4's shift tables, the staff table, now the coach card). Back to `team-strength` if the CEO unparks it.
- **Market's exploration ran** (on `pcf/market`, which the CEO parked): **I150 and I241 closed, not planned**; reopen with `market`.

**Where the open ideas wait:** the game simulator's build 9 (I255, I443, I521, I587, I780-I783: the largest queue, and a pitch below), `player-opportunity`'s next round 7, N11 (after 2026) 7, N21 7, N20 6, D12 8, D11 3, `career-snaps` 3, other experts' next builds 9.

**The verdict sweep (W29):**
- **H223 and H224** (coaching-choices' first look): proposed failed, **waiting for the CEO's close**.
- **H214** (schemes blur positions): unrun, homed in N19 on the unmerged `pcf/scheme-ambiguity`.
- **H141**: the CEO keeps it open for the game-plan part.
- **H18** (schemes predict who teams sign): open since retro 4 with **no unrun home**; it fits pitch G (`money`) if that's picked. The CEO's to home or close.

### 2. How the predictions scored ([`retro12_calibration.txt`](retro/explore/retro12_calibration.txt))

**The CEO: 11 hunches, 4 held, at 39% average odds; Brier 0.226** (retro 11: 5 of 19 at 47%, 0.181). Claude's number on the same 11: 44%, Brier 0.165.
- **Draft-slot (H215-H221): 3 of 7 at 46%.** The big misses were confident: H219 at 60% (tight ends grow into their slot: real in part, failed as worded) and H215 at 40% (a jump at the round line). H220 at 90% held.
- **Coaching (H222-H225): 1 of 4 at 26%, Brier 0.127.** Low odds, and right to be low; H222 (40%) held.
- **Conditional claims: 1 of 4** (H217 held at the exploration and then shrank to nothing at the build, B8 +0.01%).

**Claude's ideas: 8 of 21 paid (38%) at 47%; Brier 0.183.**
- **Below 35%: 0 of 6 at 22%.** The low bets are honest.
- **35-55%: 5.5 of 10 at 46%.** Right.
- **56% and up: 2.5 of 5 at 77%.** Overconfident: I742 (75%, the room adds to the pick), I752 (65%, the causal gate) and I748 (70%, held in part).
- **Dreams 2 of 5 (40%) against project ideas 6 of 16 (38%).** W25's floor holds (dreams at least half as often).

**The builds' own bets: 12.5 of 28 (45%) at 63%; Brier 0.159.** Bets at 90%+: 8 of 9 (I751's 97% on the pass rate missed: the coach cards don't forecast a game's calls beyond the league's level). Coaching-choices' bets ran hot: 7.5 of 19 at 61%.

**Sizes: 47 of 57 inside their 80% ranges (82%)**, the fourth retro running near 80%. Misses: seven below (I752 readability, rung 1, H225, I751 twice, I742, I746, I732) and two above (I740, H222's pass or run).

**P34 (new sources, outcomes and designs pay more): failed again.** New 4.5 of 14 (32%), old 3.5 of 7 (50%). Retired as a pattern (below).

**The process (W18; [`retro12_costs.txt`](retro/explore/retro12_costs.txt)).** Since retro 11: 433 messages, 3.7M fresh input tokens, 94M cached, 0.6M output. By folder: this strategy chat (two kickoffs, two explorations, the brief) about 32M; the two builds about 30M; **merges about 26M (27%)**, the third retro running near a quarter. The folder labels misfile some lines (the main checkout's branch, `cline/c2`, leaks into others), so these are rough.

**Results that changed on a check or a re-run: five, in two builds.**
1. **H217:** +2.1% at the exploration, +0.01% at the build, held in part at the CEO's spot-check.
2. **H222:** failed by its pass rule's letter, held with signal-free copies (the copies kept the trait).
3. **I752:** the build read it as "the newcomer's card doesn't say what changes" (F720); the spot-check found re-hired head coaches carry theirs (+0.43, +0.56).
4. **Draft-slot's share of zero rows**, corrected after the first write-up (23b787c).
5. **F726** didn't reproduce at this retro's rehearsal (below).

### 3. The ideas homed here, run

None (W7: every open idea needs a build's code or a batch's harness).

### 4. The patterns, updated

- **P36 (interactions): 0 for 9 at the bar that counts.** Since retro 11: H221 (draft capital x vacancy, the sign reversed), I746 (bold play), H225 (the coach matchup); and H217's position x pick slopes vanished at the build (+2.1% to +0.01%). **It predicts** the next interaction fails too; W35's selection check stands.
- **P37 (new): pre-registered causal gates fail on free data, because the obvious input already prices the treatment.** The pick prices the room (H221, I742, I744); the team's last season prices the newcomer (I752). Two of two gates failed; of the explorations' causal tests, 1 of 6 held (I743, and it's descriptive: need predicts picks). What survives is a narrower, cleaner group: re-hired head coaches bring their habits (the spot-check). **It predicts** a causal gate passes only where the treatment is assigned outside the obvious input's reach: rule changes, weather, referee assignments, the schedule. That is the known-truths project's ground, and pitch F's.
- **P38 (new): traits keep; increments shrink.** Levels and repeats found at an exploration hold at the build (the pick and position explain 41% of held-out rookie usage at the exploration; the build gains 39.9% over the position average; readability r +0.57, then +0.56). Increments beside a strong baseline lose most of their size: H217 +2.1% to +0.01%; I748 bet +0.3%, got +0.08%; rung 1 bet +0.6%, got +0.24%. **It predicts** an exploration increment under +1% beside a strong baseline arrives at a build under +0.3% (W38 below).
- **P39 (new, about method): two null-design faults in two retros.** C2's 19 copies could never pass Benjamini-Hochberg; H222's copies shuffled within situation bins and kept the trait; and F728's trend trap made a coach trait look 11% better. A shuffled null can keep the signal it's meant to erase. **It predicts** the next new null has a fault unless it's tried on a planted effect first (W37 below; the known-truths project).
- **P33 (style travels, efficiency doesn't): holds.** F687 (a receiver's depth of target is his, not sorting), readability follows the head coach (H222, F721), F691 (a defensive coordinator carries his side's team part).
- **P31 (Elo and the market are a wall at the margin): holds.** H224, H225, I750's "pays" and I751's margin all tie or fail.
- **P34: retired.** It failed both forward tests (22% against 23% at retro 11; 32% against 50% here).
- **Claude's calibration:** honest below 35%, overconfident above 55% (2.5 of 5 at 77%) for the second retro running.

### 5. Rehearsal ([`retro12_rehearsal.py`](retro/explore/retro12_rehearsal.py), output [`.txt`](retro/explore/retro12_rehearsal.txt))

**One conflict:** F726 (readability follows a man from coordinator to head coach on another team, r +0.33, copies +0.22, 57 pairs) against the I752 spot-check (34 head coaches whose card came from coordinator jobs carry nothing once the new team's past is held, +0.03). **Re-run in the first look's frame:**

| Who | n | r (90%) | Newcomer, team's past held (90%) | Team's past | Signal-free copies' best |
|---|---|---|---|---|---|
| Coordinator, then head coach on another team | 32 | +0.08 (-0.22 to +0.40) | -0.03 (-0.30 to +0.30) | +0.27 | r +0.22, weight +0.22 |
| Re-hired head coaches | 27 | +0.52 (+0.21 to +0.75) | +0.54 (+0.19 to +0.81) | -0.20 | r +0.51, weight +0.51 |

**F726 is marked unclear** (its row says why): the coordinator path doesn't reproduce, and the spot-check agrees. A coordinator's calls belonged partly to his head coach. **The re-hired head coaches point the same way as the spot-check** (+0.54 against +0.43), but 27 coaches can't clear signal-free copies (+0.51), so F720's note now says the lead is still a lead. D12's I791 tests it as a forecast.

### 6. Dreaming

Eight dreams (W25), at least one through each lens; all in `IDEAS.md` with odds and ranges, homed in **D12**:

| # | Lens | Dream | Odds | Middle (80% range) |
|---|---|---|---|---|
| I784 | (a) | Readability of the whole game plan: personnel, formation, motion, play action | 50% | r +0.35 (+0.10 to +0.55) |
| I785 | (b) | H224 flipped: the game's swing is set before kickoff (spread and total) | 65% | r +0.30 (+0.15 to +0.45) |
| I786 | (c) | The coach's pass lean beside the rookie prior (coach and player levels, added) | 30% | +1% (-0.5% to +3%) |
| I787 | (d) | A coach's repertoire narrows with tenure (chess openings; dose-response) | 35% | -1.5 thousandths a year (-4 to +1) |
| I788 | (e) | F721 attacked: pass lean is partly the quarterback's | 30% it breaks | kept 70% (40% to 95%) |
| I789 | (f) | Unreadable coaches win the close ones | 8% | +1 point per sd (-2 to +4) |
| I790 | (g) | `load_officials`: a crew's flag rates move passing yards (pitch F's go test) | 25% | +0.3% (-0.2% to +1.0%) |
| I791 | (b) | I752 flipped: a re-hired head coach's old card as a day-one prior | 50% | +0.15% (-0.05% to +0.4%) |

### 7. Pitches: new experts

**First, retro 11's pitches, scored** (W34's second guard):

| Pitch | Picked | Explored | Built | Used downstream | The odds then |
|---|---|---|---|---|---|
| B. `draft-slot` | yes | go | yes: the rookie usage prior (the causal gate I744 failed), ships flagged | not yet: `player-opportunity`'s next round reads it (I760) | go 65% (right); used 35% (pending) |
| C. coaching choices | yes | go | yes: a descriptive coach card (the gate I752 failed) | not yet: the game simulator would read its calling policy | go 60% (right); used 25% (pending) |
| A, D, E, F, G and the bad one | no | | | | |

**The record over retros 10 and 11: 5 of 10 picked, 4 go, 3 built, 0 used downstream yet.** Picking filters now (2 of 7 at retro 11). Nothing a pitch built has fed another model yet; the game simulator is where three of them would land.

**Known truths** (`known-truths`) is the CEO's own idea, not a pitch (2026-12-12; a project 2026-12-13), and goes to its kickoff after this retro. From here it's scored beside the pitches as "the CEO's".

**Still open, unchanged (one line each; full text at retro 11):** A, PCF WAR; D, one learned expectation for every play; **E, allocation** (now with two inputs it lacked: draft-slot's rookie prior and the coach card); F, referee crews as an instrument (D12's I790 is its cheap go test); G, money (H18 fits it).

**This retro's pitches** (unranked: a taste call):

#### H. `game-simulator` v0: one engine for every joint outcome (a design and a target we haven't used)

- **The gap.** Every forecast PCF makes is one number at a time. Props, same-game parlays, DFS stacks and fantasy ranges need the joint distribution: if the QB throws for 350, the receivers' yards move with him. Nothing in PCF can say that.
- **What it joins:** nine ideas waiting for it (I255, I443, I521, I587, I780-I783); the coach's calling policy (F723); the rookie prior (F700); decision value's one-step simulator (F722); pace, environment, game-script; P38 (levels keep, so a simulator built from levels should hold up).
- **The method.** **Causal and exploratory:** a drive-level Monte Carlo: each call from the coach's policy, each outcome from league outcome models fit on earlier seasons, thousands of games per matchup. Validated by **calibration against the market** (P31 says matching the closing total and props is the bar, not beating them) and by **known-truths' positive controls** (simulate the 2015 extra-point move and check it shows).
- **It feeds:** props, DFS, fantasy ranges, betting correlations. **Cadence:** `in_season`.
- **What we expect:** like a flight simulator: no single part is new, but only the whole tells you how the parts move together.
- **The odds:** go 75% (the inputs exist); used downstream 50%.
- **The case against:** errors compound over a drive; a simulator that matches the market adds nothing new on its own, and its value lies in the correlations, which are hard to validate.

#### I. `play-caller`: who calls the plays (a design we haven't used: a latent class)

- **The gap.** The coach card is keyed to the head coach, but coordinator cards don't carry to new jobs (the spot-check; F726, now unclear), which says a coordinator's calls were partly his head coach's. We can't say who calls the plays, and free data never states it.
- **What it joins:** H222, F721, F691, F726, I731, I749, the spot-check; `play-caller` (parked) and the coach card.
- **The method.** **Causal:** mid-season coordinator and head-coach changes (the staff table dates them) as natural experiments: whose history does the offense's readability and pass lean jump toward? **Exploratory:** a latent-class model per team-season (the head coach calls, or the coordinator does), fit on the two men's histories, checked on the few public cases the CEO knows.
- **It feeds:** the coach card's key, the simulator's calling policy. **Cadence:** `retrospective`.
- **The odds:** go 55%; used downstream 25%.
- **The case against:** mid-season changes are few, and two noisy traits may not separate two people.

#### J. `end-game`: the decisions in the last two minutes (a target we haven't used)

- **The gap.** Decision value (F722) covers fourth downs. The clock decisions (timeouts, kneels, the two-minute drill, going for two late) are where the win chance moves most per call, and nothing grades them.
- **What it joins:** the CEO's "grade the decision, not the result" and "simulate trees of outcomes" (coaching-choices); `play.leverage`; F722; H162 (fourth downs real and measurable).
- **The method.** The simulator's trees (pitch H's engine) price each late-game option with league-average execution; the coach's decision value over the last two minutes repeats or doesn't. **Exploratory:** reinforcement learning's value of a state, estimated from the play-by-play, as a check on the simulator.
- **It feeds:** the coach card, live betting's late lines (a non-goal for now), the simulator. **Cadence:** `retrospective`.
- **The odds:** go 55%; used downstream 15%.
- **The case against:** few late-game decisions a season per coach; decision value already repeats only weakly (r +0.27).

#### The tempting but bad one: an offline reinforcement-learning play-caller

Train an agent on 1.2 million plays to learn the best call in every situation, and grade every coach against it. **Why it's bad now:** P37 and P36 together. The data only shows the calls coaches chose, in the spots they chose them; an agent learned from it inherits that confounding and has no way to see a call nobody makes. It would be a method on old columns (P4) claiming to answer a causal question the gates just failed twice. The CEO's simulated trees (J) ask the same question with league-average execution stated outright.

### 8. New ideas and predictions

- **No new step-8 ideas:** the dreams and pitches carry this retro's ideas. Every open idea and hunch carries its odds in its own row.

### 9. The findings table

- **F726 marked unclear** (step 5); **F720's note** updated. The builds added F700-F728 at their done steps; nothing else settled here.

### 10. How we're working

**W37: a planted-effect check for every new null.** Before a test's shuffled copies (or any new null) are trusted, they're run once on the real data with a known fake effect planted in it (a coach made 5% more aggressive, a receiver given a fixed extra share), and must find it at about its size, and find nothing when nothing's planted. It costs minutes; it would have caught both of P39's faults. Until the known-truths project ships a shared tool for it, each test plants its own.

**W38: an exploration's increment goes into the build's bets shrunk.** When a build bets on an increment its exploration measured beside a strong baseline, the bet's middle starts at a fifth of the exploration's size (P38), unless the build says why not.

**Questions, not proposals:**
- Two of two causal gates failed. The always-explore-causality rule worked as designed (each brief fell back cleanly), but P37 says gates on the obvious treatments will keep failing. Should the next causal gate be chosen where assignment is near random (rules, weather, referees)?
- Hunches H223 and H224 have waited two days for a close. Should a proposed verdict close itself after the next reply, unless the CEO says otherwise?

### The CEO's answers (2026-12-13)

> "1 yes close as proposed. 2; yes I approve of both. 3; yes wait for the money expert. 4; the next thing that I want to work on is the wins above replacement model. 5; yes. 6; yes merge retro 12 into main"

- **H223 and H224 closed failed**, as proposed.
- **W37 (a planted-effect check for every new null) and W38 (increment bets start shrunk) are accepted**, written into `CLAUDE.md`.
- **H18 waits for the `money` expert** (pitch G); it has no other home.
- **The pick: PCF WAR** (pitch A, from `docs/COMPLEX_METHODS.md` on `pcf/complex-methods`): what every player is worth in points and wins, checked by knockouts. It enters the registry as `war` (`idea`, horizon next) and the roadmap, and goes through the kickoff (W34's first guard). Retro 12's pitches H, I, J and the bad one, and the older D-G, are not picked; they can come back. `known-truths` stays next.
- **W39 is accepted** (the fifth question): a proposed hunch verdict closes itself after the CEO's next reply unless the CEO objects (`CLAUDE.md`, the hunch scoreboard).
- **Merge:** retro 12 merges into main (the CEO's yes). Not pushed.

---

## Retro 11 (2026-12-10)

> The CEO, 2026-12-10, on what to work on next: "do we have a retro that's due, or should we work on something else?" Then: "Do this task here: 'Retro 11'".

**Why now:** the builds rule made it due. Two builds finished since retro 10: `player-style` (merged 7d14a67, then reopened as an exploratory project) and qb-talent's second build (merged 0ae6537). roles-archetypes v2's build also finished, on its own branch (validating, unmerged). Night batch D10 ran.

**Read:**
- hunches H194-H213 (H197-H202 live on the unmerged `pcf/scorekeeper` and `pcf/market` branches) and H214 (open, on `pcf/scheme-ambiguity`);
- every idea closed since retro 10;
- findings F650-F673;
- D10's report, player-style's RESULTS.md and REOPEN.md, qb-talent's RESULTS2.md, roles-archetypes v2's EXPLORATION.md and its build's RESULTS.md and BUILD_BETS.md, and `docs/COMPLEX_METHODS.md` (on `pcf/complex-methods`).

**What we expected (W16):** retro 10 again. Claude's ideas pay about half their odds; P33 (style travels) predicts the movers results; P34 predicts new sources, outcomes and designs pay at least twice as often as new methods on old columns. Only what went against that is told in detail.
- **Against the frame: P34's first forward test failed.** New source, outcome or design paid 6 of 27 (22%); new features or methods on old columns paid 3 of 13 (23%). Even without market's ten (all new by their outcome, the line), new paid 29%: not twice.
- **Against the frame: the CEO's hunches paid 5 of 19** (26%, at 47% average odds), the lowest rate yet. Two thirds of the misses were roles-archetypes' archetype counts and the market's line.

### 1. The backlog, sorted (2026-12-10)

**47 ideas were open** before this retro. **52 are open after it:** eight dreams (I731-I738) in, three closed "not planned" (I701, I703, I706). W33's parse flags no closed row left in Open. Four more (I727-I730) are written in the v2 build's RESULTS.md and enter IDEAS.md at its merge; this retro numbered its dreams from I731 so the two don't collide.

**The homes (W24), checked:**

| Home | Ideas | Status |
|---|---|---|
| **D11 (new)** | I731-I738 | Unrun; I731-I737 need the v2 build's history, so D11 runs after that branch merges |
| **N20, roles v2's follow-ups (new)** | I709, I690 (re-homed here), and the build's I727-I730 at its merge | Unrun |
| N19, scheme ambiguity (on `pcf/scheme-ambiguity`) | H214 | Unrun, unmerged |
| `player-opportunity`'s next round | I531, I540, I541, I563, I591, I710 | Unrun, not scheduled |
| `team-strength`'s build | I380, I381, I382, I384, I411, I419, I420 | Parked; kept by the CEO (retro 10) |
| `game-simulator` | I255, I443, I521, I587 | Not kicked off |
| N11, After 2026 | I6, I8, I42, I173, I211, I256, I570 | Waits for 2026's data |
| Other next builds | voe (I510a, I613), line-play (I611), context-live (I552, I612), availability (I551), td-expert (I550), opportunity-quality (I553), live-experts (I630, I631) | Unrun |
| Other builds not kicked off | career-snaps (I201, I202, I205), kicker-dst (I264), market (I150, I241; parked by the CEO), play-caller (I400's forecast part) | Unrun |
| Waiting on the CEO | I700 (NGS separation as a style cell: needs the sign-off to read NGS receiving) | Question 3 |

**Closed here, not planned:**
- **I701** (the seven stable cells as the table): its home, roles-archetypes v2, was built on a position-less frame of 25 rates, not player-style's cells. I709 in N20 keeps the part that still matters.
- **I703** (widen player-style's interval): player-style is no longer a forecaster (the CEO, 2026-12-09), so its interval feeds nothing.
- **I706** (R1, a narrow table): REOPEN.md §9 proposed closing it here, for the same reason.

**Re-homed:** I690 and I709 from player-style's next revision and v2's build (both now run without them) to N20.

**The verdict sweep (W29):**
- **H214:** open, recorded 2026-12-10, homed in N19.
- **H141:** open, kept by the CEO for its game-plan part.
- **H44:** mixed, from 2026-11-14 (predates the verdict columns).
- H194-H213 all closed by the CEO. No other hunch row lacks a verdict.

### 2. How the predictions scored ([`retro/explore/retro11_calibration.py`](retro/explore/retro11_calibration.py), output [`.txt`](retro/explore/retro11_calibration.txt))

**The CEO: 19 hunches with odds, 5 held (in part scored 0.5), average odds 47%, Brier 0.181.** Claude's number on the same 19: 5 held at 42%, Brier 0.128.

| | Bets | Held | Average odds | Brier |
|---|---|---|---|---|
| **The CEO**, all | 19 | 5.0 | 47% | 0.181 |
| Claims | 18 | 5.0 | 48% | 0.186 |
| Methods (H212) | 1 | 0 | 30% | 0.090 |
| Conditional (H200, H208, H210, H211, H213) | 5 | 0.5 | 22% | 0.052 |
| Additive | 14 | 4.5 | 56% | 0.227 |
| player-style's kickoff (H194-H196) | 3 | 1 | 60% | 0.328 |
| scorekeeper and market (H197-H202) | 6 | 1 | 45% | 0.212 |
| roles-archetypes v2 (H203-H213) | 10 | 3 | 45% | 0.118 |
| **Claude's number on the same 19** | 19 | 5.0 | 42% | 0.128 |

- **The CEO's odds were well placed on the conditional claims** (22% average, 0.5 held) and too high on the additive ones (56%, 32% held). The additive misses were the archetype counts (H203, H204: three QB types and two RB types, 40% and 60%) and the market's line (H201, 60%): claims about how many kinds there are, and about the line, not about who owns a trait.
- **What held:** H194 (assisted tackles follow the defender), H198 (two+ charted columns shift with the recorders), H206 (two TE roles), H207 (run-stopping interior linemen), H209 (coach's roles and player's roles); H205 and H208 in part.
- **Claude beat the CEO's Brier on this set** (0.128 against 0.181), mostly by marking down H197 (35% against 75%) and H201 (35% against 60%). Retro 10 went the other way on three bets. Over both, neither of us is ahead by much.
- **Running totals over ten retros:**
  - the CEO's claims: 44.5 of 97 (46%);
  - the CEO's methods: 13.5 of 46 (29%).

**Claude's ideas: 40 bets closed, 9 paid (22%), at 37% average odds; Brier 0.159** (retro 10: 17% at 37%, 0.166). Scored on the bet's own event: I704 and I705 graduated as findings while their "promising" bets failed (0); I565 bet on a tie and tied (1). Ten rows closed "not planned" without a run are left out (I660-I662, I691-I693, I702, I711-I713).

| | Closed | Paid | Average odds |
|---|---|---|---|
| Project-born | 31 | 7 | 35% |
| Dreams (D10) | 9 | 2 (I676, I677) | 43% |
| Odds under 35% | 20 | 1 (I684) | 22% |
| Odds 35-55% | 15 | 5 | 48% |
| Odds 56% and up | 5 | 3 | 62% |
| By home | market 1 of 10; qb-talent 2, 2 of 4; player-style's reopening 1 of 4; roles v2's exploration 3 of 13; D10 2 of 9 | | |

- **Overconfident by about 40% for the second retro running** (22% at 37%; retro 10: 17% at 37%). The low band is where it shows: 1 of 20 at 22%. The 56%+ band is about right (3 of 5 at 62%).
- **What paid:** a new source (I676, the combine), a flipped failure (I677, teams plan around announced absences), the chance-of-a-pass adjustment (I716) and AKM (I717) in the v2 looks, the embedding following movers (I724), a QB's carry share (I560), a tie that tied (I565), the mover's usage target (I708) and I684 (fading).
- **What failed:** every market idea but one (P31), the autoencoder against PCA (I723, P4), and every interaction (I721, I722, I726; new P36).

**The builds' own bets: 11 of 21 (52%) at 57%; Brier 0.210.** player-style 6 of 14 (it bet on a forecaster; F663, F664 say it isn't one); roles v2 5 of 7 (T1-T4 passed; T5 lost as bet; the autoencoder won the rung at 20%; the gate missed, the QB code hidden by the 5% rule).

**Sizes: 28 of 34 inside their 80% ranges (82%).** Ranges are honest for a third retro. The misses: I672 below; I724's raw rates and v2's T4 above; I725's team share, the autoencoder's player share and player-style's B4 against the range.

**W25's check: the floor of 8 dreams holds.**

| Origin | Closed (all time) | Paid | Since retro 7 | Since retro 10 |
|---|---|---|---|---|
| Project | 235 | 87 (37%) | 43 of 137 (31%) | 7 of 31 (23%) |
| Retro | 28 | 9 (32%) | 2 of 11 (18%) | none closed |
| Dream | 44 | 12 (27%) | 8 of 36 (22%) | 2 of 9 (22%) |

Dreams pay 0.73 of the project rate all time, 0.71 since retro 7 and 0.96 since retro 10. The rule needs half. Every origin keeps falling.

**The process (W18; [`retro11_costs.py`](retro/explore/retro11_costs.py), output [`.txt`](retro/explore/retro11_costs.txt)):**
- **Since retro 10 (two days):** 799 messages, 3.6M fresh tokens in, 179.0M cached and 0.99M out. 1.2 times retro 10's period.
- **The strategy chat's roles work took the most:** 204 messages in the `player-style-reopen` folder (the reopening, v2's kickoff and its four looks), plus 75 in the merge folder.
- **Builds:** player-style 79, roles v2 63, qb-talent's second 56. **Pitch explorations:** player-style 88, market 74, scorekeeper 51. D10 43. This retro 17 so far.

**Results that changed on a re-run or a check:**
- **The fourth look's autoencoder had 4 of 8 codes dead.** A disclosed refit brought all 8 alive and tied PCA; the pre-registered verdict (I723 failed) stands.
- **The linebacker score was blank for 2016-2017** (coverage charting starts in 2018), which changed the named-pair number; re-run from 2018 (fourth_te).
- **I725's "holds" on raw rates was an artifact** of a tiny QB connected set (shares above 1); disclosed and ignored.
- **The v2 build's ladder turned on seed noise:** the autoencoder beat PCA by the margin rule but ties it in codes (I729 tests an ensemble).
- **Rehearsal (step 5) moved F650 to unclear** for QB depth.

### 3. The ideas homed here, run

None. Every open idea needs a build's code or a batch's harness (W7).

### 4. The patterns, updated

- **P33 (style travels, efficiency doesn't): holds, with a size.** The v2 build's split puts the player at about 0.46 of a code, the team-season at 0.06-0.11 and the player x team match at +0.09 to +0.23 (PCA). The embedding follows movers at least as often as the raw rates (I724, 72%). D10 extended it to QB scrambles (99% kept) and backs' targets a pass snap (60%: under the bar, but real). **The edge of it:** QB depth of throw sits on the line (step 5), and a back's carries a run snap never follow (0.00 at 80+ run snaps, 0.24 at 150+). Rushing volume is the team's allocation.
- **P34 (new sources, outcomes and designs pay twice as often): failed its first test.** 22% against 23%. The record now says: **nothing on old targets pays much, whatever the source** (every origin is falling), and new *targets* (the line) hit P31's wall. P34 is kept as a hypothesis only in its narrow form, the one retro 10 actually saw: new information (QBR, the combine) on a player target. That form went 1 of 1 this round (I676).
- **P31 (Elo and the market are a wall at the margin): holds, stronger.** market's exploration: 1 of 10 ideas paid (I684, fading), H199-H202 failed. The CEO parked it.
- **P4 (methods tie the simple version): holds.** The autoencoder ties PCA in codes (I723, the v2 build), H212's chance-of-a-pass method failed as a method (its column paid as I716, an input).
- **P36 (new): interactions are 0 for 6.** H210, H211, H213, I721, I726 and the named pair all sit at or below their shuffled copies. The team's part sits in the player x team match term, not in offense x defense pairs (F674). **What it predicts:** the next offense x defense interaction fails too, unless it's tested where the matchup can't be avoided. **The reading worth testing** (I733): the defense picks its personnel against the offense, so bad matchups rarely happen on the field. If I733 holds, the CEO's matchup intuition is right about football and wrong only about where it shows.
- **P35 (a charted column can belong to its recorder): held its first forward test.** H198 held (two+ charted columns shift with the recorders); H197's "three or fewer lean on the stadium" failed as worded.

### 5. Rehearsal ([`retro/explore/retro11_rehearsal.py`](retro/explore/retro11_rehearsal.py), output [`.txt`](retro/explore/retro11_rehearsal.txt))

**One conflict:** F650 says a QB's depth of target travels (79% kept); I720 found depth of throw just missed as a rate (kept 0.52, lower bound -0.02). **Re-run at other floors and eras:**

| Floor (throws with air yards) | Movers | Kept | Lower bound | Follows? |
|---|---|---|---|---|
| 120+ | 45 | 0.52 | -0.02 | no |
| 200+ | 30 | 0.80 | +0.04 | yes |
| 300+ | 20 | 0.60 | -0.23 | no |
| 200+, 2016-2020 pairs | 11 | 0.36 | -0.67 | no |
| 200+, 2020-2024 pairs | 19 | 1.03 | +0.06 | yes |

**F650 is marked unclear for QB depth** (its row now says so); its scramble rate (99%) is untouched. The point is likely right (about two thirds kept), but 20-45 movers can't settle it, and the earlier era says much less.

**A second re-run, a back's carries a run snap** (F657 and I717 lean on it): 80+ run snaps keep 0.00 (69 movers), 150+ keep 0.24 (33, lower -0.10), 250+ too few. It doesn't follow at any floor. F657 stands.

### 6. Dreaming

Eight dreams (W25), at least one through each lens. All are in `IDEAS.md` with odds and ranges, homed in **D11** (`NIGHT_BATCHES.md`, unrun). Four use the v2 codes, deliberately: they are the cheapest way to see whether the new map earns its place downstream.

| Dream | Lens | Claim | Odds | Expected size (80% range) |
|---|---|---|---|---|
| I731 | (c) | The team-season part of the v2 codes follows the play-caller who moves | 35% | kept 40% (0% to 80%) |
| I732 | (a) | I676 taken to every position: the combine sets every rookie's first codes | 55% | +12% of the squared error (+3% to +30%) |
| I733 | (b) | Interactions flipped: the defense chooses away from the matchup (its personnel follows the offense's codes) | 60% | +2.5 points of nickel share per sd (+0.5 to +6) |
| I734 | (c) | A scrambler's sacks and his line's rating, added | 45% | +3% (-1% to +8%) |
| I735 | (d) | Ecology's niche overlap: a mover's target share falls with how much his codes overlap the room's | 35% | -1.5 points per sd (-4 to 0) |
| I736 | (e) | F640 attacked: do receivers move to teams that already throw deep? | 20% it breaks | kept 70% (50% to 85%) |
| I737 | (f) | Peer effects: a stayer's code drifts toward his new teammates' | 12% | slope +0.05 (-0.02 to +0.12) |
| I738 | (g) | `load_contracts` (listed, never read): guaranteed money left keeps a player on the field | 40% | +1.5% (+0.3% to +4%) |

`load_contracts` is already in `DATA_SOURCES.md` (OverTheCap via nflverse, with the snapshot caveat), so I738 needs no new sign-off.

### 7. Pitches: new experts

**First, retro 10's pitches, scored** (W34's second guard):

| Pitch | Picked | Explored | Built | Used downstream | The odds then |
|---|---|---|---|---|---|
| A. `player-style` | yes | go | yes, a descriptive table (a4b17b67) | **no**: neutral on movers' yards and slightly harmful on the receiving board (F663, F664); now an exploratory project feeding roles v2 | go 85% (right); used 35% (not so far) |
| B. `market` | yes | yes, then parked by the CEO | no | no | go 75% (parked: a no-go for now); a pocket 25% (none found) |
| C. `scorekeeper` | yes | go | no; brief ready, no-noise target approved | not yet | go 80% (right); used 30% (pending) |

**The record: 3 of 3 picked, 2 go, 1 built, 0 used downstream.** Too early to say pitches beat projects chosen the old way; the honest read is that all three were picked at once, so the CEO's pick didn't filter. The bad one (the end-to-end model) was passed over, as meant.

**This retro's pitches.** The four from `docs/COMPLEX_METHODS.md` (written 2026-12-09 at the CEO's request, on `pcf/complex-methods`, not yet picked) carry over unchanged and are summarized here; three new ones follow. All are unranked (a taste call: question 1).

**Carried from COMPLEX_METHODS.md** (full text there):
- **A. PCF WAR:** every player in points and wins, through a team model, validated by knockouts (the matched-absence design must find the team losing about what the player was worth), movers and unannounced absences; two of three designs must agree. Go 70%; used 40%.
- **B. The draft-slot discontinuity:** what a draft pick causes (round 1's last picks against round 2's first), over years 1-4, with placebo cutoffs. Go 65%; used 35%.
- **C. Coaching choices as treatments:** fourth-down and two-point matching, wind as an instrument for the pass rate, coordinator changes as event studies. Go 60%; used 25%.
- **D. One learned expectation for every play:** a neural net on 874,000 plays, judged downstream (does every over-expected measure repeat and forecast better?). Go 55%; used 20%.

#### E. `allocation`: who gets the pie on a new team (new)

- **The gap.** The v2 build found the team's part lives in the **match** of player and team (+0.09 to +0.23 of a code; short-yardage carries +0.33), and a back's carries never follow him. We can't say where a mover or rookie slots into his new team's shares, and that is most of a fantasy offseason.
- **What it joins:** the v2 split (I717, I724, I725, the build), F2 (a mover's backfield split is the new backfield's), F657, P33, P36, player-opportunity's rookie rows (I493), I531 (vacated opportunity), I735 (niche overlap, D11).
- **The method.**
  - **Causal:** movers as the natural experiment, with the shares inside a team-game forced to sum to one (a multinomial share model: each player's code against the team's usage profile).
  - **Exploratory:** economics' two-sided matching (Choo and Siow's marriage-market model), or a recommender's matrix factorization of player codes x team profiles, held out on movers.
- **It feeds:** `player-opportunity` (movers and rookies), fantasy's offseason board, dynasty values. **Cadence:** `offseason_events`, then `in_season` as the shares settle.
- **What we expect:** like a team's salary cap: the total is fixed, so a new arrival's share is someone else's loss, and the fit decides who loses.
- **The odds:** go 75% (the match term is already measured); used downstream 30% (player-opportunity's vacated and reconciliation work already covers much of it).
- **The case against:** the match term is the noisiest part of the split, and allocation may be mostly the depth chart, which we see only after the fact.

#### F. `referee-crews`, reopened as an instrument (new; a source we haven't read)

- **The gap.** Crews are assigned, not chosen, two days before kickoff, and a crew's penalty rate repeats (r +0.30, COMPLEX_METHODS §1). Nothing in PCF reads `load_officials`. We can't say what penalties cause: drives extended, pass rate, totals, props.
- **What it joins:** the parked `referee-crews` project, I414 and I585 (its old ideas), P31 (needs a second outcome below the margin, W32), P35 (the recorder's share of a column).
- **The method.** **Causal:** the crew as an instrument for a game's penalties (an instrument's textbook case: assignment is near random). **Exploratory:** a crew's style vector (holding, pass interference, roughing) clustered into types, like the v2 codes for officials.
- **It feeds:** totals and props (a crew that flags pass interference may lift passing yards), the game simulator's penalty draws. **Cadence:** `in_season` (known two days before).
- **The odds:** go 65%; used downstream 15% (P31: the market may already price crews).
- **The case against:** the effect per game is likely small (a few penalty yards), and the market watches crews.

#### G. `money`: what a contract causes (new; a source we haven't read)

- **The gap.** We can't say whether a veteran plays because he's good or because he's paid. B asks it of draft picks; this asks it of every veteran contract, with the year guarantees run out as the event.
- **What it joins:** the parked `contract-motivation` project, aging (F140), availability, player-opportunity, I738 (D11), B (the same sunk-cost question; B and G could share one kickoff).
- **The method.** **Causal:** an event study around the guarantee cliff (the season a player's remaining guarantees reach zero, when cutting him becomes cheap), difference-in-differences against players of the same age and snaps whose cliff is later. **Exploratory:** a survival model of being released, with dead money as a covariate.
- **It feeds:** dynasty values, player-opportunity's next-season shares, career-snaps. **Cadence:** `offseason_events`.
- **The odds:** go 55%; used downstream 20%.
- **The case against:** `load_contracts` gives only the year signed and is a snapshot (`DATA_SOURCES.md`), so restructures and cuts before a season can leak; a clean history may need the snapshot's own dates.

#### The tempting but bad one: a matchup engine for every offense x defense pair

- **Why it tempts.** The CEO's matchup intuition is strong and football-true on film; every broadcast talks about matchups; the v2 codes make every pair computable.
- **Why it's bad now:** P36. Six tests, every pair and rank-2 versions included, found nothing beyond main effects. A project built on it would be a method on old columns (P4) resting on 0 for 6. **The right first step is I733 (D11):** if the defense chooses the matchups away, the engine's target is the defense's choice, not the play's outcome, and that would be a different, better pitch.

### 8. New ideas and predictions

- **No new step-8 ideas:** the dreams and pitches carry this retro's new ideas.
- **Predictions for open ideas** are the odds already in their rows. None is changed.
- **Open hunches:** H214 stands as written (the CEO 25%, Claude 35%; N19). H141 stands.

### 9. The findings table

- Rows added at their merges since retro 10: F650-F657 (D10), F660-F667 (player-style's build), F670-F673 (qb-talent's second build).
- **This retro adds F674** (offense x defense role interactions add nothing beyond main effects: six tests, P36) and **marks F650 unclear for QB depth** (step 5).
- roles-archetypes v2's build adds its rows at its own merge.

### 10. How we're working

Proposed workflow changes, for the CEO to accept, edit or reject:

**W35: an interaction claim gets a selection check first.** Before an offense x defense (or any player x player) interaction is tested on outcomes, a cheap check asks whether one side chooses the matchup away: does the defense's personnel follow the offense's? If it does, the interaction is tested where it can't be avoided (a mismatch the defense couldn't fix: hurry-up, injuries mid-drive), or on the defense's choice itself. **Why:** P36, 0 for 6, and the likeliest reason is selection, not that matchups don't matter. The CEO's claim stays as worded; this adds a twin, like the plain twin for conditional claims.

**W36: new ids are checked against open branches.** Before a retro or a build writes new I-, F- or H-numbers, it reads the highest number on every unmerged branch (and any reserved in a branch's RESULTS.md), and starts above it. **Why:** this retro found I727-I730 reserved in the v2 build's RESULTS.md, unmerged; writing dreams from I727 would have made two different ideas with the same number at merge time.

**A question, not a proposal:** Claude's ideas paid about 60% of their odds for two retros running. Retro 6's W20 (shade the odds) was rejected for good reason. Claude's plan is to keep its gut call and say so when a low-odds idea is written only to close a question.

### The CEO's answers (2026-12-10)

> "So I reject workflow 35, but I accept workflow 36. The next kickoff that I would like to do is draft slot causes. I sign off on next-gen stats receiving data. That's great. As long as it's free and as long as we can access it consistently, we can totally use it. You basically have to sign off no matter what."

- **W35 is rejected.** Interaction claims keep the usual tests (and the plain twin when conditional); no selection check is required first. I733 stays in D11 as a dream.
- **W36 is accepted** (written into `CLAUDE.md`, under Git): new I-, F- and H-numbers start above the highest on any unmerged branch, and above any a branch's RESULTS.md reserves.
- **Pitch B is picked: the draft-slot discontinuity**, what a draft pick causes. It enters the registry as `draft-slot` (`idea`, horizon next) and the roadmap as next, and goes through the kickoff (W34's first guard). The pitch record: retro 11's seven pitches, 1 picked (B); A, C-G and the bad one not picked this time, and can come back.
- **NGS receiving is signed off** (`load_nextgen_stats`, receiving: separation, cushion and the rest), free and refreshed weekly. Recorded in `DATA_SOURCES.md`. I700 (separation as a style measure) loses its block and moves to N20, as a rate in v2's position-less frame.
- **Merge and push:** not asked for; the branch waits.

---

## Retro 10 (2026-12-08)

> The CEO, 2026-12-08: "Retro 10 now please. I would like to add another step to the retros ... if you included a step where you brainstormed like 3 options for new projects or new experts that kind of piece together a bunch of ideas, a bunch of findings, a bunch of hunches, and some interesting causal methods, then I think I can say, hey, number 1 and number 2 are really good. Let's add those to our roadmap, and we can then build them later."

**Why now:** W31 made it due. Five night batches have run since retro 9: N16, N17, D8, D9 and N18. No build finished. live-experts' round 2 merged its steps 1-4 and is still building.

**Read:**
- hunches H71, H74 and H193;
- every idea closed since retro 9;
- findings F590-F644;
- the five batch reports in `retro/batches/`.

**What we expected (W16):** retro 9 again. P31 holds; dreams pay about a quarter; Claude's ideas pay near their odds. Only what went against that is told in detail.
- **Against the frame: Claude's ideas paid 5 of 30 at 37% average odds.** Claude was overconfident by about half. Two batches paid nothing (N16 and D8). N17's revisions of shipped experts shipped none (P34).
- **Against the frame: the CEO's three hunches scored 2 of 3**, with H74 and H193 held in part.

### 1. The backlog, sorted (2026-12-08)

**44 ideas were open** before this retro. **53 are open after it**, with the nine dreams (I670-I678). W33's parse flags no closed row left in Open.

**The homes (W24), checked:**

| Home | Ideas | Status |
|---|---|---|
| **D10 (new)** | I670-I678 | Unrun |
| `qb-talent`'s next build | I560, I565, I571, I650 (and I471, graduated into it) | Unrun, not scheduled |
| `player-opportunity`'s next round | I531, I540, I541, I563, I591 | Unrun, not scheduled |
| `team-strength`'s build | I380, I381, I382, I384, I411, I419, I420 | **Parked again on 2026-12-07, with no build planned.** The CEO's call (question 3) |
| `game-simulator` | I255, I443, I521, I587 | Not kicked off |
| N11, After 2026 | I6, I8, I42, I173, I211, I256, I570 | Waits for 2026's data |
| Other next builds | voe (I510a, I613), line-play (I611), context-live (I552, I612), availability (I551), td-expert (I550), opportunity-quality (I553), live-experts' next round (I630, I631) | Unrun |
| Other builds not yet kicked off | career-snaps (I201, I202, I205), kicker-dst (I264), market (I150, I241), play-caller (I400's forecast part) | Unrun |

**A crowd in next builds:** 24 of the 44 sit in the next builds of experts already shipped, and none of those builds is scheduled. N17 was retro 8's answer to the same crowd, and its 11 revisions shipped nothing (P34). So the two biggest piles become their own builds only when a product needs them. `qb-talent`'s and `player-opportunity`'s next rounds are what fantasy projections would call first.

**The verdict sweep (W29):**
- **H141:** open, kept by the CEO for its game-plan part.
- **H44:** mixed, from 2026-11-14. Its row predates the verdict columns.
- H71, H74 and H193 were closed by the CEO (2026-12-07 and 2026-12-08). No other hunch row lacks a verdict.

### 2. How the predictions scored ([`retro/explore/retro10_calibration.py`](retro/explore/retro10_calibration.py), output [`.txt`](retro/explore/retro10_calibration.txt))

**The CEO: 3 hunches, 2 held (H74 and H193 in part, scored 0.5 each), average odds 50%, Brier 0.197.**

| | Bets | Held | Average odds | Brier |
|---|---|---|---|---|
| **The CEO** (H71 30%, H74 40%, H193 80%) | 3 | 2.0 | 50% | 0.197 |
| **Claude's number on the same 3** | 3 | 2.0 | 28% | 0.234 |
| Claude's side bets on H193 | 4 | 2 | 55% | 0.056 |

- **H71 held: real, doesn't pay.** Beside no player information, the learned space improves every play outcome. It adds nothing beside the plus-minus sums, except on the depth of a throw (F594).
- **H74 held in part.** At 1,000 matches, 3 of 4 outcomes improve. A straight-line fit does as well.
- **H193 held in part.** Depth of target and yards-after-catch share travel with a receiver. Touchdown rate and contested catch rate don't repeat even for receivers who stay (F640-F643).
- **The CEO beat Claude's number this time,** on three bets. Both H71 and H74 were methods, and Claude had marked them down for that (P4). Both proved real and didn't pay, which is P4's own prediction, so each of us was half right.
- **Running totals over nine retros:**
  - the CEO's claims: 39.5 of 79 (50%);
  - the CEO's methods: 13.5 of 45 (30%).

**Claude's ideas: 30 bets closed, 5 paid (17%), at 37% average odds; Brier 0.166** (retro 9: 45% at 48%, 0.210). These are scored on the bet's own event, not on whether the row graduated: I562, I572 and I584 graduated as checks while their bets failed.

| | Closed | Paid | Average odds |
|---|---|---|---|
| Project-born | 12 | 2 (I471, I520) | 49% |
| Retro-born | 3 | 1 (I590, by the letter) | 35% |
| Dreams | 15 | 2 (I603, I607) | 29% |
| Odds under 35% | 13 | 1 | 25% |
| Odds 35-55% | 14 | 3 | 42% |
| Odds 56% and up | 3 | 1 | 72% |
| By batch | N16 0 of 4; N17 3 of 11; D8 0 of 6; D9 2 of 9 | | |

- **The middle band paid half its odds** (21% at 42%). Retro 9's paid more than its odds (60% at 45%). Over both retros: 15 of 52 (29%) at 42%.
- **What failed:**
  - N17's revisions of shipped experts: I460, I470, I484, I486 and I487;
  - D8's and D9's team-level dreams: I580, I582, I601, I602, I604, I606 and I610 (P31).
- **What paid:**
  - a new source (I607, ESPN's QBR);
  - a matched design on a new question (I603);
  - a simplification (I471);
  - a description of the past (I520).

  None of them was a new method on an old column (P34).

**Sizes: 35 of 43 results landed inside their 80% ranges (81%).** That is the best yet (retro 6: 55%). Seven of the eight misses were **below** the range: team inputs at the margin (I601, I602), VOE's revisions (I460, I486), I583 and I606. The eighth was I586's receivers, outside. The ranges are honest now; the middles of the team bets are still too kind.

**W25's check: the floor of 8 dreams a retro holds.**

| Origin | Closed (all time) | Paid | Since retro 7 | Since retro 9 |
|---|---|---|---|---|
| Project | 186 | 82 (44%) | 36 of 109 (33%) | 5 of 23 (22%) |
| Retro | 24 | 9 (38%) | 2 of 11 (18%) | 0 of 3 |
| Dream | 35 | 10 (29%) | 6 of 27 (22%) | 3 of 17 (18%) |

These counts come from the rows' status: a graduated check counts as paid, and rows closed "not planned" count as unpaid. Dreams pay at 0.66 of the project rate all time, 0.67 since retro 7 and 0.80 since retro 9. The rule needs half, so it holds. **Every origin is falling:** project-born ideas paid 47% all time at retro 9, and 22% since.

**The process (W18; [`retro10_costs.py`](retro/explore/retro10_costs.py), output [`.txt`](retro/explore/retro10_costs.txt)):**
- **Since retro 9:** 669 messages, 4.0M fresh tokens in, 143.5M cached and 0.78M out. That is 1.7 times retro 9's period, in one day.
- **live-experts' round 2 took 40% of the messages** (265; folder `vacated-build`).
- **The merge folder took 184** (27%). It holds this chat's live-record setup and the merges of six branches, so not all of it is merging.
- **The batches:** N17 61, D8 39, D9 30, N16 40 and N18 15.

**Results that changed on a re-run or a check:**
- **H74's first run leaked:** the sack outcome "gained" 16% because blank columns gave the answer away. It was caught and fixed before the verdict.
- **I581's pass rule was changed after its result.** The report says so: as written it passed; as the idea meant it, it failed.
- **N18 found that 2006-2008 has no receiver on incompletions.** The clean 2009-2024 reading gave the same four verdicts.

### 3. The ideas homed here, run

None. Every open idea needs a build's code or a batch's harness (W7).

### 4. The patterns, updated

- **P31 (Elo and the market are a wall at the margin): holds, stronger.** Seven more team or game inputs tied or lost at the margin (I580, I582, I601, I602, I604, I606, I610), and I605's second outcome tied. Since retro 7, none has paid.
- **P32 (absences are smaller than they look): revised.** Two results reshape it:
  - The starting QB is the exception, and a large one. Matched on the team's form, his absence costs 0.059 EPA a play and 3.1 points; the plain before-and-after **understates** it (F633).
  - A lineman's absence moves pressure only when nobody announced it (F590).

  So P32 now reads: **absences anyone can see coming are smaller than they look, except the starting QB's.**
- **P33 (new): style travels, efficiency doesn't.** Measures of how a player plays follow him to a new team:
  - a receiver's depth of target, kept 82% (F640);
  - his yards-after-catch share, kept 75% (F641);
  - a defender's share of targets, kept 96% (F591).

  Measures of how well it turned out don't follow him:
  - a receiver's shipped EPA value, kept 22% (F626);
  - a QB's and a back's value, kept 2% and −9% (F442);
  - touchdown rate (F642);
  - contested catch rate (F643).

  **Defense breaks the split:** its job values travel too (F441: pass rush 94%, coverage 95%). So P33 is an offense pattern so far: on offense, the result depends on the teammates, while a pass rush wins or loses one on one.

  **It predicts:** I670 and I678 hold (QB and back style travel); I671 holds (the new QB owns part of a receiver's efficiency).
- **P34 (new): the old columns on the old targets are running dry.** The record:
  - ideas' pay rate fell retro by retro (project-born 47% all time, 33% since retro 7, 22% since retro 9);
  - N17's 11 revisions of shipped experts shipped none;
  - what paid this round was new information (QBR), a new design (I603's matching) or a simplification.

  P17 said new information over-reaches its range. P34 is its mirror: same-data methods now under-reach.

  **It predicts:** at retro 11, ideas that bring a new source, a new outcome or a new design (a mover, a match, a different target) pay at least twice as often as new features or methods on columns we already use. Retro 11 tags each closed idea one way or the other and checks. This pattern is also the record's case for the CEO's new step (step 7): the next gains are more likely at the level of a new expert or a new target than in another feature.
- **P35 (new, tentative): a charted column can belong to whoever recorded it.** The evidence:
  - the pass direction is the stadium scorer's (a stadium repeats r +0.68, a defense on the road +0.15; F621);
  - participation's pressure flag shifted in 2021 (F522);
  - contested catches don't repeat for anyone (F643).

  Before a charted column is read as a team's or a player's trait, its home and road split is a cheap check.
- **P29 (batch follow-ups rarely pay): not tested.** Every closed follow-up this round (I640-I642, I651, I652, I660-I662) was closed "not planned" under W28 without a run.

### 5. Rehearsal

**Conflicts found:** three pairs that later results contradicted. Each was already cross-noted at its batch's merge, so nothing new is marked unclear.
- **F555 against F633:** the before-and-after overstates a team's absence effect in general, and understates the QB's.
- **F442 against F626:** the receiver's 91% kept is the yards-after-catch form.
- **F514 against F590:** the lineman term lives in unannounced absences.

**Re-runs:** none here. The three findings the pitches below lean on each carry a second reading inside their batch:
- F640 on 2009-2024;
- F621 on road games;
- F633 on health absences.

**F601** (the fourth-down coordinator term) stays unclear, as its row says.

### 6. Dreaming

Nine dreams (W25), at least one through each lens. All are in `IDEAS.md` with odds and ranges. Six lean on P33, deliberately: they are cheap tests of the strongest new pattern, and they double as the go test for pitch A below.

| Dream | Lens | Claim | Odds | Home |
|---|---|---|---|---|
| I670 | (a) | A QB's style travels; his efficiency doesn't | 50% | D10 |
| I671 | (b) | F626 flipped: the new QB owns a moved receiver's efficiency | 45% | D10 |
| I672 | (c) | A mover's depth of target is his own plus his new QB's, added | 60% | D10 |
| I673 | (d) | Labor economics' movers design (AKM) splits a receiver's value into his and his team's | 40% | D10 |
| I674 | (e) | F633 attacked: is the QB's cost other injuries riding along? | 20% it breaks | D10 |
| I675 | (f) | Touchdown rate is noise, except a big receiver's in the red zone | 15% | D10 |
| I676 | (g) | Combine speed and size set a rookie's style (`load_combine`, unread so far) | 60% | D10 |
| I677 | (b) | F590 flipped: teams plan around an announced lineman absence | 40% | D10 |
| I678 | (a) | A back's receiving style travels; his rushing efficiency doesn't | 55% | D10 |

**D10,** retro 10's batch, is added to `NIGHT_BATCHES.md` (unrun). `load_combine` is already in `DATA_SOURCES.md` (known the day after the combine), so it needs no new sign-off.

### 7. Pitches: new experts (the CEO's new step, run here as a trial; W34 below)

Each pitch joins findings, hunches and ideas into one expert. Each names the gap it fills, a causal or exploratory method, what it would feed, and its odds. Following "Brainstorm, then build", the three strong pitches come with one tempting but bad one. **The pitches are a taste call, so they are unranked:** the CEO's instinct comes first (question 2).

**What separates good from bad here (P34):** a good pitch brings something the models haven't seen:
- a natural experiment (movers);
- a new target (the line itself);
- a new variable (who recorded the stat).

A bad pitch brings a new method to the same columns.

#### A. `player-style`: what belongs to the player, and what to the team

- **The gap.** We can't say which part of a player's numbers will come with him to a new team. VOE's value doesn't travel for QBs, backs or (as shipped) receivers (F442, F626). Style does (F640, F641, F591; P33). Every free-agency and trade projection, every dynasty value and every rookie projection is a question about this split.
- **What it joins:**
  - findings F440-F442, F591, F626, F640-F644 and F625;
  - the CEO's H193 (held in part);
  - ideas I173 (movers' pull) and I591 (job values as opportunity's efficiency term);
  - dreams I670-I673, I676 and I678.
- **The method.**
  - **Causal:** labor economics' two-way fixed-effects design (AKM). Each player-season's stat is split into a player effect and a team-season effect, identified by players who move, and shrunk.
  - **Exploratory:** the player effects for every stat form a style vector, which is clustered into types. A type is a portable label (a "deep separator", a "YAC slot") that roles-archetypes doesn't give.
- **Data:** play-by-play (2006 on), participation's routes and alignment (2016 on), NGS, the combine and the trades file. All are free and all are already read except the combine.
- **It feeds:**
  - `player-opportunity` for movers and rookies;
  - `fantasy-projections`' offseason board and `dynasty-values`;
  - qb-talent, for a new QB's receivers (I671).
- **Cadence:** `offseason_events` (free agency, trades, the draft) and `retrospective`.
- **What we expect:** like splitting a wage into the worker's part and the firm's part: most of a receiver's efficiency will turn out to be his team's, and most of his style his own.
- **The odds:**
  - 85% the exploration is a go (F640 and F641 already show signal);
  - 35% it ships something a downstream forecast uses, since F644 found style alone adds nothing to a mover's targets. D10 runs first and is the cheap prior.
- **The cost:** an exploration and one build.
- **The case against:**
  - movers are few (about 15-25 receivers a season, and fewer QBs);
  - the split assumes a player's effect doesn't change with his team, and fit is exactly what that leaves out.

#### B. `market`: where the line is slow

- **The gap.** PCF's first success test is beating the closing line, and no expert targets the line itself. P31 says our team inputs can't beat Elo or the market at the margin. So this flips the question: not "can we out-forecast the line?" but "where is the line late?"
- **What it joins:**
  - findings F633 (a QB's absence costs 3.1 points, matched), F636 (no overreaction to missing value), F150 and F151 (the wind tax beats the close) and P31;
  - ideas I150 (the move from open to close as a target), I241 (the market under-reacts to a QB change by our value, 0.22 points a point) and I211 (the wind bet, live, already being recorded);
  - the CEO's success test (closing line value).
- **The method.**
  - **Causal:** an event study around news: injury reports, inactives and weather updates. The question is how the line moves in the hours after, and whether the game's result keeps moving the same way (finance's drift after earnings news).
  - **Exploratory:** the margin beyond the closing spread as the target, with our experts' disagreement with the line as the only inputs.
- **Data:**
  - closing spreads and totals in nflverse's schedules (1999 on);
  - our collected lines with times (odds-collection, from November 2026);
  - injury report times (`date_modified`);
  - the weather forecasts environment archives.
- **It feeds:** the betting products (props, futures, a weekly card), and the CLV scorecard directly.
- **Cadence:** `in_season`.
- **What we expect:** like post-earnings drift. The market is right on average, with a few small, slow pockets around specific news (a QB ruled out late, wind), worth well under a point.
- **The odds:**
  - 75% the exploration is a go;
  - 25% it finds a pocket worth 1+ point that holds on held-out seasons beyond the vig.
- **The cost:** the exploration takes a session on closing lines alone. The timing work waits for a season of our own collected lines.
- **The case against:**
  - P31 is a wall we've hit more than a dozen times since retro 7;
  - the vig eats small edges;
  - our timed lines cover about 10 weeks so far.

#### C. `scorekeeper`: who recorded it

- **The gap.** Some charted columns describe the recorder, not the play (P35). Every expert that reads a charted column may be fitting a stadium or a season. Nothing measures that today.
- **What it joins:**
  - findings F621 (the pass direction is the stadium's scorer), F522 and F510 (participation's 2021 pressure shift), F643 (contested catches don't repeat) and F637 (ESPN restates QBR);
  - idea I511;
  - N18's data limit (no receiver on 2006-2008 incompletions).
- **The method.**
  - **Causal:** a home and road contrast. The same team is recorded by different scorers on the road; the same stadium's scorer records different teams. Each charted column gets a stadium effect, a season effect and a team effect, like baseball's official-scorer studies and the NBA's home-scorekeeper bias in assists and blocks.
  - **Exploratory:** a measurement-error correction (errors-in-variables) that says how much each shipped expert's slope is attenuated by the recorder's noise.
- **Data:** play-by-play's charted columns (direction, air yards, yards after the catch, QB hits), participation (pressure, coverage, time to throw) and FTN. All are free and already read.
- **It feeds:** every expert that reads a charted column (context, line-play, dline-play, schemes, roles), as a cleaned column plus a reliability score per column and season.
- **Cadence:** `retrospective`, then `in_season` once the stadium effects are known.
- **What we expect:** like a lab calibrating each instrument before pooling readings. Most columns will be clean, and a few will be mostly the instrument.
- **The odds:**
  - 80% the exploration is a go (at least three charted columns with a stadium effect as large as the team's);
  - 30% a cleaned column moves a shipped forecast by 0.2%+, since most targets (yards, points) aren't charted.
- **The cost:** an exploration and a light build.
- **The case against:** it's plumbing. Its value is fewer false findings, which no forecast board shows.

#### The tempting but bad one: an end-to-end model of all 22 players

- **Why it tempts.** H71's learned space was real (F594). One deep model on every play would replace a dozen experts.
- **Why it's bad:**
  - It brings no new information. P4 says methods on the same columns tie.
  - H71 itself added −0.004% beside the plus-minus sums.
  - About 300,000 plays is thin for it.
  - It would dissolve the expert layer that makes findings traceable.

  It's the pattern P34 warns about, at full scale.

### 8. New ideas and predictions

- **No new step-7 ideas:** the pitches are this retro's new ideas at the expert level. P34's test (above) is retro 11's job.
- **Predictions for open ideas** are the odds already in their rows, written before any test. None is changed.
- **Open hunch:** H141 stands as written.

### 9. The findings table

- The batches added their rows at their merges:
  - F590-F595 (N17);
  - F600-F603 (N16);
  - F610 and F611 (live-experts);
  - F620-F627 (D8);
  - F630-F638 (D9);
  - F640-F644 (N18).
- This retro adds no rows. Step 5's cross-notes were already in place.

### 10. How we're working

Proposed workflow changes, for the CEO to accept, edit or reject:

**W34: pitches, a new retro step** (the CEO's proposal, written up). After dreaming, Claude writes **at least three pitches** for new experts or projects, plus one tempting but bad one. Each pitch:
- joins findings, hunches and ideas the logs already hold;
- names the gap it fills (what we can't say today);
- brings a causal or exploratory method;
- says what it would feed and its cadence;
- carries odds of a go and odds it ships something used downstream.

At least one pitch brings a source, a target or a design we haven't used (P34). The pitches come unranked (a taste call), and the CEO picks.

**What happens to a pick:**
- It enters the registry as `idea`, and the roadmap as "next".
- It then goes through the normal kickoff: the usual way, analogies, the data menu, then the CEO's hunches. The pitch never replaces the kickoff, so it doesn't anchor the hunches. A pitch names gaps and methods, never hunches.
- A pick's dreams and ideas go in the retro's dream batch, so its go test runs cheaply first.

**What happens to a pass:** a pitch not picked is written in the retro with its reason, and can come back.

**How pitches are scored:** each retro scores the past pitches as picked, explored (go or no-go) and shipped downstream, so we learn whether pitches beat projects chosen the old way.

**The new step numbers:** steps 7-9 become 8-10, as in this retro.

### The CEO's answers (2026-12-08)

> "Yeah, so the new workflow 34 is great. I like how you added those two guards. I like all three pitches. I think we should go with all three, A, B, and C. Team strengths 7 parked ideas. We should keep them because team strength, we can always reopen it in the future, and I think we will eventually. We just need, better features and a better understanding of how to shift that expert. And D10, yeah, we can run it tonight. Everything that gets run in the nighttime, I will always just tell you when to do it, so you don't need to do anything about it. Like, you don't have to ask me if it'll run or not, because I can handle that. And then yeah, you can merge Retro 10 into main, and then let's start with the player style brief and exploration after you merge."

- **1, W34 is accepted** with its two guards (written into `CLAUDE.md` as the retro's step 7; the old steps 7-9 are now 8-10).
- **2, all three pitches are picked:** `player-style`, `market` and `scorekeeper` enter the registry and the roadmap as next. **The pitch record starts:** 3 of 3 picked (the bad one passed, as meant). `player-style` is kicked off first (the CEO: "let's start with the player style brief and exploration").
- **3, team-strength's seven ideas stay homed in its build** (I380-I384, I411, I419, I420): it will be reopened "eventually", once better features say how to shift it.
- **4, D10 runs tonight.** **When batches run is the CEO's call from now on, and Claude doesn't ask:** "Everything that gets run in the nighttime, I will always just tell you when to do it."
- **5, the merge:** approved.

### The case against this retro

- **The ideas' 17% is one bad day, not a trend.** Retro 9 paid 45%. 30 bets have a wide interval (about 6% to 33%). P34 rests on the trend across retros as much as on this round.
- **Scoring by the bet's event, not the row's status, is new this retro.** On status, 7 of the 30 rows graduated (I471, I520, I562, I572, I584, I603, I607), which reads 23%. Either way it is well under the odds.
- **"In part" scored 0.5 is a choice.** Scored as held, the CEO goes 3 of 3; scored as failed (H193 as worded), 1 of 3.
- **The pitches were written by Claude from the logs Claude keeps.** They lean toward what the record can already see. Pitch B and the bad pitch are the counterweight, since one targets something the record can't score yet.

---

## Retro 9 (2026-12-07, called early)

> The CEO, 2026-12-07: "We can run retro 9 now anyway because I ran some batches of ideas last night"

**Why now:** the CEO called it. By W12 it wasn't due: no build has finished since retro 8 (2026-12-06). What's new is four night batches (N3b, N6, N10b and N15, all merged 2026-12-07) and two explorations (`referee-crews`, and `team-strength`'s reopened round), both parked.

**Read:**
- hunches H183-H192, and H6 (closed in N10b);
- every idea closed since retro 8;
- findings F540-F588;
- the four batch reports in `retro/batches/`;
- the two explorations.

**What we expected (W16):** retro 8 again. The CEO's methods fail and claims split; Claude's number beats the CEO's on the same claims; Claude's own ideas pay about 30% at 40% odds; batches pay about 1 in 3. Only what went against that is told in detail.
- **Against the frame: the CEO's hunches went 0 of 11.** Claims failed as often as methods. Every one was a team- or game-level claim tested beside Elo or the market (P31).
- **Against the frame: Claude's ideas were calibrated this time,** 10 of 22 at 48% average odds. The backlog's older ideas paid; the batch follow-ups didn't (P29 again).

### 1. The backlog, sorted (2026-12-07)

**57 ideas were open** before this retro. **66 are open after it**, with the nine new ones (I600-I607 and I610).

**A slip, fixed:** ten of VOE's sixth-look ideas (I445-I454) were closed on 2026-12-03 but left in the Open table. This broke W9's rule that a closed row moves in the same commit. They now sit in Graduated (I447, I449, I450, I452, I453, I454) and Killed (I445, I446, I448, I451), with their results unchanged. Retro 8's count of 70 open ideas included them.

**The homes (W24), checked:**

| Home | Ideas | Status |
|---|---|---|
| `team-strength`'s build | I380, I381, I382, I384, I411, I419, I420 | Unrun. Parked again today, with no build planned. The CEO kept them there at retro 8 (question 2) |
| N16 | I561, I562, I564, I572 | Runs tonight (the CEO, 2026-12-07) |
| N17, Revisions | I418, I460, I470, I471, I484, I486, I487, I510, I520, I590, I592; H71, H74 | Unrun |
| D8 | I580-I584, I586 | Unrun |
| **D9 (new)** | I600-I607, I610 | Unrun |
| N11, After 2026 | I6, I8, I42, I173, I211, I256, I570 | Waits for 2026's data |
| `player-opportunity`'s next round | I531, I540, I541, I563, I591 | Unrun |
| Other builds not yet run | career-snaps (I201, I202, I205), game-simulator (I255, I443, I521, I587), kicker-dst (I264), market (I150, I241), qb-talent (I560, I571), td-expert (I550), availability (I551), context-live (I552), opportunity-quality (I553) | Unrun |
| `play-caller` (parked) | I400's forecast part | Unrun |

**No idea needs a new home.** The batches are filling up, though. N17 holds 11 ideas and two hunches, and D8 and D9 hold 15 dreams between them. **The CEO's call** (question 3): order the nights.

**The verdict sweep (W29):**
- **H71 and H74:** open, homed in N17.
- **H141:** open, kept by the CEO for its game-plan part.
- **H44:** mixed, from 2026-11-14. Its row predates the verdict columns.
- No other hunch row lacks a verdict.

### 2. How the predictions scored ([`retro/explore/retro9_calibration.py`](retro/explore/retro9_calibration.py), output [`.txt`](retro/explore/retro9_calibration.txt))

**The CEO: 10 hunches (H183-H192), 0 held, average odds 37%, Brier 0.164.**

| | Bets | Held | Average odds | Brier |
|---|---|---|---|---|
| **All** | 10 | 0 | 37% | 0.164 |
| Claims | 6 | 0 | 35% | 0.152 |
| Methods | 4 | 0 | 39% | 0.183 |
| Additive | 5 | 0 | 36% | 0.136 |
| Conditional | 5 | 0 | 37% | 0.192 |
| **Claude's number on the same 10** | 10 | 0 | 24% | **0.071** |

- **H6** (2026-11-15, "almost certainly", read as 90%) failed in N10b: Brier 0.81 on its own.
- **The CEO's numbers were lower this round** (37% against 51% at retro 8), which helped: Brier 0.164 against 0.289.
- **Running totals over eight retros:** the CEO's claims held 39 of 78 (50%); methods 12 of 43 (28%). Conditional claims: 2 of 33 since retro 6 (1 of 19 at retros 6 and 7, 1 of 9 at retro 8, 0 of 5 now).

**Claude's ideas: 22 closed, 10 paid (45%), at 48% average odds; Brier 0.210** (retro 8: 29% at 40%, 0.223).

| | Closed | Paid | Average odds |
|---|---|---|---|
| Project-born | 14 | 8 (57%) | 48% |
| Retro-born | 3 | 1 | 53% |
| Dreams | 5 | 1 (I410) | 45% |
| Odds under 35% | 5 | 0 | 19% |
| Odds 35-55% | 10 | 6 | 45% |
| Odds 56% and up | 7 | 4 | 74% |

- **The low band is right** (0 of 5). **The middle band paid more than its odds** (6 of 10 at 45%).
- **The high band missed three at 60-75%:** I1 (ECR disagreement widens ranges), I52 (redundant traits widen ranges) and I414 (the crew owns the penalties; the crew's rate is real but adds nothing).
- **Batch by batch:**
  - N3b paid 3 of 4 (I66, I103, I139).
  - N6 graduated I45, I62, I64 and I244 in part, and killed five.
  - N10b graduated I141 and I410 (as a map).
  - N15 paid 0 of 3. Those were follow-ups born in N14, so P29 holds.

**Sizes:**
- **N10b's best measure landed above its range:** +1.4% against +0.35% (80% +0.15 to +1.2).
- **I45's interval widened 91%,** against a range of 0-60%.
- **New information over-reaches the top of the range again** (P17). In every other case with a range, the result was inside it.

**W25's check, as retro 8 asked: the floor of 8 dreams a retro holds.**

| Origin | Closed (all time) | Paid | Since retro 7 |
|---|---|---|---|
| Project | 166 | 78 (47%) | 32 of 89 (36%) |
| Retro | 21 | 9 (43%) | 2 of 8 (25%) |
| Dream | 20 | 7 (35%) | 3 of 12 (25%) |

Dreams pay at 0.74 of the project rate all time, and 0.69 since retro 7. The rule needs half, so it passes. (The project counts include the ten VOE rows moved out of Open in step 1.) The record is small: 20 closed dreams, and 21 still open.

**The process (W18; [`retro9_costs.py`](retro/explore/retro9_costs.py), output [`.txt`](retro/explore/retro9_costs.txt)):**
- **Since retro 8:** 394 messages, 2.0M fresh tokens in, 76.5M cached and 0.43M out.
- **The largest folders:** team-strength's reopened round (84 messages), N6 (41) and referee-crews (40).
- **A caveat:** the strategy chat's worktrees report the main checkout's branch (`retro-8`) in some lines, so they show as "-> retro-8". The folder name is the right label.

**Results that changed on a re-run:**
- **VOE's job values reproduced exactly.** The eighth look built them again from VOE's own code on all plays, and its plain sums matched the seventh look's (+1.73%) to the second decimal.
- **I459 changed on its strict check.** It gained +1.73% in the pass rules' frame, but tied (−0.15%) on 2022-2024, the seasons where every bottom-up part is read. It graduated flagged small, and the reason is written in the row.

### 3. The ideas homed here, run

None. Every open idea needs a build's code or a batch's harness (W7).

### 4. The patterns, updated

- **P2 (conditional claims fail): holds,** 0 of 5 this round (H183, H184, H187, H191, H192). It has now held across four retros.
- **P31 (new): at the game margin, Elo and the market are a wall for team-level inputs.** Since retro 7, every team- or game-level input tested on next game's margin or total beside Elo or the market has tied or lost:
  - team-strength's first round (F400s);
  - the referee crew (F581);
  - VOE beside top-down (F585);
  - the missing value (F587);
  - bins and interactions (F588).
  
  The gains came one level down: the unit's EPA (the limits look's passing unit), the yardstick's player boards (N10b's five measures) and VOE's roster-change test. **The consequence:** a team-level claim should also be scored below the margin, where it can pay (I610; W32).
- **P29 (batch follow-ups rarely pay): holds,** 0 of 3 in N15 (born in N14). The older backlog paid instead: N3b 3 of 4, N6 4 of 9.
- **P32 (new, tentative): absences are smaller than they look.** Three results point the same way:
  - F555: a before-and-after effect is mostly the team's form regressing.
  - F566: an owner leaving adds nothing.
  - F587: the missing value hurts as counted.
  
  F381 (a new QB means 4 worse games) still stands, so the QB may be the exception. I603 tests it with a matched design.
- **P17 (sizes): holds.** New information over-reached its range twice (N10b's best measure and I45).

### 5. Rehearsal

- **F587 and F555 now note each other.** Both say an absence's apparent effect is smaller than counted. No row conflicts.
- **The findings the next work leans on most:**
  - **VOE's values (F440):** reproduced exactly by a fresh run of VOE's code (step 2).
  - **F418** (a run part hurts bottom-up): agrees with I459's strict check, since VOE's gain is largest where line-play's run rating is missing.
  - **F565** (who owns which call): not re-run. It feeds I602.
- **No other conflicts found** in F540-F588.

### 6. Dreaming

Eight dreams (W25), at least one through each lens. All are in `IDEAS.md` with odds and ranges:

| Dream | Lens | Claim | Odds | Home |
|---|---|---|---|---|
| I600 | (a) | A QB's carry share against his role group (P27 on F561) | 30% | D9 |
| I601 | (b) | H191 flipped: the replacement's value, not the loss | 20% | D9 |
| I602 | (c) | The head coach's man rate (coach) plus the coverage value (player) on pass defense | 30% | D9 |
| I603 | (d) | Medicine's case-crossover design: an absence matched on the team's form | 45% (QB) | D9 |
| I604 | (d) | Inventory's safety stock: depth softens a starter's absence | 25% | D9 |
| I605 | (e) | F585 attacked: is bottom-up's loss only the missing preseason prior? | 20% it breaks | D9 |
| I606 | (f) | The market overreacts to injury reports | 12% | D9 |
| I607 | (g) | ESPN's QBR (`load_espn_qbr`, unread), beside qb-talent | 25% | D9 (needs the CEO's data sign-off) |

**D9,** retro 9's batch, is added to `NIGHT_BATCHES.md` (unrun).

### 7. New ideas and predictions

- **I610** (`retro 9`): VOE's sums and the missing value scored on the yardstick's team boards, below the margin (P31). 35%. Home: D9.
- **Predictions for open ideas** are the odds already in their rows, written before any test. None is changed.
- **Open hunches:** Claude's numbers stand as written (H71, H74, H141).

### 8. The findings table

- The batches and explorations added their rows at their merges: F540-F542 (N15), F550-F555 (N3b), F560-F566 (N10b), F570-F576 (N6), F580-F584 (referee-crews) and F585-F588 (team-strength).
- This retro adds only the rehearsal's cross-note (step 5).

### 9. How we're working

Proposed workflow changes, for the CEO to accept, edit or reject:
- **W31: a retro after two finished builds or four night batches, whichever comes first.** Most ideas now close in batches (22 since retro 8, with no build). W12's trigger let this retro come due only by the CEO's call.
- **W32: a team-level claim gets a second outcome below the margin.** When a hunch or idea is about a team or a game, its pass rule names the margin (or total) **and** one outcome below it: a unit's EPA or a yardstick team board. Then "real, but Elo already knows it" shows up as its own result (P31: no team input has paid at the margin since retro 7).
- **W33: the retro's sort moves closed rows.** The step-1 parse flags any row in Open whose status carries a verdict, and moves it. Ten slipped this time (I445-I454).

### The CEO's answers (2026-12-07)

> "So yeah, I accept all of your workflow proposals. I-607 is good for sign-off. We can totally use the QBR from ESPN. For which night after N16 we can do, I think we could do all three. I don't think they're going to take that much. We can split it up even. We could do N16 and N17 tonight. And then I think we're working together just fine. I think 10 failed hunches in a row is fine because they were all pretty low odds. I didn't think they would actually succeed. I was just kind of spitballing, trying to see if some long shots would pay off. And I think the routine is good. I think the data menu is good as of now, and I think you can merge Retro 9."

- **1, W31-W33 are accepted** (written into `CLAUDE.md`).
- **2, I607's source is signed off:** ESPN's QBR (`load_espn_qbr`) is in `DATA_SOURCES.md`, known the Tuesday after each week.
- **3, the nights:** N16 and N17 run tonight; D8 and D9 follow on a later night.
- **4, how we're working:** fine, says the CEO. **The ten failed hunches were long shots on purpose** ("I was just kind of spitballing"), at 37% average. Read that way, they scored well: Brier 0.164, the CEO's best yet. The routine and the data menu stay as they are.
- **5, the merge:** approved.

---

## Retro 8 (2026-12-06)

> The CEO, 2026-12-06: "Let's kickoff the next retro now"

**Why now:** it was due. Three builds have finished since retro 7: `game-replay` (2026-12-02), `voe` (2026-12-06) and `player-opportunity`'s second round (2026-12-06). Two explorations parked (`team-strength`, `dline-run`), and twelve batches ran (N3, N5, N5b, N7b, N8, N8b, N9 inside VOE, N10's first slice as C2, N13, N14, C1, C2), four of them by the external runner. The referee-crews kickoff (2026-12-05) waits behind this retro.

**Read:** hunches H163 to H182; every idea closed 2026-12-01 to 2026-12-06; findings F400 to F536; the three builds' RESULTS; the batch reports in `retro/batches/`.

**What we expected (W16):** a retro like retro 7. Additive claims hold, conditional ones fail; Claude's number beats the CEO's on the same claims; batches pay about 1 in 3. Only what went against that is told in detail.
- **Against the frame:** the CEO's additive claims held only 2 of 10 (retro 7: 10 of 12). The misses are methods (H166, H167, H169, H178, H180) and claims the free data can't see (H179, H181: no covering defender).
- **Against the frame:** batches paid far less than 1 in 3: N8 0 of 7, N8b 0 of 4, N9 0 of 3, N13 a tie.

### 1. The backlog, sorted (2026-12-06)

**44 ideas were open** before this retro (a parse of `IDEAS.md`'s status cells), and every home was checked against W24.

**Stale or doubtful homes:**
- **Eight ideas sit in `team-strength`'s build, and team-strength is parked:** I380, I381, I382, I384, I411, I419, I420, I459. The build hasn't run, so W24 is met on paper. But no rebuild is planned. **The CEO's call** (question 2): keep them there, now that VOE's sums are the missing parts (decision 0071's update), or move them to a batch.
- **Ten ideas sit in "next builds" that no plan schedules:** VOE's (I460, I484, I486, I487, I510a), team-efficiency's (I470), qb-talent's (I471) and line-play's (I510b, I520). **Proposed: a new batch, N17 "Revisions"** (added to `NIGHT_BATCHES.md` as proposed), with I590 from step 7.
- **N5 has run both parts**, leaving I42 and I418. I42 waits for 2026's data: **moved to N11** ("After 2026"). I418 waits for the CEO's data sign-off (question 3).
- **N3's rest** (I66, I103, I120, I139, I488) and **N10's rest** (I141, I410) are unrun parts of batches that ran once. Each needs a named second night, as N7b was. Proposed: N3b and N10b, run when a night has room.
- **I400** reads "fourth-down part tested in game-replay's build". Its forecast part stays with `play-caller` (N7b's closure). No change.

**Opened and closed since retro 7** (by row status; the parse finds about 90 closures):

| Origin | Graduated | Killed | Paid |
|---|---|---|---|
| Project | 28 | 49 | 36% |
| Retro | 2 | 3 | 40% |
| Dream | 4 | 4 | 50% |

Dreams are paying at least half as often as project ideas so far, so W25's floor holds on this early read. Retro 9 makes the call.

**Open hunches:**
- **H172, H173 and H174 have no verdict in their rows.** dline-run's exploration found all three failed (`dline-run/EXPLORATION.md`, lines 50-52), and the registry and the merge message count them closed. But no CEO close is written in the rows. **The CEO closes them** (question 1).
- **H179-H182** carry VOE's proposed verdicts (all failed), waiting for the CEO's close (question 1).
- **H171** has no number ("pretty confident"). It's scored apart.
- **H6, H18, H71 and H74** stay open. H71 and H74 (VOE's latent space; other experts as similarity) were not tested by VOE's build. **Proposed home:** VOE's next build in N17, or close them as "not planned". The CEO's call.

### 2. How the predictions scored ([`retro/explore/retro8_calibration.py`](retro/explore/retro8_calibration.py), output [`.txt`](retro/explore/retro8_calibration.txt))

**The CEO's first numbers: 19 hunches, 3 held (16%), average odds 51%, Brier 0.289.** The seven pending the CEO's close are scored as proposed (failed).

| | Bets | Held | Average odds | Brier |
|---|---|---|---|---|
| **All** | 19 | 3 (16%) | 51% | 0.289 |
| Claims | 10 | 3 | 63% | 0.391 |
| Methods | 9 | 0 | 38% | 0.176 |
| Additive | 10 | 2 | 52% | 0.271 |
| Conditional | 9 | 1 | 49% | 0.309 |
| **Claude's number on the same 19** | 19 | 3 | 37% | **0.127** |

- **The three that held:** H163 (leading teams call safer plays, 90%), H168 (where top-down and bottom-up disagree, top-down misses less, 40%) and H176 (adjust the front for the rusher, 40%).
- **The two misses at 90%:** H170 (named changes move the named unit) failed by its rule, 2 of 4 named changes clear. H165 (a coach's risk habit travels, 80%) failed too.
- **Methods: 0 of 9.** That's the lowest yet (running total: methods 12 of 39, 31%).
- **Running total over seven retros:** claims held 39 of 72 (54%).

**Claude's ideas: 34 closed rows give Claude's percentage before the test. 10 held (29%) at 40% average odds, Brier 0.223.** Claude is about 10 points too high on its own ideas, most in the 56%+ band: 2 of 5 held at 71% average.

**Sizes:** of the sixth look's ten VOE ideas, 7 landed inside their 80% ranges (70%; retro 6: 55%). The three outside were all **bigger** than the range: I449 +5.86, I454 +3.52, and I448 below it at −1.39. New-information ideas still under-reach at the top (W19).

**The process (W18; [`retro8_costs.py`](retro/explore/retro8_costs.py), output [`.txt`](retro/explore/retro8_costs.txt)):**
- Since retro 7, Claude's sessions used 1,274 messages, 8.5M fresh tokens in, 262M cached and 1.4M out.
- The largest folders were game-replay's build (141 messages), VOE's build (154), the review of the external runner's C2 (158) and player-opportunity's second round (88).
- The external runner's own work (Cline) isn't in Claude's transcripts. Only Claude's card-writing and reviews are counted.

**Results that changed on a re-run:**
- **H178:** held by its rule, then reclosed as failed the same day. I453 refit the smoothing on earlier seasons only and the gain fell from +1.19 to +0.05 points. F451 (VOE's build) agrees: the earlier-seasons fit gives the same shipped result within noise.
- **F510:** a 2021 shift in a DL starter's absence cost turned out to be participation's pressure flag (F522). Marked unclear (step 5).
- **N13's v3 tied v2**, so dline-run's F416 held on a second, independent build.

### 3. The ideas homed here, run

None. Every quick idea in the backlog needs a build's code or walks, so it goes to its batch (W7).

### 4. The patterns, updated

- **P2 (conditional claims fail): holds, 1 of 9.**
- **P27 (new): measuring against the group is the step that pays.** It held twice: VOE's defense carried only once defenders were measured against their position group (F443, +3.5 points), and draft capital fixed rookies (F533, +43%). Both replace a league average with the right comparison set. I590 tests it on every skill trait.
- **P28 (new): claims the free data can't observe fail, whatever their odds.** H179 and H181 (no covering defender), H182 and I485 (no blocker id, F507) all failed, at 60% to 70% from the CEO. When a hunch is recorded, its data wall should be named then (W26).
- **P29 (new): follow-up ideas born in a batch rarely pay.** N8, N8b, N9 and N13 paid 0 of 15 between them. The wins this round came from re-framing (VOE's credited jobs against the group), not from follow-ups.
- **P30 (new): any fitted transform hides look-ahead.** H178's smoothing and VOE's situation model both needed an earlier-seasons-only fit, and the first one changed a verdict (W27).
- **P17 (sizes):** new information still lands above the range (I449, I454).

### 5. Rehearsal

- **F510 marked unclear,** with F522's note. F522 already names F510.
- **F495 and F535** now point to each other. A stale join of qb-talent doesn't count on the passing board, but a fresh forecast for every rostered QB does (+1.09%).
- **The findings the next work leans on most were re-run independently:**
  - **VOE's defense** (F440, F443): the strategy chat's sixth look (+5.97% defense, I454) and the build (+6.14%) agree within 0.2 points.
  - **F10** (a lineman's pressure is his line's): confirmed again by F446.
  - **F416** (a front's run rating net of the rusher ties the raw one): confirmed by F520.
- **No other conflicts found** in F400-F536.

### 6. Dreaming

Eight dreams (W25), at least one through each lens. All are in `IDEAS.md` with odds and ranges:

| Dream | Lens | Claim | Odds | Home |
|---|---|---|---|---|
| I580 | (a) | A team unit measured against teams with the same archetype mix | 25% | D8 |
| I581 | (b) | The ball's destination is the DC's: the zone rate follows him | 45% | D8 |
| I582 | (c) | Next game's pressure from the rushers' job sum plus the DC's blitz rate | 35% | D8 |
| I583 | (d) | Keystone players: an absence costs the gap to the backup | 40% | D8 |
| I584 | (e) | F443 attacked: is group-relative only roster mix? | 25% it breaks | D8 |
| I585 | (f) | A crew's flag rate moves receivers' yards | 10% | `referee-crews` exploration |
| I586 | (g) | Deadline trades as cleaner movers (`load_trades`, unread) | 30% | D8 |
| I587 | (c) | VOE's sums beside Elo in game-replay's cone | 30% | `game-simulator` |

**D8,** retro 8's dream batch, is added to `NIGHT_BATCHES.md` (unrun).

### 7. New ideas and predictions

- **I590** (`retro 8`): every "over expected" trait measured against its role group (P27). 40%. Home: N17.
- **I591** (`retro 8`): VOE job values as player-opportunity's efficiency term (F36 with F440-F442). 35%. Home: player-opportunity's next round.
- **Predictions for open ideas** are the odds already in their rows, written before any test. None is changed here.
- **Open hunches:** Claude's numbers stand as written in their rows (H6, H18, H71, H74).

### 8. The findings table

- The three builds added their rows at their merges: F400-F407 (game-replay), F440-F455 (VOE) and F480-F498 (player-opportunity).
- The batches added F408-F412, F430-F433, F500-F514, F520-F523 and F530-F536.
- This retro adds only the rehearsal's notes (step 5).

### 9. How we're working

Proposed workflow changes, for the CEO to accept, edit or reject:
- **W26, the data-wall check:** when a hunch is recorded, Claude names whether free data can observe it, and if not, the stand-in to be tested (P28: H179, H181, H182 and I485).
- **W27, earlier-seasons fits by default:** every fitted transform (a smoothing, a situation model, an expectation) is fit on earlier seasons only, from the first exploration (P30, H178).
- **W28, a bar for follow-ups:** an idea born in a batch gets a home only if Claude's odds are 30%+ and it would change a shipped output. Otherwise it's closed "not planned" with its reason (P29: 0 of 15).
- **W29, a verdict sweep:** each retro lists every hunch row with no verdict, so a closure can't slip (H172-H174 this round).
### The CEO's answers (2026-12-06)

> "I approve all workflow proposals. Those seven hunches can be closed as proposed. Yes keep the team-strength ideas parked with the expert. H71 and h74 can go with n16. One more workflow proposal is that when we kickoff an exploration I would like for you to list the data features that is available to us before I give my hunches, this will help me think of what is possible. How many ideas are closed total and how many are open? How many new ideas did you just dream of?"

- **1, the seven hunches are closed as failed:** H172, H173 and H174 (dline-run's exploration; their rows now carry the test, the numbers and the verdict) and H179-H182 (VOE's build). Retro 8's scores above already counted them as failed, so nothing changes.
- **2, team-strength's ideas stay homed in its build** (I380, I381, I382, I384, I411, I419, I420, I459), parked with the expert. They run when team-strength is reopened.
- **4, H71 and H74 go to N17** ("Revisions", VOE's next build). The N17 row now lists them. N17 counts as accepted, since the CEO homed hunches in it.
- **5, W26-W29 are accepted** (written into `CLAUDE.md`).
- **W30 (the CEO's, accepted): the data menu before the hunches.** At a kickoff, after the usual way and the analogies, Claude lists the data features we have for the project: each source's tables and main columns, their years and level of detail, what's known before kickoff, and what free data can't see (W26's data wall). Then the CEO gives hunches. The menu is plain facts, not ideas, so it doesn't anchor the hunches (`CLAUDE.md`, "Starting a project", step 1).
- **How many ideas:** 331 on this branch. **257 are closed** (96 graduated, 161 killed, five of them "not planned") and **74 are open.** Retro 7 had 244 (61 open).
- **Dreams this retro: eight** (I580-I587), one or more through each lens, plus two retro ideas (I590, I591). The dreams so far: 8 at retro 4, 5 at retro 5, 2 at retro 6, 11 at retro 7 and 8 at retro 8, so 34 in total.
- **Still open:** N3b and N10b (second nights for N3's and N10's rest), I418's data sign-off, and the merge.

### The CEO's answers (2026-12-07)

> "What is the limitation of i418? Keep n3b and n10b as open for a future night to complete. Merge retro 8 into main. What can we work on next?"

- **I418's limitation is noise, not the data.** It was left in N5 for a "data sign-off", but none is needed: PFR's advanced defense stats (`pfr_week_def`, targets and yards allowed by the charted coverage defender, by player and week, 2018 on) are already in `DATA_SOURCES.md` and the gateway, and earlier looks used them (CONSISTENCY.md). The real limits: a charter's call on who was responsible, weekly totals rather than plays, 2018 on, and a weak trait (catch rate allowed repeats 0.24). **Moved to N17.**
- **P28 was stated too broadly.** Free data has no coverage defender *per play*, but PFR's charting gives one per target, summed by week. VOE's H179 test used the on-field stand-in instead. **I592** retests H179's claim with the charted numbers, in N17. H179 stays closed as the CEO closed it; I592 is Claude's idea.
- **N3b and N10b had already run** when the merge was checked: the build chat ran both overnight (2026-12-06/07, merged to main with the CEO's approval: N3's rest and N10's rest, `retro/batches/N3b.md` and `N10b.md`). So no rows were added; nothing is left for them. N10b also closed H6 (failed, by the CEO).
- **Renumbered at the merge.** Main had used the same numbers in the meantime (N15's I540-I541, N3b's I550-I553, and a batch N16 from N10b). So retro 8's dreams are **I580-I587** (written as I540-I547), its retro ideas **I590-I592** (I550-I552), and its "Revisions" batch is **N17** (written as N16; the CEO's "H71 and h74 can go with n16" means this batch). This page, `IDEAS.md`, `HUNCHES.md` and `NIGHT_BATCHES.md` use the new numbers.
- **The merge:** approved, and done on 2026-12-07. **After the merge, with the night batches N3b, N6, N10b and N15 that ran meanwhile, `IDEAS.md` holds 346 ideas: 276 closed (107 graduated, 169 killed) and 70 open.**

## Retro 7 (2026-12-01)

> The CEO, 2026-12-01: "Can we do another retro now, shouldn't it trigger after this morning's builds?"

**Why now:** it was overdue. Four builds have finished since retro 6: `qb-talent` (built 2026-11-29 to 30), `line-play`, `dline-play` and `player-opportunity` (all built overnight into 2026-12-01, merged that morning). W12's retro was due after the second. Four night batches ran too (N2, N12, N4, N7). Four explorations and briefs were written: line-play, player-opportunity, dline-play and `game-replay`. game-replay's are on the unmerged branch `pcf/game-script`, and its bets are scored here from that branch.

**Read:** hunches H135 to H165 (H158 to H165 on `pcf/game-script`); every idea opened or closed since retro 6 (I226 to I400); findings F165 to F391; the four builds' RESULTS, ODDS and spot-check files; and the four batch reports in `retro/batches/`.

**What we expected (W16):** a retro like retro 6. The CEO's conditional claims fail and the additive ones hold. Claude's side bets score about 0.18. W19's wider ranges lift size coverage toward 80%. Only what went against that is told in detail below.
- **Against the frame:** the CEO's two 75% bets both failed (H135, H158).
- **Against the frame:** Claude's 35-55% band came true 38%, not the 30% of the last three retros. W20's rejection ("stick with your gut") was right this round.

### 1. The backlog, sorted (2026-12-01)

**59 ideas are open on main**, plus I263-I265 on `pcf/game-script`. Each was checked against its home. Two homes had gone stale:
- **N7 ran (2026-12-01, morning) before H163-H165 were homed in it.** I262 sat in N7's row but wasn't run, and I265 (on the branch) was homed there too. **They move to N7b, "Coaches and calls, second night"**, a new row on `pcf/game-script` beside game-replay's build. It reads the coordinator table already on main (`wikipedia_staff`, F391), so it needs no new source. N7b goes first in the batch order (the CEO, 2026-12-01: "I think we should test them in the 9th batch N7. Pretty please."). The branch's duplicate coordinators row in `docs/DATA_SOURCES.md` is folded into main's `wikipedia_staff` row there.
- **`player-opportunity`'s build is done, and 11 ideas wait for its second round** (rest of season and next season, the brief's horizon call): I149, I152, I184, I203, I250, I258 and the build's I340-I342. I145 waits for the CEO's yes. **I343** was homed in "`qb-talent`'s next build", which isn't planned, so it joins the second round (that round reads qb-talent for the team's targets). The second round is a home, but it isn't scheduled yet (question 2).

**Opened and closed since retro 6:**
- **qb-talent's build:** I196, I197 and I224 killed, I198 killed as worded, I199 and I242 graduated in part, I221 graduated. I240-I247 opened.
- **line-play's build:** I300 graduated; I301 and I302 killed. I304 opened (the CEO, after the merge; homed in N8).
- **dline-play's build:** I260, I261 and I303 killed; I32 held in part.
- **player-opportunity's build:** I259 and I252 graduated. I138, I183 and I191 confirmed, flagged small. I5, I220, I253 and I257 killed. I51, I189, I213, I214 and I215 not confirmed for volume. I246 void (re-homed as I343). I340-I343 opened.
- **N2:** I183, I189 and I203 graduated; I186, I229 and I173's pooled slope killed. I250 opened.
- **N12:** I213 (runs) and I214 graduated, I215 graduated small; I212 and I228 killed. I255 and I256 opened.
- **N4:** I41 (flagged small), I54 and I247 graduated; I56, I68, I85, I148, I240 and I245 killed. I380-I384 opened (I383 closed "not planned": no free data).
- **N7:** I21 graduated (a finding), I93 in part; I71, I88 and I251 (as worded) killed. I385 and I400 opened.
- **Explorations:** the four explorations opened their own ideas, among them I257-I262 (and I263-I265 on the branch).
- **This retro:** nothing closed. Two dreams (I410, I411) and no other new idea (steps 6 and 7).

**Open hunches:**
- **H163-H165** (the CEO's, 90%, 60% and 80%) go to N7b.
- **H141** stays open for its game-plan part (the CEO, 2026-12-01). Part (5) held as a fact (F390). Whether it pays is I384's test, in `team-strength`.
- **H6** waits for N10, **H18** for the contract table's join, and **H71 and H74** for a VOE look.

### 2. How the predictions scored ([`retro/explore/retro7_calibration.py`](retro/explore/retro7_calibration.py), output [`.txt`](retro/explore/retro7_calibration.txt))

**What's scored:** every bet written before its test since retro 6 that now has a result:
- the four builds, qb-talent's spot-check, and the four batches with the CEO's asks;
- 25 of the CEO's hunches (H135, H137-H140, H142-H156, H158-H162; H141 is still open and H157 was closed untested);
- Claude's side bets in those hunch rows.

"Held in part" counts as held, as before. **New this round:** each CEO claim was tagged additive or conditional by its wording, and each size was tagged "new information" or "method". Both tags were written after the results (case against).

**The CEO's first numbers: 25 hunches, 11 held (44%), Brier 0.273.**

| | Bets | Held | Average odds | Brier |
|---|---|---|---|---|
| **Retro 7: all** | 25 | 11 (44%) | 54% | **0.273** |
| Football claims | 18 | 7 | 59% | 0.299 |
| Methods | 7 | 4 | 41% | 0.206 |
| **Additive** (A adds, A is X's) | 12 | **10 (83%)** | 56% | 0.231 |
| **Conditional** (A only under B, A within B) | 13 | **1 (8%)** | 52% | 0.312 |
| Retro 6, for comparison | 8 | 2 (25%) | 57% | 0.232 |

- **P2 again, at full strength.** Twelve of the 13 conditional claims failed: the bye rest, the weakest links (lines, run defense), within a line, ability inside undesigned targets, the scheme halves, blitz against non-blitz, blitz interactions, the 0.20 threshold, the fast pressures, momentum, and halftime adjustments. Only H146 held, in part. Over retros 6 and 7, conditional claims have held 1 of 19.
- **The additive claims held 10 of 12.** Lines that play together longer are better; designed targets repeat; team first; the top two rushers; sacks are the offense's as much as the defense's; the quarters share the day; coaches give up value on fourth downs. Your additive claims hold at about the rate of retro 5's best round.
- **Your methods held 4 of 7**, the best round for methods yet: H140 (the two sack parts), H145 (team first), H148 (the backcast, through the simpler share per snap) and H156 (time-to-throw bins). Each held in its plainest form.
- **By band:**
  - Under 50%: 10 bets, 4 held.
  - 50-70%: 13 bets, 7 held.
  - 75%: 2 bets, both failed (H135, H158).
- **By project:**
  - line-play: 2 of 4.
  - player-opportunity: 4 of 8.
  - dline-play: 3 of 8.
  - game-replay: 2 of 5.
- **Running total over six retros:** claims held 36 of 62 (58%); methods 12 of 30 (40%).

**Claude on the CEO's claims as worded (W6): 25 bets, average odds 47%, Brier 0.218.**
- **Head to head:** Claude was closer on 15 of 25 and the CEO on 10.
- **On the additive claims the two of us tie (both 0.231).** Claude's whole edge is the conditional claims (0.206 against 0.312): it bet them at 38% on average, and the CEO at 52%.
- **The CEO was closer on** H139, H144, H145, H146, H148, H149, H151, H154, H156 and H162. On H151 and H154 Claude was the more confident one, at 80% and 75%, and was wrong.

**Claude's side bets, ideas and build odds: 211 bets, 107 came true (51%) at average odds of 49%. Brier 0.177,** about retro 6's 0.180 (retro 5: 0.233; a coin: 0.250).

| Claude's stated odds | Bets | Came true | Average odds |
|---|---|---|---|
| 0 to 35% | 57 | 18% | 25% |
| 35 to 55% | 65 | **38%** | 42% |
| 55 to 75% | 58 | 72% | 61% |
| 75% and up | 31 | **97%** | 83% |

- **The middle band came close this time:** 38% at 42% stated (retros 4-6: 29-30%).
- **The top band is too timid:** 30 of 31 came true at 83% stated. The only miss was qb-talent's spread's slope.
- **By source:** qb-talent's build was the sharpest (Brier 0.142) and N2 the worst (0.282). N2's three graduates were each bet at 30-35%.
- **Low bets that came true:** 16 at 35% or under. Most were game-level signal underrated: line-play's run blocking next game (B6, B21), dline-play's sack part (B16), N2's graduates, and N7's coordinator bets (three of them).
- **Two confident bets (70%+) failed:** qb-talent's spread slope falling (70%), and N7's pass rate over expected losing its carry when the coach changes (75%).

**Sizes (W15, now with W19's shapes): 114 of 153 landed in Claude's 80% range (75%),** up from 55% at retro 6.

| Source | In the range |
|---|---|
| The explorations | 22 of 27 |
| qb-talent's build | 23 of 28 |
| qb-talent's spot-check | 9 of 12 |
| line-play's build | 15 of 21 |
| dline-play's build | **20 of 22** |
| player-opportunity's build | 12 of 18 |
| N2 | 2 of 4 |
| N12 | 1 of 4 |
| N4 | 8 of 11 |
| N7 | 2 of 6 |

- **W19 worked:** coverage went from 55% to 75%, near the 80% promised. The batches are still narrow (13 of 25), the builds close (79 of 101).
- **P17 holds again:**
  - New information missed 17 of 66 ranges. **13 landed above**, among them run blocking, the starter's part (I300), the offense's side of the sack, participation's snap forecast in player-opportunity, I41's shift and shotgun's coach drop.
  - Methods missed 14 of 47. **11 landed below**, among them H144's chances (−3.7%), the earned margin, the smoother (I257), k by role in player-opportunity, I148, I240, I88 and I93.

**The process (W18; [`retro7_costs.py`](retro/explore/retro7_costs.py), output [`.txt`](retro/explore/retro7_costs.txt)):** since retro 6's last commit (2026-11-28, 17:13 local), in millions of cached input tokens.

| Work | Messages | Cached input (M) | Output (M) |
|---|---|---|---|
| qb-talent's build | 258 | 59.8 | 0.32 |
| player-opportunity's build | 175 | 41.9 | 0.24 |
| line-play's build | 154 | 37.1 | 0.25 |
| N2 and N12 (one night, two batches) | 166 | 33.2 | 0.17 |
| dline-play's build | 155 | 31.5 | 0.20 |
| Merges (the main-merge worktree) | 162 | 30.7 | 0.11 |
| N4 and N7 (one night, two batches) | 142 | 29.6 | 0.18 |
| game-replay's exploration and brief | 113 | 27.7 | 0.18 |
| player-opportunity's exploration and brief | 94 | 21.8 | 0.15 |
| dline-play's exploration and brief | 74 | 15.5 | 0.13 |
| line-play's exploration and brief | 62 | 13.7 | 0.10 |
| The run-prior fade trial, after the merge | 38 | 10.2 | 0.04 |
| The main checkout | 46 | 9.7 | 0.03 |
| Retro 7 so far | 28 | 5.2 | 0.02 |
| The coordinator fill | 16 | 4.0 | 0.02 |
| **All** | 1,683 | **371.6** | 2.16 |

- **A build costs 30-60 million and an exploration 14-28 million.** A project runs 50-65 million end to end, below retro 6's 70-80 million. The explorations got cheaper.
- **Merges fell from 13% to 8%** of everything (30.7 million for about eight merges, from 32.5 million for six). W21 helped. Most of the rest is the logs' row-by-row conflicts (IDEAS, FINDINGS, HUNCHES, NIGHT_BATCHES).
- **A batch costs about 15 million**, down from N1's 20 million. Pairing two batches in a night halved the setup.
- **The fade trial cost 10 million** and changed nothing that ships (below).

**How often a result changed at a check:**

| Check | Count | Changed what ships? |
|---|---|---|
| The CEO's spot-checks | 5 | **2 of 5.** qb-talent's backup-start miss: real in 9 of 9 seasons, and v2 ships the offset and the averaged replacement level. I247 (N4): two bins of dropbacks seen replace four. line-play's F306, dline-play's F317 and player-opportunity's team volume held unchanged |
| The earlier-seasons check (W14, a reversal blocks) | 4 builds, 4 batches | **0 blocked.** Ties were reported: I247 on 2010-2015, qb-talent's rating, player-opportunity's stand-in seasons |
| Re-runs | 5 | **Two moved a number, none a verdict.** game-replay's third look wasn't deterministic (H161's coach tie), so the same-coach repeat moved to +0.070; the verdict held. F391's re-run with the filled coordinator table moved in its favour (shotgun now clears too). dline-play's re-run and line-play's formatted re-run repeated every result. The run-prior fade shipped after the merge, lost 1.15% next game, and was reverted (the CEO: "let's keep the prior full season, full weight") |

### 3. The ideas homed here, run

**None were homed in retro 7,** so there is no quick group this time. Every open idea's home is a build or a batch (step 1), and retro 6's two dreams are in N5 and N6, which haven't run.

### 4. The patterns, updated

| # | Pattern | New for it | New against it, or its limit |
|---|---|---|---|
| P1 | "This habit is real, and it belongs to X" | **How a team plays belongs to its play-callers.** Shotgun, no-huddle and fourth-down go rate follow the head coach (F385). A defense's faced tendencies follow its defensive coordinator, not the head coach (F391). The pass rush is mostly the offense's: 81% of sack rate's true spread (H153). A backup gets a narrower plan (F390) | **How well a team plays doesn't follow the coach** (efficiency's carry doesn't drop when he leaves, F385). So P1 sorts the habit's owner; it doesn't promise the habit pays (F387) |
| P2 | **"A matters only against B" fails** | **12 of 13 conditional claims failed** (step 2); 1 of 19 over retros 6 and 7. Claude's own conditional ideas failed too: the star out (I261), aggressiveness as a read of strength (I88), the propensity weighting (I93) | **The exception is again a bias in someone else's forecast:** after a change, the rating misses by a flat shift (I41, I54, I247). Each of those pays as one shift for the whole condition, not as an interaction |
| P4 | **Methods tie the simple version, or lose** | Plain shrinkage beat the smoother (F357); H144's chances lost to counts; trees lost in dline-play (B22); the fading prior lost (−1.15%); the backcast paid only through the simpler share per snap (H148) | **The CEO's methods held 4 of 7,** each in its plainest form. "Simple first" picked the winner every time |
| P5 | The gains are where history is stale or blind | After a change: I41, I54, I247 and qb-talent's backup offset, all flat shifts. The opponent's offense for the pass rush (H153) | |
| P13 | Bodies and usage hold | Participation's snap forecast carried player-opportunity's 11% (F342) | **H135 failed:** the bye's extra snaps aren't rest (the heaviest-used starters gained no more). P13 holds for usage, not for stamina |
| P14 | Real but small loses to the board's noise | **The batch graduates didn't carry into the composite.** Of the six N2 and N12 graduates player-opportunity tried, I252 carried and I183 carried on carries only; I189, I213, I214 and I215 didn't (F351, F356, F357). I191 adds nothing beside the per-snap rate (F355) | |
| P15 | League-wide rates plus who is present | A front is its average, not its top two or its weakest (H149's power mean picked p 2, the average beat the top two by 8.2%; H150 failed). A line is its average too (H137) | |
| P17 | New information overshoots its size; re-reading undershoots | **Tagged this round, and it held again:** 13 of 17 new-information misses above, 11 of 14 method misses below (step 2) | The tags were written after the results. W23 (step 9) writes them with the bet |

**What the patterns say to do:**
- **Claude's side:** a conditional claim gets Claude's low number and a twin test: does the condition add beyond the plain terms? An additive claim about who owns a habit (P1) is where the CEO's numbers have been right. On those, Claude's numbers should rise toward the CEO's rather than sit below them; on the additive claims we tied.
- **A batch graduate isn't a composite input until it's scored beside that composite** (P14; W22 in step 9).
- **Change rows want one flat shift**, not an interaction (P2's exception, P5). I411 (step 6) tries one table for all of them.

### 5. Rehearsal

**What was re-read:** F165 to F391 against each other, against game-replay's branch, and against this retro's step 2.

**No new re-run, by design.** Every build ran W14's earlier-seasons check. The two findings later work leans on most were re-run this round anyway: F391 with the filled coordinator table, and I247 at the CEO's spot-check.

| Finding | What later work says | Done |
|---|---|---|
| F386 (N7: a defense's faced tendency carries when the head coach stays) | F391: it's the defensive coordinator's. In one fit with both, the head coach adds nothing; 13 defenses that kept their DC under a new head coach carry it most | F386's row notes F391; the summary names the DC |
| F191 (N2: k by role beats k by position, next season's rates) | F357 (player-opportunity): a k per role doesn't beat a k per position on next game's share | A limit, not a conflict (different horizon); both rows note it |
| F195 and F198 (N12: the runs trend and the two taxes pay on their boards) | F356: neither adds to a team's targets or carries in player-opportunity | Both rows note F356; P14's new line |
| F163 (N1: starters play more off a bye) | H135 failed: it isn't rest. I220's off-bye correction ties | Supports F163 as a fact; its cause stays open (what H135's closing said wasn't tested) |
| F181 (qb-talent: pool two seasons, read the opponent) | F382: on backup starts the miss depends on how much we'd seen of him; two bins fix it | Supports; F181's summary now names F382's form |
| F190 (N2: the defense's faced rate within a season) | F352: holds on 2010-2017 and in both halves; F351: helps carries, not targets | Supports; in the Teams summary |

**The findings summary** (`FINDINGS.md`, "Use and ignore") hadn't read N4, N7 or player-opportunity's team rows. It now has a **Coaches and play-callers** level (F385, F387, F389, F391), and the Teams and QB rows have F351-F352, F356, F380-F382, F384, F388 and F390.

### 6. Dreaming

**What was read:** all the ideas (I1 to I400), the 391 findings and the 165 hunches. Two threads stood out since retro 6:
- **Who owns a habit.** The QB, the line, the head coach, the coordinator (P1).
- **A change shows up as a flat shift in the forecasts.** A new QB, a new head coach, a backup start (P5).

**Eleven dreams**, tagged `dream, retro 7` in IDEAS.md, each with its home (W17, W24). The first round wrote two (I410, I411). After the CEO's question, the second round wrote nine more (I412-I420), one or more through each of W25's seven lenses (step 9). Retro 7's new ideas are numbered from I410, since the builds have taken blocks of numbers (I300, I340, I380, I400).

**The first round:**

| # | The dream | From | Claude's odds | Home |
|---|---|---|---|---|
| I410 | **The ownership map:** for every consistent team measure in CONSISTENCY.md, the season-to-season carry split at once by who stayed (head coach, offensive and defensive coordinator, QB, the line's five, the top two receivers), with the coordinator table and rosters. The output is one owner per measure, or "nobody's" (the opponents' or the league's) | F385, F391, H153, P1 | 55% that 3 or more measures have a clear owner other than the head coach. 30% that an owner-change flag (shrink the measure's prior to the league when its owner leaves) pays on 1 or more boards, about +0.3% (80% −0.2% to +1.0%) | N10 (real but unpaid), which already scores every saved measure |
| I411 | **One shift table for every change:** a single walk-forward table of shifts by kind of change (QB, head coach, coordinator, the line's starters, a top receiver out) and games since it, with the kinds pooled toward each other, in place of a shift fit for each kind alone | I41, I54, I247, F381, F382, P2's exception | 40% it ties or beats the separate shifts on their own rows while covering more kinds of change; on every row about +0.3% (80% −0.2% to +0.8%) | `team-strength`'s build, with I41, I54 and I247 |

**The second round** (2026-12-01, under W25; the full rows are in IDEAS.md):

| # | The dream | Lens | Claude's odds | Home |
|---|---|---|---|---|
| I412 | **The bye trims the rotation for the rest of the season.** H135 showed the bye's extra snaps aren't rest, so they may be the coach settling the plan: backups stay lower after it, not only in the game back | (b) a failed bet flipped (F163, H135, I220) | 30% backups' rest-of-season share is over-forecast by 1+ point after a bye; +0.2% (80% −0.2% to +0.6%) | player-opportunity's second round |
| I413 | **A receiver owns his target share; the play-caller, not the QB, moves it.** P1's owner question asked of players | (a) a pattern taken to players (P1) | 55% the share carries through a QB change; 35% a play-caller change hurts it more; 25% the shrink pays, +0.3% (80% −0.2% to +0.9%) | player-opportunity's second round |
| I414 | **The referee crew owns a game's penalties.** The officials table (2015 on, known two days ahead) has never been read | (g) a free source we haven't read | 75% a crew's rate repeats (r 0.3+); 20% it pays on plays or the total, +0.1% (80% −0.1% to +0.4%) | `game-simulator`'s build |
| I415 | **Prime-time slots as the league's own preseason forecast.** The schedule is set in spring by people who want the best games at night | (f) a long shot | 15% it's clear beside Elo's preseason; +0.2% (80% −0.1% to +0.6%) | N5 |
| I416 | **A receiver measured on separation** (Next Gen Stats), the nearest outcome of a route, as a prior that travels to a new team | (a) the nearest-outcome bet (I99) taken to receivers | 50% it carries across a move better than yards a target; 25% it pays, +0.3% (80% −0.2% to +1.0%) | N8 |
| I417 | **Rule changes as known breaks** in every long walk (2015, 2018, 2021, 2023, 2024), beside I226's trend | (d) an analogy from econometrics: a known regime change gets a break, not a trend | 35% at least one break is clear; +0.2% (80% −0.1% to +0.8%) | N6, with I226 |
| I418 | **A secondary is its average** of the backs who play, as a front and a line are | (a) P15 taken to coverage | 25% it's clear on the receiving board (coverage stats are noisy); +0.2% (80% −0.2% to +0.6%) | N5, beside I227 |
| I419 | **A head coach's efficiency arrives in his second season.** F385 read only the first season after a change | (e) a settled finding attacked (F385) | 20% the second-season carry is clearly above stayers' (a tenure condition, so P2 is against it); +0.1% (80% −0.2% to +0.5%) | `team-strength`'s build |
| I420 | **A roster's aging as one flat team shift**: aging's curve summed over the starters, by snaps | (c) two levels joined (aging's players, the team's preseason) | 35% it's clear beside Elo's preseason; +0.3% (80% −0.1% to +1.0%) | `team-strength`'s build |

**What we expect from the eleven:** about 3 pay (80% 1 to 5). That's a little under the 4-in-10 rate so far, since more dreams means some weaker ones. W25's check is that dreams pay at least half the project-born rate, about 2 in 10.

**How the dreams have done** (tested so far): **4 of 10 paid**, up from 3 of 9. I189 (k from the role, retro 5's dream) graduated in N2 at +2.6%, its largest gain, though it didn't carry into player-opportunity (F357). I226 and I227 wait in N6 and N5. Four in ten is about the rate of ideas born in projects. (Corrected 2026-12-01, after the CEO's question: the first version of this line missed I189.)

### 7. New ideas and predictions

**New ideas:** the eleven dreams (I410-I420; nine of them from the second round under W25). No other new idea came out of this retro.

**Predictions moved by this retro** (every other open idea's and hunch's prediction stands as last written):

| Bet | Was | Now | Why |
|---|---|---|---|
| H165, Claude's number for the claim as worded (the risk tilt follows a head coach or coordinator) | 45% | **50%** | F385: fourth-down go rate lost its carry when the head coach left (a drop of 0.40), so aggressiveness has an owner |
| H165, the same head coach alone | 55% | **65%** | The same |
| I262, blitz pressure follows the coordinator | 35% | **45%** | F391: a defense's faced tendencies follow its DC. Blitz calls repeat 0.49 (F387) |
| I385, a new DC resets the faced pass rate | 35% | 35% (unchanged) | F391 grew with the fill. But I385 is a forecast, and P14 says real carries rarely pay (F387 didn't) |

H165's and I262's rows are on `pcf/game-script`, where they move to N7b; the new numbers are written there.

### 8. The findings table

**No new row:** this retro tested nothing. **Six rows got rehearsal notes** (step 5), and the summary gained the coaches level and the change rows.

### 9. How we're working

**How retro 6's accepted changes went:**

| Change | How it went |
|---|---|
| W19, size ranges shaped by kind | **Worked:** coverage 55% → 75% |
| W20 (rejected), shade the middle band | **The rejection was right this round:** the band came true 38% at 42% |
| W21, merges batched | **Partly:** 13% → 8% of tokens. Merges still re-read the big logs |
| The earlier-seasons block (reversals only) | Ran in every build and batch. Nothing reversed, so nothing was blocked |
| Conditional bets kept (the CEO, 2026-11-28) | Kept, and 12 of 13 failed. Every failure closed a path: the weakest-link family, blitz against non-blitz, momentum, halftime adjustments. They're on record as dead ends |

**Proposed now** (the CEO accepts, edits or rejects):

| # | Change | Why |
|---|---|---|
| W22 | **Accepted 2026-12-01.** **A batch graduate is scored beside the composite it's homed in, in the batch.** Before a graduate is sent to a build, the batch scores it beside that build's current shipped forecast (or the yardstick's), not only beside its own board. One that ties goes to the build as "flagged: ties downstream" | Of the six N2 and N12 graduates sent to player-opportunity, one carried, and one carried on carries only. Each costs a build test and a log row; scoring in the batch costs a few minutes (P14) |
| W23 | **Rejected 2026-12-01.** **Each size bet is tagged "new information" or "method" when it's written.** W19 already shapes the range by kind; the tag makes the shape checkable | P17 has held twice, both times on tags written after the result. A tag written first lets retro 8 test it properly |
| W24 | **Accepted 2026-12-01.** **A home must be a build or batch that hasn't run.** When an idea or hunch is homed, its home's status is checked; a home that has run gets a second night (like N7b) | H163-H165 were homed in N7 after N7 ran; I262 sat in N7's row unrun |
| W25 | **Accepted 2026-12-01** (the CEO: "Yes I would approve to appropriately change the process to increase the number of ideas that come out of each retro (dream)"). **At least 8 dreams a retro, with no cap,** at least one through each of seven lenses: (a) a paying pattern at a new level, (b) a failed bet flipped, (c) two levels joined additively, (d) an analogy from another field, (e) a settled finding attacked, (f) a long shot under 20%, (g) a free source we haven't read. A dream with no unrun home goes to that retro's dream batch `D<N>`. **The check:** the floor stays while dreams pay at least half the project-born rate; retro 9 says whether it holds (`CLAUDE.md`, the retro's step 6) | The counts had shrunk 8, 5, 2, 2 by habit, while dreams paid 4 of 10, about the project-born rate. The lenses keep the extra dreams from all being the same kind. Claude's odds that the floor survives retro 9's check: 60% |

**Questions for the CEO:**
1. **Your conditional claims held 1 of 13, and your additive ones 10 of 12.** You keep writing both (your call, retro 6). Should Claude pair each conditional claim with its plain "what adds" twin, recorded as Claude's idea, so a failed condition still tests whether the plain part pays? Or keep them as worded?
2. **When does player-opportunity's second round run** (11 ideas: rest of season and next season)? (a) The next free night after game-replay's build; (b) after `team-strength`'s build, which also reads team volume; (c) split into a night batch now and a build later.
3. **N7b** (H163-H165, I262, I265): tonight after game-replay's build if the night has room, or a night of its own?
4. **W22, W23 and W24:** accept, edit or reject each.
5. **How are we working together?** This was four builds and four batches in three days. Is the pace right? Is there anything in the reports or questions you'd like shorter, longer or different?

### The CEO's answers (2026-12-01)

> "1; yes. 2a. 3a, 4; w22 and w24 agreed, w23 is rejected. 5; yes the pace is right! 7; why only two ideas from the dream session? How many total ideas do you have?"

- **1, conditional claims get a plain twin.** The CEO keeps the claim as worded, and Claude writes its plain twin as Claude's idea, with odds and the same home (`CLAUDE.md`, "Football claims first"). The one open conditional hunch, H164 (safer calls when leading win more), gets its twin now: **I266** (safer calls win more than expected, whatever the score), in N7b, on `pcf/game-script`. H163 (risk by the score) and H165 (who owns the habit) aren't conditional.
- **2a:** player-opportunity's second round runs **the next free night after game-replay's build** (`NIGHT_BATCHES.md`).
- **3a:** **N7b runs tonight after game-replay's build if the night has room**; if not, it goes first the next night, ahead of the second round.
- **4:** **W22 and W24 are accepted** (W22 in `NIGHT_BATCHES.md`, "How a batch runs"; W24 in `CLAUDE.md`, the retro's step 1). **W23 is rejected:** sizes keep W19's shapes, and later retros tag them after the results as this one did.
- **5:** the pace stays.
- **7, why only two dreams?** No rule caps them. Claude followed retro 6's count, and the counts had been shrinking: 8 at retro 4, 5 at retro 5, 2 at retro 6, 2 at retro 7. The record doesn't support shrinking them: dreams paid 4 of 10, about the project-born rate. **How many ideas:** 244 on main (61 open, 75 graduated, 108 killed), plus I263-I266 on `pcf/game-script`. 17 of them are dreams.
- **The CEO's follow-up (2026-12-01):** "Yes I would approve to appropriately change the process to increase the number of ideas that come out of each retro (dream)." **W25 is accepted** (step 9): at least 8 dreams a retro, through seven lenses. Retro 7's second round wrote nine more dreams (I412-I420, step 6), so retro 7 has eleven. No dream batch was needed: each fit an unrun build or batch.
- **The merge:** not yet answered.

### The case against this retro

- **The additive and conditional tags were written by Claude after the results.** P2's "1 of 13" rests on that sorting. H146 (closest role, efficiency decides the rest) and H143 could arguably go either way. Flipping both still leaves conditional claims at 2 of 13 or fewer.
- **qb-talent's 36 build bets were coded from RESULTS.md's list of exceptions,** not bet by bet, and the size counts (23 of 28, 9 of 12) were taken as reported.
- **game-replay's five hunches are scored from an unmerged branch.** Its build tonight could still change a reading, though all five were closed by the CEO.
- **The explorations' non-hunch bets** (noise ceilings, the backlog ideas checked in explorations) weren't scored, only the side bets in the hunch rows. So the explorations count is smaller than it should be.
- **The top band's 97% is mostly the builds' near-certain bets** (rung 1 beats the league, 97%; the copies, 90-97%). It says little about Claude's judgment.
- **The second round's nine dreams were written in one sitting,** after the CEO's question. Three of them (I413, I416, I418) take patterns the first round already leaned on (P1, P15, nearest outcomes) to new levels. `team-strength`'s build and N5 now carry more ideas than before. The lenses forced variety, but a forced lens can also produce a weak dream: I415 and I419 are low on purpose.
- **The costs charge by folder.** The post-merge fade trial ran in a build worktree and is counted apart. Retro 6's own messages before its last commit are left out here.

---

## Retro 6 (2026-11-28)

> The CEO, 2026-11-28: "Retro 6 now please."

**Why now:** two builds have finished since retro 5, `environment` (built 2026-11-27 to 28, merged) and `aging` (built 2026-11-27 to 28, merged 9d136c3), so W12's retro is due. Night batch N1 (participation v2) ran too. `qb-talent`'s exploration (five looks) and brief sit on `pcf/qb-talent`, not merged. Its build has the CEO's go for tonight. Its bets are scored here from the branch.

**Read:** hunches H123 to H136, every idea closed or opened since retro 5 (I187 to I225), findings F137 to F164, both builds' RESULTS and SPOT_CHECK files, N1's batch file, and qb-talent's EXPLORATION and BRIEF (on its branch).

**The steps,** in the charter's order: 1. sort the backlog; 2. score the predictions and measure the process (W18); 3. run the ideas homed here; 4. update the patterns; 5. rehearsal; 6. dreaming; 7. new ideas and predictions; 8. the findings table; 9. how we're working.

**What we expected (W16):** a retro like retro 5. The CEO's claims hold about 70% and Claude's middle band runs high. The ideas homed here are a coin flip at best. Only what went against that is told in detail below.
- **Against the frame:** the CEO's claims held 2 of 8, the worst round so far. Every failure was a conditional claim (step 4, P2).
- **Against the frame:** Claude's 80% size ranges covered 55%.

### 1. The backlog, sorted (2026-11-28)

**Every open idea already had a home** (W17, kept by both builds and N1): 57 are open on main after this retro, each in a build or a night batch (`NIGHT_BATCHES.md`). On `pcf/qb-talent`, I196 to I199 are homed in its build, and I221 and I224 graduated into its brief.

**Opened and closed since retro 5:**
- **Environment's build:** I194 graduated and I195 killed. I210 graduated (the market's move toward the wind). I211 to I215 opened, with homes in N11 and N12.
- **Aging's build:** I157 killed, I158 held in part, I188 built into `pcf.validation`, I200 killed. I201 to I205 opened, with homes in `career-snaps`, N2 and N8.
- **N1:** I138, I51 and I191 graduated (I191 flagged small); I11, I15 and I16 killed. I220 opened (home: `player-opportunity`'s build).
- **This retro:** I190 and I147 killed (step 3).

**Nothing was closed as "not planned" this round:** every home is a build or batch on the plan.

**Open hunches:**
- **H135** (the CEO's bye-week read, 75%) is tested in `player-opportunity`'s build, with I220.
- **H136** (separate runs and passes for QBs, 60%, on `pcf/qb-talent`) is re-tested in qb-talent's build on 2006 onward.
- **H6** waits for N10 (I141).
- **H18** waits for the contract table's join.
- **H71 and H74** belong to a VOE look.

### 2. How the predictions scored ([`retro/explore/retro6_calibration.py`](retro/explore/retro6_calibration.py), output [`.txt`](retro/explore/retro6_calibration.txt))

**What's scored:** every bet written before its test since retro 5 that now has a result, including:
- environment's exploration, build and spot-check;
- aging's build and spot-check;
- N1;
- retro 5's group A;
- qb-talent's exploration and fifth look (from its branch).

"Held in part" counts as held, as before. **H136's 60% was given after the fifth look's tie,** so it's scored apart when the build settles it.

**The CEO's first numbers: 8 hunches (H123 to H130), 2 held.**

| | Bets | Held | Average odds | Brier |
|---|---|---|---|---|
| **Retro 6: all** | 8 | 2 (25%) | 57% | **0.232** |
| Football claims | 7 | 2 | 59% | 0.236 |
| Methods | 1 | 0 | 45% | 0.203 |
| Retro 5, for comparison | 9 | 7 (78%) | 49% | 0.262 |

- **The two that held were both additive claims:** H123 (the conditions add up) and H129 (a QB's impact is high but doesn't forecast).
- **The six that failed were all conditional claims,** five of them environment's:
  - H124, roles under rain and wind;
  - H125, pace moves with the weather;
  - H126, home field is conditional;
  - H127, where the largest effects are;
  - H128, a weather matchup of roles and schemes;
  - H130, qb-talent's conditional model.
- **Step 4 reads this as P2.**
- **By band:**
  - Under 50%: 3 bets, none held.
  - 50-70%: 4 bets, 1 held.
  - 75% and up: 1 bet, held.
- **Running total over five retros:** claims held 29 of 44 (66%); methods 8 of 23 (35%).

**Claude on the CEO's claims as worded (W6): 8 bets, average odds 45%, Brier 0.121.**
- **Head to head:** Claude was closer on 7 of 8; the CEO was closer on H127.
- Claude's low numbers on the conditional claims (10-20%) carried it.
- This reverses retro 5, where the CEO was closer bet by bet.

**Claude's side bets, ideas and build odds: 82 bets, 35 came true (43%) at average odds of 47%. Brier 0.180,** the best of the four retros scored this way (retro 3: 0.260, retro 4: 0.220, retro 5: 0.233; a coin: 0.250).

| Claude's stated odds | Bets | Came true | Average odds |
|---|---|---|---|
| 0 to 35% | 24 | 12% | 24% |
| 35 to 55% | 23 | **30%** | 41% |
| 55 to 75% | 26 | 65% | 62% |
| 75% and up | 9 | 89% | 80% |

- **The 35-55% band came true 30% for the third retro running** (retro 4: 29%, retro 5: 30%). It's the one band that misses the same way every time.
- **The low band swung back:** 41% came true at retro 5, 12% now. That swing is why I190 failed (step 3).
- **By source:**
  - The environment build was the sharpest (Brier 0.122).
  - qb-talent's first exploration was the worst (0.270): 3 of 14 came true at 46%. Its methods failed where Claude gave them even odds.
- **Three confident bets (70%+) failed:**
  - aging's fix bringing the bias within 5% at 8+ of 11 positions (70%);
  - sacks and depth both being the QB's and mattering (75%);
  - qb-talent's rating D winning on 2+ (70%).

**Sizes (W15, its first round): 36 of 65 landed in Claude's 80% range (55%).**

| Source | In the range |
|---|---|
| Environment's exploration | 6 of 8 |
| Environment's build | 11 of 18 |
| Environment's spot-check | 3 of 4 |
| Aging's build | **3 of 9** |
| Aging's spot-check | 0 of 1 |
| N1 | 1 of 3 |
| qb-talent's exploration | 3 of 7 |
| qb-talent's fifth look | 9 of 15 |

- **The misses run both ways, about evenly:** 14 above the range, 12 below and 3 that can't be placed. So the middles are fine and the ranges are too narrow. Claude's "80%" ranges behave like 50% ranges.
- **Above the range:** mostly new information or plain measurement.
  - the weather taxes on pass rate over expected, yards a play and the yardstick;
  - still playing and seasons left;
  - N1's report-status recalibration;
  - the opponent in qb-talent's rating;
  - a QB's runs a game repeating at 0.93.
- **Below the range:** mostly methods on the same data.
  - the weather matchup (H128) and the stars' input;
  - the screened, ability and clean-pressured QB rates;
  - pooling seasons.
- **This is P4 again, in sizes:** a method that re-reads the same plays falls short of its middle, and a new column overshoots its range (P17, step 4).

**The process (W18; [`retro6_costs.py`](retro/explore/retro6_costs.py), output [`.txt`](retro/explore/retro6_costs.txt)):**

**The charging is fixed.** Each message is now charged to the folder it ran in, not to its session's branch. A worktree that held a second build is split by the branch name at the time.

Since retro 5 (2026-11-27 on), in tokens:

| Work | Messages | Cached input (millions) | Output (millions) |
|---|---|---|---|
| Aging's build | 220 | 48.5 | 0.25 |
| Environment's build | 166 | 40.2 | 0.21 |
| qb-talent's exploration (five looks) and brief | 155 | 33.9 | **0.28** |
| Merges (the main-merge worktree) | 175 | 32.5 | 0.09 |
| Aging's exploration and brief | 150 | 33.4 | 0.20 |
| Environment's exploration | 98 | 23.4 | 0.16 |
| N1 (a night batch) | 104 | 20.2 | 0.09 |
| Retro 6 so far | 23 | 7.0 | 0.03 |
| **All** | 1,157 | 250.8 | 1.38 |

- **A project costs about 70-80 million cached tokens from exploration to build.** That's about 0.4 to 0.5 million output. The build is a bit more than half of it.
- **Merges cost 13% of everything since retro 5** (32.5 million), about two thirds of a build. Each one re-reads the big tables (IDEAS, FINDINGS, NIGHT_BATCHES) to settle conflicts, and six merges ran on main in two days.
- **A night batch costs about half a build** (N1: 20 million).
- **Not done yet: costs per idea.** The builds don't yet log each idea's start and end time, so an idea's tokens can't be split from its build's.

**How often a result changed at a check:**

| Check | Count | Changed what ships? |
|---|---|---|
| The CEO's spot-checks | 2 | **1 of 2.** Aging's snaps left: the cause was the partial season (A held, B failed, C in part), and snaps left is now scaled at every position (the CEO's word). Environment's wind bet: 8 of 9 bets held, ships unchanged |
| The earlier-seasons check (W14, its first round) | 2 builds | **0 of 2**, though it flagged 5 shipped cells. Environment: dropbacks fell to 0 on 2008-2015 (shipped, flagged). Aging: QB and TE touch tied on 2010-2015; RB and TE snap tied on 2015 |
| Re-runs | 3 bugs | Environment's empty copies list and the wind bet's read were caught in unlogged runs, before any number was scored. **qb-talent's `design()` row order changed one written reading:** abilities beside EPA went from −18% to −1.4% on the rerun (every other number unchanged). The verdict didn't change |

### 3. The ideas homed here, run (2026-11-28, discovery only; [`retro6_i147_i190.py`](retro/explore/retro6_i147_i190.py), output [`.txt`](retro/explore/retro6_i147_i190.txt))

| Idea | Result | Claude's odds |
|---|---|---|
| **I190,** our odds recalibrated by our own record | **Killed.** A map from four bands of stated odds to each band's past hit rate (retros 3-5: Claude 260 bets, the CEO 43; smoothed toward the stated odds with the weight of 5 bets) loses to the written odds for both authors. Claude: Brier 0.174 written, 0.188 recalibrated (90% of the difference 0.000 to 0.027). The CEO: 0.232 against 0.249. The map lifted Claude's low band to 34%, and this round it came true 12%. The bands swing from retro to retro, so a map fit on the past doesn't carry | 45% it beats Claude's odds: **failed**. 40% the CEO's: **failed** |
| **I147,** seasons won as a vault-risk test | **Killed as worded.** The vault stays closed, so the earlier-seasons check stood in for it, on aging's 54 cells with both windows (W13's per-season gains). 51 gained on 2016-2024 and 9 reversed earlier. Seasons won can't tell them apart: 45 of 51 won 8 or 9 of 9 (AUC 0.52, 90% 0.33 to 0.70). **A reading after the run, not pre-registered:** on the touch kind alone, whose earlier window is 6 seasons, not one, AUC 0.85 (0.62 to 1.00) on 4 reversals. That's too few to graduate. W14 found every reversal directly, so the count adds nothing as a gate. F165 | 35% it separates clearly: **failed**. 55% for F62: unscored (F62's per-season gains weren't saved) |

- **Both failed, as the frame expected.** Neither leaves a tool to build.
- **I190's lesson is for step 9:** the one band that misses the same way three times running (35-55%) is worth a rule. A map over all bands isn't.

### 4. The patterns, updated

| # | Pattern | New for it | New against it, or its limit |
|---|---|---|---|
| P2 | **"A matters only against B" fails** | **Six of the CEO's conditional claims failed this round:** H124, H125, H126, H127, H128 and H130. Also the cold mix (I195), the weather's scheme gap (F158), travel beside Elo (I192, retro 5) and qb-talent's conditional rates. H123 held as worded: the conditions **add up**, each on its own. A conditional *bias* in the market's close is real (F150, the wind) | The market is the exception: the close under-prices wind and rain (F150, F152). That's a gap in someone else's forecast, not a team's or player's interaction |
| P4 | **Methods tie the simple version, or lose** | qb-talent's fifth look: pooling seasons, clean and pressured rates and capped EPA all tied or lost for next season. Aging: trees (F145) and the stars input (F144) tied. Sizes: methods fell below their ranges (step 2) | **The rating paid, through new information:** qb-talent's play-by-play rating gains +2.7% next game, most of it from the opponent, and still beats the simpler pooled-rate-plus-opponent version by +0.7%. P4 still reads "new information beats a clever re-read of the same information" |
| P5 | The gains are where history is stale or blind | The weather (F153: the play mix pays the tax beyond the previous-8 means and the lines); report status for the chance he plays (F160); the opponent for a QB's next game | |
| P13 | Bodies and usage hold | Aging: years in the league is the clock (F140), still playing is usage then years then mileage (F141), and mileage is durability (F143) | H135 (a bye's rest) is the next body claim; N1 found the miss is real (F163) |
| P14 | Real but small loses to the board's noise | F144 (stars keep their usage, doesn't pay), F163 (the bye miss: the flag doesn't pay), F164 (game script adds nothing to snap share), F148 (aging's share adds nothing beside participation) | |
| P15 | League-wide rates plus who is present | Home field isn't conditional on team (H126). Weather's effects are league-wide straight lines (F155) | |
| **P17 (new)** | **New information overshoots its size; re-reading undershoots** | Step 2: of 26 placed size misses, the 14 above were mostly new columns (weather, survival, report status, the opponent) and the 12 below mostly methods on the same data | A hypothesis from one round of W15. Retro 7 checks whether the split holds when the bets are tagged before their results |

**What the patterns say to do:**
- A conditional claim should be bet low and tested as "does it add beyond the plain terms" (P2). Additive claims about bodies, usage and new information are where the CEO's claims hold.
- A size for new information should reach well above its middle; a method's should reach below zero (P17, step 9's W19).

### 5. Rehearsal

**What was re-read:** F137 to F164 (the two builds and N1), against each other, qb-talent's branch and this retro's step 3.

**No re-run this time, by design.** W14's earlier-seasons check already re-scored both builds' shipped rungs out of time, inside the builds. A rehearsal re-run would repeat it. The new out-of-time read is I147's (step 3).

| Finding | What later work says | Done |
|---|---|---|
| F133 (retro 5: a Questionable listing pays through the chance he sits) | F160: participation's `active` is too sure on every listed status, and a recalibration by status fixes it (+2.8% of log loss). It's the mechanism F133 guessed | Supports; no change |
| F159 (a walk trained on every season since 2000 over-forecasts runs) | The same trap can sit in any long walk with a league trend: qb-talent's 2006+ re-test, pace, participation. Nobody has checked | I226 (step 6) |
| F163 (starters play more off a bye) and I56 (teams run more after a bye; its build form failed) | The bye is about **who** plays, not the team's play mix (P15) | H135 and I220 test it in `player-opportunity` |
| F148 (aging's share adds nothing beside participation, next game) | I203 puts aging's share into stabilization's next-season ridge, a different horizon. F148 is next game, where participation has the season's snaps | I203's odds lowered (step 7) |
| F145 (trees lose on career stage) and I103 and I117 (trees win on play-grain boards) | Trees pay with many rows and lose on season-grain samples of a few thousand | A limit, noted on F145's row; no change |
| F119 (sacks per dropback and depth are the QB's) | qb-talent's fifth look: splitting clean and pressured plays lost (−4.9% next season), and "sacks and depth both his and matter" (Claude, 75%) failed. That's the forecast, not the trait | Supports F119 as a trait; no change |

### 6. Dreaming

**What was read:** all 225 ideas, the 164 findings and the 136 hunches (qb-talent's on its branch). Two threads stood out since retro 5:
- the opponent carried qb-talent's in-season rating;
- the league's drift trips walks trained on every season.

Two dreams, tagged `dream, retro 6` in IDEAS.md, each with its home (W17):

| # | The dream | From | Claude's odds | Home |
|---|---|---|---|---|
| I226 | **The league's drift, in every long walk:** the signed miss by season for every walk that trains on all earlier seasons (pace, participation, the crude forecaster, Elo's margin), and a season trend or a recent-seasons window where it drifts | F159, I213, the CEO's 2006+ re-test | 50% another expert's signed miss trends clearly by season; if so, about +0.3% of that board's squared error from a trend term (80% −0.1% to +1.5%) | N6 (harness and ranges) |
| I227 | **The opponent in every next-game player forecast:** a receiver's or a back's next game beside the defense's shrunk allowed rate (yards a target, a carry), as qb-talent's rating did for QBs | qb-talent's rating (+2.7% next game, mostly the opponent), P5 | 40% it is clear on 1+ of the receiving and rushing boards beside opportunity-quality; about +0.3% (80% −0.1% to +1.5%) | N5 (team ratings), which builds the defense's rates |

**How the dreams have done** (tested so far):
- **Paid (3 of 9):** I146 (as a discovery), I152's form (stabilization's trend) and I191 (graduated, flagged small, in N1).
- **Failed, small or unclear:** I151 (small), I153 (failed), I148 (unclear), I187 (failed), and now I147 and I190 (both failed).
- A third paid, near the project-born rate (42%), on a tiny count.

### 7. New ideas and predictions

**New ideas:** the two dreams (I226, I227). No other new idea came out of this retro's tests.

**Predictions moved by this retro** (every other open idea's and hunch's prediction stands as last written):

| Bet | Was | Now | Why |
|---|---|---|---|
| I203, aging's share in stabilization's ridge | 40% | **30%** | F148: aging's share added nothing beside participation; stabilization's ridge already has the player's last two seasons |
| I213, a level that follows the league | 65% | **70%** | F159: the over-forecast of runs grows to 0.73 a team-game since 2022; I226 generalizes it |
| H18, schemes predict whom teams pay (Claude's number) | 30% | **25%** | P2 and P15: team-level conditional claims keep failing |

### 8. The findings table

One new row:
- **F165 (I147):** seasons won doesn't tell which inputs will reverse on other seasons. The earlier-seasons check itself is what finds a reversal.

I190's result is about our odds, not football, so it stays in IDEAS.md and here.

### 9. How we're working

**How retro 5's accepted changes went:**

| Change | How it went |
|---|---|
| W13, per-season gains saved | Worked for aging (I147 ran on it); environment saved its rungs' seasons won |
| W14, the earlier-seasons check | Worked: it ran in both builds and flagged 5 shipped inputs, but changed nothing that ships. It's cheap, and its flags are what I147 hoped to add |
| W15, sizes as a middle and an 80% range | **Kept, but too narrow:** 55% coverage. The middles are fine; the widths aren't |
| W16, the expectation frame | Worked: both builds' reports led with it, and the spot-checks went straight to what broke it (aging's snaps-left bias) |
| W17, no standing backlog | Worked: 57 open, all homed; nothing fell through |
| W18, measure the process | Started: costs by folder, and the change count above. Per-idea costs still need the builds' timestamps |

**Proposed now** (the CEO accepts, edits or rejects):

| # | Change | Why |
|---|---|---|
| W19 | **Accepted 2026-11-28.** **Wider size ranges, shaped by kind.** A method on the same data gets a range whose low end goes below zero (it can lose). A new column of information gets a high end of at least twice its middle. Claude checks each range against "would I be surprised 1 time in 5?" | 55% coverage, misses even on both sides (step 2), split the way P17 says |
| W20 | **Rejected 2026-11-28** ("too meta, stick with your gut"). **Claude's "about even" bets are shaded down.** A bet Claude would write at 35-55% is written 10 points lower, unless Claude writes why this one is different | The band came true 29-30% three retros running, at 41-44% stated. I190 showed a map over every band doesn't carry, but this one band never swung |
| W21 | **Accepted 2026-11-28.** **Merges are batched.** The build chat merges main into a branch once, just before its own merge, not after every other merge. The strategy chat doesn't merge main into a branch it isn't building | Merges were 13% of all tokens since retro 5, about two thirds of a build |

**Questions for the CEO:**
1. The conditional claims failed 6 of 6 this round, and your additive claims held. Do you want to keep betting on conditional claims (they're your pushes, and a failure closes a path), or move your bets toward "what adds"?
2. Should builds log each idea's start and end time, so retro 7 can cost each idea (W18's last part)? It costs a line per idea in each build's report.
3. W14's earlier-seasons check flagged dropbacks (it falls to 0 on 2008-2015) but dropbacks shipped. Should a flag on earlier seasons block shipping, or only be reported, as now?

### The CEO's answers (2026-11-28)

> "I reject w20 because it is too "meta," stick with your gut. I approve w19 and w21. Yes met retro main. Yes merge qb-talent into main. I think conditional bets are very helpful, even if we find failures I think this ideology is not flawed. No we can not log idea costs, not necessary. We should probably block the shipment and figure out how to resolve the issue unless I give the go ahead."

- **W19 and W21** are in `CLAUDE.md` (the odds paragraph; Git). **W20 is rejected:** Claude's odds stay its own gut call, and retro 7 scores the 35-55% band as usual.
- **Conditional bets stay.** The CEO keeps writing them. Step 4's advice is narrowed to Claude's side: Claude's own number on a conditional claim stays low, as P2 says, and the test asks whether the condition adds beyond the plain terms. A failure closes a path.
- **No per-idea costs.** W18's cost part is now per project and exploration, charged by folder (`CLAUDE.md`, the retro's step 2).
- **An earlier-seasons flag blocks shipping** unless the CEO gives the go (`CLAUDE.md`, W14). *Claude's call:* a flag is a shipped rung that clears the test seasons but reverses, or falls to a tie, on the earlier seasons. Two rungs already shipped with flags: environment's dropbacks tax (0 on 2008-2015) and aging's QB and TE touch share (ties on 2010-2015). They wait for the CEO's word.
- **Merges:** retro 6 and `pcf/qb-talent` into `main`.

**The CEO's second answers (2026-11-28):** "1; push to main. 2; b. 3; the blocker should only cover reversals, not ties."

- **Push:** `main` pushed to GitHub with the CEO's yes.
- **The block covers reversals only** (`CLAUDE.md`, W14). *Claude's call:* a reversal is an earlier-seasons interval that sits below zero, the mirror of rule k's tie (an interval that includes zero). A tie is reported, not blocked.
- **Both flagged rungs go back for a fix (b).** Under the reversals-only rule neither is blocked (dropbacks' −0.01% and aging's +0.26% and +0.07% are ties), so both stay shipped while the fix runs: I228 (dropbacks, night batch N12) and I229 (QB and TE touch share, night batch N2).
- **They stay shipped until the fixes run** (the CEO, 2026-11-28: "Keep both shipped until the fixes run(a)").

### The case against this retro

- **The CEO's round was one project's claims.** Five of the six failures are environment's, written in one sitting about one expert. P2's "6 of 6" is closer to two independent tests than six.
- **qb-talent's bets are scored from an unmerged branch.** If its build changes a verdict (H136's re-test on 2006+), those scores move.
- **The size misses were placed above or below by hand,** from each bet's label; three couldn't be placed. P17 rests on that sorting, which was done after the results were known.
- **I147's touch-only reading was chosen after the run.** It is reported as a reading, and it isn't the reason I147 closed.
- **The costs charge the strategy chat by folder.** Work done in the main checkout (5,517 messages over the whole project) can't be split by project; since retro 5 almost all of it ran in project folders, so the table above is clean, but the all-time table isn't.
- **W20 is a rule fit on three retros of one band.** Retro 7 scores it: if the shaded bets come true more often than their new odds, it goes.

---

## Retro 5 (2026-11-26, closed 2026-11-27)

> The CEO, 2026-11-26: "Please start the next retro"

**Why now:** three builds have finished since retro 4: `vacated-opportunity` (built 2026-11-25 to 26), `skill-over-expected` (built 2026-11-25) and `stabilization` (built 2026-11-26). By W12 the retro was due at the second of them. `aging`'s exploration ran too (branch `pcf/aging`, not merged); explorations don't trigger a retro, but its hunches are scored here, provisionally.

**Read:** hunches H113 to H122, every idea closed or opened since retro 4 (I143 to I186), findings F94 to F129, the three builds' RESULTS, PREREG and SPOT_CHECK files, and aging's EXPLORATION.

**The steps,** in the charter's order: 1. sort the backlog; 2. score the predictions; 3. run the quick groups; 4. update the patterns; 5. rehearsal; 6. dreaming; 7. new ideas and predictions; 8. the findings table; 9. how we're working.

### 1. The backlog, sorted (2026-11-26)

**Since retro 4:** 65 were open after retro 4's dream run. The three builds opened 21 (numbered I154 to I186, with gaps) and closed 23, leaving 63. W9 held for every build: each row left Open in the same commit as its result.

**Closed by Claude at the sort** (no test needed):

| Idea | Closed as | Why, in one line |
|---|---|---|
| I69, the noise floor in every yardstick table | **Graduated** | Done in the code: `score_input` returns the copies' largest gain beside every gain, and every board result prints it |
| I96, the diffusion model as a play simulator | Killed | It waits for a simulator nobody has kicked off, and diffusion lost both times it was tried (H85; stabilization's third method) |
| I104, a kept share that changes by season | Killed | Its form failed in stabilization's build (F126); the season-varying share is the same question from the other side |

I153 (historical analogs) was tested on `pcf/aging` and added nothing beyond the player's levels. It closes when aging merges.

**The sort: 61 open** (after step 3's closures and steps 6 and 7's new rows), by what they need:

| Group | Ideas | Cost | Where it runs |
|---|---|---|---|
| **A. Retro-sized, data in hand** | I187 (ranges on biased rows), I192 (travel beside Elo), I193 (a moving lead back's split) | Under an hour each | Retro 6's step 3, or now if the CEO wants |
| **P. Participation's next build** | I11, I15, I16, I51, I138, I191 (6) | A session | participation's next version. I138 has new evidence (I4, below) |
| **S. Stabilization's next version** | I183 (the opponent-adjusted faced rate), I186 (the trend for teams), I189 (k by role) (3); with I185's per-position k to ship-test | A session | stabilization's next build |
| **O. Player opportunity** | I5 (rookies, its original form), I149, I152 (its original form), I153 (closes at aging's merge), I184 (5) | Inside the build | `player-opportunity`'s build |
| **E. Player value on lower-noise outcomes** | I77, I78, I81, I82, I92, I99, I111 (7) | A session each; I111 on the CEO's hold | context and VOE's next looks |
| **B. Misses after a change** | I41, I54, I56, I68 (4) | A session each | team-efficiency, pace, crude-forecaster |
| **T. Teams** | I31, I32, I42, I115, I127, I148 (6) | In a build | team-efficiency's and Elo's next builds |
| **AV. Availability** | I120, I139 (2) | A session | availability and td-expert |
| **H. Coaches and schemes** | I21, I71, I88, I93 (4) | One session | schemes-v2's next look |
| **J. Tooling** | I45, I62, I64, I66, I72, I188 (6) | When a build touches the harness | the build that needs it |
| **C. Ranges** | I1, I52, I85 (3) | One session | `pcf.validation`, then each expert |
| **D2. Inside built experts** | I103, I117, I119 (3) | Quick each, inside the build (retro 4) | opportunity-quality's and td-expert's next builds |
| **K. After the season** | I6, I8, I173 (3) | Quick | the first retro after 2026 ends |
| **N. Night builds and the CEO's yes** | I141 (H6 runs inside it), I145 (a yardstick change) (2) | A night build | when the CEO sets one up |
| **L. Waiting** | I110 (the CEO's hold), I147 (needs every build to save per-season gains: W13), I150 (the betting cousin), I190 (scored at retro 6) (4) | | their dependency |

**What the sort says:**
- **The backlog held steady (63 to 61):** builds now close about as many ideas as they open, because every build runs the backlog (the CEO, 2026-11-26).
- **No retro-sized group was left over from the builds** except the CEO's routed four (I4, I9, I10, I86) and two from stabilization (I183, I185). Step 3 ran five of the six, plus H5 and I144.
- **Two builds would clear a fifth of the rest:** participation's next version (P, 6, plus I187's ranges) and player-opportunity (O, 5).

**Open hunches:**
- **H5** was rated retro-sized at retro 4 and never run. It ran in step 3: proposed failed, for the CEO to close.
- **H6** waits for I141's night build.
- **H18** needs a session (the contract table's join).
- **H71 and H74** have no test yet. skill-over-expected's build didn't touch them; they belong to a VOE look.
- **Aging's H115 to H122** sit on `pcf/aging` with proposed verdicts, still waiting for the CEO.

### 2. How the predictions scored ([`retro/explore/retro5_calibration.py`](retro/explore/retro5_calibration.py), output [`.txt`](retro/explore/retro5_calibration.txt))

**What's scored:** every bet written before its test since retro 4 that now has a result: the three builds' briefs, PREREGs and spot-checks, the stabilization exploration, and aging's exploration. "Held in part" counts as held, as before. Bets the tests never answered are left out (listed in the script). **Aging's hunches are provisional:** they're scored on the proposed verdicts, which the CEO hasn't closed. H117's told-apart half and H119's real half pass their written rules but are proposed failed (both are the pull-back). The proposed verdict is scored, and a sensitivity line scores the written rules instead.

**The CEO's first number: 9 hunches (H113, H114, and aging's H115 to H122 less H119, which has no CEO odds), 7 held.**

| | Bets | Held | Average odds | Brier | Pays (any held-out gain) |
|---|---|---|---|---|---|
| **Retro 5: all** (aging provisional) | 9 | 7 (78%) | 49% | **0.262** | 7 |
| Football claims | 6 | 5 | 56% | 0.243 | 5 |
| Methods | 3 | 2 | 35% | 0.301 | 2 (H114, H118, both as plain mileage or a pull, not the method's twist) |
| Retro 4, for comparison | 20 | 11 (55%) | 51% | 0.230 | 5 |

- **The CEO was too cautious this round.** The four bets at 25-30% held 3 of 4 (H113, H114, H115); the high ones (H121 95%, H122 80%) held. The 45-50% bets split.
- **This reverses retro 4,** where the 30% bets held 1 of 6. Two rounds in a row the CEO's low band is the one off, in opposite directions. Nine bets is too few to call that a habit.
- **Claims held 5 of 6. The one failure is H117** (two ways to decline), which was the pull-back.
- **Running total over four retros:** claims held 27 of 37 (73%); methods 8 of 22 (36%).

**Claude, on the CEO's claim as worded (W6): 10 bets, 7 held, average odds 50%, Brier 0.233** (0.293 if H117's and H119's written rules are scored instead).
- Claims 0.196, methods 0.318. Claude bet against H118 (25%) and H115 (25%), and both held by their rules. Both held as plain mileage, which is what Claude expected to fail.
- **Head to head on the 9 with both numbers: the CEO closer on 5, Claude on 2, level 2.** Brier: the CEO 0.262, Claude 0.254. This is the first retro where the CEO was closer bet by bet.

**Claude's side bets, ideas and build odds: 119 bets, 59 came true (50%) at average odds of 53%. Brier 0.233,** about level with retro 4's 0.220, still better than a coin (0.250).

| Claude's stated odds | Bets | Came true |
|---|---|---|
| 0 to 35% | 22 | 41% |
| 35 to 55% | 30 | **30%** |
| 55 to 75% | 45 | 56% |
| 75% and up | 22 | 73% |

- **The 35-55% band is too high again** (retro 4: 29% at 44%; now 30% at 43%). When Claude says "about even", the bet comes true less than a third of the time.
- **The low band is too low:** 41% came true at 23%.
- **By source:** the vacated build and spot-check were sharp (Brier 0.202 and 0.123). The skills spot-check was the worst (0.382): 3 of 9 came true at 59%. The CEO's spot-check found the new-team gain was scheme, and Claude's odds had bet against that.
- **Nine confident bets (70%+) failed.** Among them: I55's first game back (90%), I163's nests below 1 (75%), I79 (no RB efficiency measure makes "use", 75%), "it's scheme" (75%, the skills spot-check), and age against no age for usage at 4 of 4 (80%).
- **Size bets: 2 of 8 came true, at average odds of 61%.** W11 (Claude's own rule, retro 4: a size bet starts at 35%) **wasn't kept.** The size bets written since averaged 61%, higher than before the rule. Two were bets on a size band that the result overshot: I170 (+3 to 6%, actual 13%) and I171 (5-15%, actual larger). Claude's rule didn't change Claude's numbers, so step 9 proposes a different form (W15).

### 3. The quick groups, run (2026-11-26, discovery only; scripts in `retro/explore/retro5_*.py`)

The CEO routed I4, I9, I10 and I86 here ("We can leave quick ideas missed by a build to be tested by the retro"). I185 and I144 were retro-sized by their own rows, and H5 by retro 4's design. Every bet below was written in its script's header before the run. I183 needs a faced-rate forecast built on stabilization's opponent code, so it goes to stabilization's next version (group S), under W7. I147 waits for W13.

| Idea | Result | Odds, scored |
|---|---|---|
| **I4,** Questionable players produce less ([`retro5_i4_questionable.py`](retro/explore/retro5_i4_questionable.py)) | **The flag pays a little, and not through playing hurt.** On the yardstick (next game, 2019-2024), beside participation, the Questionable flag adds +0.06% on receiving (0.02 to 0.11) and +0.14% on rushing (0.02 to 0.27), beating all 19 copies. Over all Questionable rows the forecast runs high (−1.8 and −2.2 yards). Those who play *beat* it: +3.5 and +6.7 yards, against +0.5 and +1.5 for players not listed. The gain is the chance he sits, which participation under-reads (I138). Killed as worded; F133 | 30% it counts beside participation: **came true**; size 0.05-0.2%: **came true**. 55% over-forecast when he plays: **failed** |
| **I9,** movers' first games ([`retro5_i9_i10_participation.py`](retro/explore/retro5_i9_i10_participation.py)) | **Real, doesn't pay.** Participation still over-forecasts a mover's first 4 games by 1.1 points of share (0.6 to 1.5). His new group's unclaimed share, as a walk-forward correction, loses 0.3% on those games; a constant shift ties. Killed; F132 | 50% the miss is still below 0: **came true**. 40% (vacated's PREREG) the unclaimed share pays: **failed** |
| **I10,** no depth-chart slot (same script) | **Real, doesn't pay.** No-slot rows are over-forecast by 3.1 points of share (2.1 to 4.3), in all 9 seasons. A walk-forward shift ties overall and loses on those rows: 2016's −11.5 over-shifts the later seasons. Killed; F132 | 40% still over-forecast by 1+ point: **came true**. 20% a shift pays: **failed** |
| **I86,** the backfield split is the coach's ([`retro5_i86_backfield.py`](retro/explore/retro5_i86_backfield.py)) | **It's the lead back's.** The lead back's share of his team's RB carries repeats when he stays (r 0.28 same coach, 0.30 new coach). It doesn't repeat when he changes under the same coach (0.04), and it doesn't travel with a moving coach (21 moves, r 0.00). Killed; F130 | 35% (retro 3) that it's the coach's: **failed**. 35% that it travels with him: **failed** |
| **H5,** strength is conditional (the CEO's; [`retro5_h5_conditional.py`](retro/explore/retro5_h5_conditional.py)) | **Proposed failed.** Beside Elo, no team's gap repeats between a season's halves: home −0.02, the opponent's offense (top or bottom third) +0.01, the opponent's pass lean +0.02, leading or trailing at the half −0.06. No team-by-condition term adds (−0.19% to −0.01%). Even a team's own home edge doesn't repeat: only the league's does, and Elo has it. F131 | The CEO's 30% (a large effect): **failed**; the CEO's 50% (nothing worth keeping): **came true**. Claude's 10%: failed (as bet). Claude's 75% (only home holds): **came true** |
| **I185,** a k per position ([`retro5_i185_position_k.py`](retro/explore/retro5_i185_position_k.py)) | **Pays where positions differ.** Clearly better than the pooled k for 4 of 20 rates: yards a route +0.9%, aDOT +0.9%, targets a coverage snap +0.9%, aDOT allowed +0.5%. Worse for 2 (missed tackles −0.3%, QB hits −0.02%). 11 rates have one position and can't differ. Graduated to stabilization's next version (it ships only after a test there with copies); F134 | 30% clear for 2+: **came true**; size 0.5-2%: **came true** for 3 of 4 |
| **I144,** the self-model ([`retro5_i144_self_model.py`](retro/explore/retro5_i144_self_model.py)) | **Loses to Claude's written odds.** A logistic on the tags every bet carries, fit on retros 3-4's 165 bets: Brier 0.251 on retro 5's 129 Claude bets against the written odds' 0.233. On the CEO's 9 first numbers it was *better* (0.226 against 0.262): the CEO's odds were too low this round, and the tags just said "hunches hold about 60%". Killed. The good part became I190 | 35% it beats Claude's odds: **failed**. 50% it beats both on pays: **failed** |

**What it means:**
- **Three of the five football ideas are real and don't pay** (I4's playing-hurt reading, I9, I10). They join P14.
- **Two of them point at participation** (I138 for the sitting chance; I187 for ranges where the middle can't move).
- **I86 and H5 close two old team-level claims.** Neither a coach's backfield habit nor a team's conditional strength repeats. That is P15 (step 4).
- **Step 3's 17 bets: 8 came true** (Claude's: 7 of 15).

**Closed:** I4, I9, I10, I86, I144 killed; I185 graduated. With step 1's three (I69, I96, I104): **9 closed.**

### 4. The patterns, updated

| # | Pattern | New for it | New against it, or its limit |
|---|---|---|---|
| P4 | **Methods tie the simple version, or lose** | Stabilization: the diffusion model lost to a ridge on its own inputs; the ridge cleared the pull for 3 of 20; layered credibility (I181) and a game-noise factor (I154, I182) killed. Aging: roles, hidden states and analogs add nothing beyond a linear model on his levels (H116, I153); risk weighting adds nothing over plain mileage (H118). Skills: per-group k ties (I172) | **What paid was simple and new:** the trend (F124, one more column), the second pull (one slope), a k per position where positions differ (F134). Also I180's exact ratio, a correction from data we had. P4 still reads "a simple thing with new information beats a clever thing with the same information" |
| P13 | **Bodies and usage hold; front-office decisions don't** | Aging: age and mileage forecast usage and the chance he's still playing (H115, H118, H121, H122). Mileage reads as durability, not wear | No new team-decision hunch was tested this round |
| P14 | **Real but small loses to the board's noise** | I9 (−1.1 points, a correction loses), I10 (−3.1 points, a shift ties), I4 (a real gap among those who played), I143 (COVID rates differ a little), I164 (a sudden absence transfers 0.018 more) | **A limit worth testing:** a real bias that a mean shift can't fix may still fix a range. I187 tests that |
| **P15 (new)** | **League-wide rates plus who is present; team and coach extras don't repeat** | F101 (teams and coaches have no own transfer rates), F131 (no team-specific conditional strength, home included), F130 (the backfield split follows the lead back, not the coach), F23 and H78 (a mover's share comes from who is left), F115 (a mover's team-owned trait: a harder pull; the new team's rate adds only for linemen) | **Not linemen and edge pressure:** the new team's rate adds there (F115), and a lineman's numbers are his line's (F114). P15 says a team's *habit* doesn't carry; the *players* around him do |
| **P16 (new)** | **Usage moves and repeats; efficiency regresses** | Stabilization: usage rates are real within weeks (k 4 to 69 attempts) and drift in season; efficiency rates take seasons (k 136 to 255) and stay static (F120, F125, F126). Aging: age explains 1-6% of usage's true change and about none of efficiency's (H122). Rookies' usage doesn't rise in season (I5's form) | The oldest pattern in a new form: P9 (volume carries player forecasts). P16 says why: usage is the coach's choice and it lasts; efficiency is mostly the play's luck |

**What the patterns say to do:**
- The CEO's next football bets should keep to bodies and usage (P13, P16).
- Team- or coach-level "habit" claims should be bet low unless a lineman or edge rusher is involved (P15).
- A method is worth a test when it adds a column of new information, not when it re-reads the same one (P4).

### 5. Rehearsal ([`retro5_rehearsal_stabilization.py`](retro/explore/retro5_rehearsal_stabilization.py), outputs `retro5_rehearsal_stabilization.txt` and `_test_seasons.txt`)

**What was re-read:** F94 to F129 (the three builds), against this retro's step 3 and aging's exploration.

**What was re-run:** the findings that later work leans on most are F121 (M1, the base of every pulled rate), F122 (the second pull) and F124 (the trend, which ships as rung 4 and was chosen on the test seasons). Stabilization's walk starts at targets 2007, fit only on earlier pairs at every step. So its forecasts for **targets 2010-2017 already existed and had never been looked at.** Eight rates have play-by-play from 2006. Scored here for the first time, with the same 8 on 2018-2024 for a like-for-like comparison:

| Rung, clear of the one below (8 rates) | 2010-2017 (never scored) | 2018-2024 (the test seasons) | Claude's odds, written before the run |
|---|---|---|---|
| M1 against the raw rate (F121) | 7 | 8 | 85% for 8 of 8: **failed** |
| M1 against the position's average (F121) | 5 | 7 | 80% for 6+: **failed** |
| The second pull against M1 (F122) | 2 (and 2 worse) | 4 | 55% for 3+: **failed** |
| The trend against the ridge (F124) | 3 (none worse; 6 of 8 lean positive) | 5 | 55% for 4+: **failed**; 30% for 6+: failed |

- **Nothing is contradicted:** every rung points the same way out of time, so no finding is marked unclear.
- **Everything reaches about two rates fewer.** That is the size of the test seasons' lean, and it's what the vault would show too.
- **The trend's QB pressure gains don't hold out of time:** hit-or-sack +3.5% and sack rate +3.6% on 2018-2024, −0.8% and −0.1% on 2010-2017. Its gains on aDOT, catch over expected and scramble rate hold.
- F121, F122 and F124 carry these numbers now.
- **Claude's four odds all failed,** each by about one rate: the odds read the 20-rate headlines, not these 8 rates.

**What later work says about the others:**

| Finding | What later work says | Done |
|---|---|---|
| F23 and F2, a back's share is his backfield's | I86: the team-level split follows the lead back, not the coach (F130) | F23 notes it |
| F111 and I172, one k per trait | I185: a k per position pays for receiving and coverage rates, where positions differ (F134). I172 tied for the pass-rush traits | Not a conflict: F134 names the limit |
| F120 and F125, usage moves and efficiency doesn't | Aging (unmerged): age explains usage's change and not efficiency's (H122) | Supports; aging's rows come at its merge |
| F124, the trend | Aging's comeback (H119) is the pull-back. The trend is the opposite read (where he's heading), and it holds out of time on 3 of 8 rates | Notes above |
| F57, a mover's new slot | I9: participation, which reads it, still over-forecasts movers' first games by 1.1 points, and no shift fixes it (F132) | No change |

### 6. Dreaming

**What was read:** all 193 ideas, the 129 findings and the 122 hunches (aging's on its branch). Four threads stood out since retro 4:
- the misses that are real but can't be corrected (P14);
- "told apart" results that turned out to be the pull-back (H117, H119);
- simple columns of new information pay (the trend, a k per position);
- our own odds, which miss in the same bands retro after retro.

Five dreams, tagged `dream, retro 5` in IDEAS.md with their odds:

| # | The dream | From | Claude's odds |
|---|---|---|---|
| I187 | **Misses that don't shift should widen:** where a forecast is biased but a correction loses (no slot, a mover's first games, Questionable), widen the range there instead of moving the middle | I9, I10, I4, F93 | 60% coverage is under 75% on 2+ of the 3 kinds; 35% the widening pays on the range score |
| I188 | **The pull-back null as a standard check:** every "kinds of player" or "comeback" claim scored beyond what his own pulled level and last two seasons forecast, as one `pcf.validation` function beside the copies | H117, H119 | 50% another past held "kinds" result falls under its rule; 70% it's cheap enough to be standard |
| I189 | **k from the role, not the position** | I185, P11 | 30% better for 2+ of the 9 rates that span positions |
| I190 | **Our odds, recalibrated by our own record:** each author's written odds mapped through how often that band came true, fit on retros 1-5, scored at retro 6 | Five retros of step 2; I144's side result | 45% beats Claude's written odds; 40% the CEO's |
| I191 | **Usage momentum within a season:** a player's snap-share trend over his last 6 games, beside participation's rest-of-season forecast | F124, F125, aging's durability | 30% it counts on a rest-of-season board |

**Where they go:** I187 is retro-sized (saved walks). I188 is tooling for the next exploration that labels kinds. I189 goes to stabilization's next version and I191 to participation's. I190 is scored at retro 6.

**How the origins have done** (closed ideas that had a test):

| Origin | Through retro 4 | Since retro 4 | All | Graduated | Paid as a forecast since retro 4 |
|---|---|---|---|---|---|
| Retro-born | 12 tested, 8 graduated | 7 (I49, I79 held; I143, I55, I76, I86, I144 failed) | 19 | **10 (53%)** | 1 (I49) |
| Project-born | 64, 28 graduated | 26 (I14, I136, I155, I156, I164, I165, I170, I171, I172, I185 held) | 90 | **38 (42%)** | 8 (I14, I156, I165, I170, I171, I180, I185, and I4's small flag) |
| Dream-born | 2 (I146 graduated, I151 killed) | 0 closed | 2 | 1 | see below |

- **Retro-born ideas still graduate more often** (53% against 42%), but the gap narrowed: 2 of 7 graduated since retro 4. The retro-born ideas built in the builds this round were mostly bets against (I55, I143) that failed.
- **The dreams' first real payoff is I152, the role drift.** Its form in stabilization (where a rate was heading) cleared 16 of 20 rates and ships as rung 4, the largest gain any retro 4 idea made. Its row stays open for its original form (the role table).
- **The other retro 4 dreams:** I146 paid as a discovery; I151 was real and small; I148 is unclear; I153 failed (on aging's branch). I147, I149 and I150 are untested.
- **Of the six dreams tested, two paid** (I146, I152's form). That matches the project-born rate on a tiny count.

### 7. New ideas and predictions

**Two new ideas, as Claude's,** tagged `retro 5` in IDEAS.md:

| # | Idea | The bet | Claude's odds |
|---|---|---|---|
| I192 | **Bodies, not teams: travel and body clock beside Elo** (P13 and H5): league-wide terms for time zones crossed, a western team's early kickoff in the east, and short rest after travel | Elo's saved margins, walk-forward slopes, the share of squared error removed | **30%** clear; 0.1-0.3% |
| I193 | **Does a lead back carry his split?** (from I86) | A moving lead back's new split on his old team's split and the new team's last split | **35%** his old split adds (about 40 moves) |

**Predictions moved by this retro** (every other open idea's and hunch's prediction stands as last written in IDEAS.md and HUNCHES.md):

| Bet | Was | Now | Why |
|---|---|---|---|
| I138, recalibrate participation's chance he plays on Questionable rows | (none) | **55%** | I4: the forecast runs high on Questionable rows, and those who play beat it: the sitting chance is under-read |
| I186, the trend for teams | 35% | **30%** | The rehearsal: the trend reaches two rates fewer out of time |
| I152, role drift in its original form (the role table) | 40% | **45%** | Its stabilization form paid; it holds out of time on 3 of 8 rates |
| I5, rookies (its original form, fantasy points) | medium | **35%** | Rookies' usage rates don't rise in season (its stabilization form). The under-projection would have to come from efficiency, which regresses (P16) |
| H18, schemes predict whom teams pay (Claude's number) | 35% | **30%** | P15: team habits don't carry |
| H71, a latent space of the 22 (Claude's number) | 20% | **15%** | P4: roles, hidden states and analogs added nothing in aging; the diffusion model lost in stabilization |

### 8. The findings table

Five new rows (F130 to F134), and the rehearsal's numbers on F121, F122, F124 and F23:
- **F130 (I86):** a team's backfield split belongs to the lead back, not the head coach.
- **F131 (H5):** beyond Elo's league-wide home edge, team strength isn't conditional.
- **F132 (I9, I10):** participation over-forecasts no-slot rows (−3.1 points) and movers' first games (−1.1), and neither bias pays as a correction.
- **F133 (I4):** a Questionable listing adds a little beside participation, through the chance he sits.
- **F134 (I185):** a k per position beats the pooled one where positions differ.

"Use and ignore" now lists these under running backs, teams, availability and movers, and any player's rate.

### 9. How we're working

**How retro 4's accepted changes went:**

| Change | How it went |
|---|---|
| W10, rehearsal and dreaming inside the retro | Worked. One dream (I152) became the biggest shipped gain of the round, and the rehearsal found the earlier seasons the walk had already made |
| W12, retros after two finished builds | Worked; this one came after three builds, which finished within two days of each other |
| W11, Claude's size bets start at 35% | **Not kept.** Size bets averaged 61% and came true 2 of 8 |
| "Every build runs the backlog" (the CEO, 2026-11-26) | Worked. Builds closed as many ideas as they opened, and each build listed what it didn't run |

**Proposed now** (the CEO accepts, edits or rejects; all three accepted 2026-11-27, "I approve w13-w15", and written into `CLAUDE.md`):

| # | Change | Why |
|---|---|---|
| W13 | **Accepted 2026-11-27.** **Every build saves each tested input's gain per season**, beside the pooled gain (a small table in its outputs) | I147 (seasons won as a vault-risk test) can't run without it, and retro 4's F62 reversal is the case for it. It costs a few lines per build |
| W14 | **Accepted 2026-11-27.** **The earlier-seasons check:** where a build's walk already forecasts seasons before its test window, the shipped rungs are scored there too, before shipping, and reported beside the test seasons | The rehearsal found 2010-2017 forecasts that had been made and never read, and they showed the test seasons' lean (two rates fewer). It's a second vault that costs nothing, and the 2025 vault stays closed |
| W15 | **Accepted 2026-11-27.** **Claude writes a size as a middle and an 80% range** ("about +1%, 80% between +0.3% and +2%"), scored by how often the result lands in the range, instead of a probability on a narrow band. It replaces W11 | W11 asked Claude to lower its own numbers and it didn't happen. A range is scored by coverage, which is the same test our forecasts already pass |

**Questions for the CEO:**
1. How have the last two days of builds felt from your side? Is anything slower or noisier than it should be?
2. This retro ran every quick idea itself, and the backlog held at 61. Do you want retro 6 to aim to shrink it, by closing more ideas that wait on projects not yet planned?
3. Is there a pattern in how we work that you'd like the retro to measure next time (for example, how long each build takes, or how often your spot-check changes a verdict)?

### Waiting on the CEO (asked 2026-11-26)

1. **H5:** close it as failed (F131)?
2. **Aging's H115 to H122** (on `pcf/aging`, asked 2026-11-25): close them as proposed? H117 and H119 pass their written rules but are proposed failed, since both are the pull-back.
3. **W13, W14 and W15:** accept, edit or reject?
4. **Group A** (I187, I192, I193): run them now, or leave them for retro 6?
5. The three questions above, on how we're working.

**The CEO's answers (2026-11-27):** "Did we accidentally not test h115-h122 or do you just need my approval to close them, if so then yes you may close h115-h122. Yes you can close h5. I approve w13-w15."

- **H5** closed as failed (HUNCHES.md). **Aging's H115 to H122** closed as proposed, on `pcf/aging` (they were tested in aging's exploration and only waited for the CEO's close). So step 2's aging scores are now final, not provisional: the 0.293 in the case against no longer applies.
- **W13, W14 and W15** are in `CLAUDE.md` (building, validating, and the odds paragraph). W11 is retired.
- Group A: run the same day (below). The three questions on how we're working (item 5): answered the same day (step 9, below).

**The CEO, 2026-11-27:** "Run group a now please. I approve of the three workflow changes you proposed."

### Group A, run (2026-11-27, discovery only; every bet written 2026-11-26 in `IDEAS.md`, pass rules in each script's header before its run)

| Idea | Result | Claude's odds |
|---|---|---|
| **I187,** widen where the middle won't move ([`retro5_i187_widen.py`](retro/explore/retro5_i187_widen.py)) | **Killed.** Participation's 80% range already covers the three biased kinds as well as every other row: no slot 86.5%, movers' first 4 games 85.8%, Questionable 86.8%, the rest 86.0% (nominal 80%). The bias sits in the zero spike, which the range spans. Widening by kind ties: −0.001% of the range score (−0.032% to +0.030%) | 60% coverage under 75% for 2+ kinds: failed (0 of 3); 35% widening pays: failed |
| **I192,** travel and body clock beside Elo ([`retro5_i192_travel.py`](retro/explore/retro5_i192_travel.py)) | **Killed.** Hours crossed, a western team's early kickoff in the east and short rest after travel lose beside Elo: −0.34% of its squared error (−0.73% to +0.05%), beaten by 7 of 19 copies. In sample the early kickoff leans the right way (+1.2 points, 214 games), hours crossed the wrong way | 30%: failed |
| **I193,** a lead back carries his split ([`retro5_i193_lead_back.py`](retro/explore/retro5_i193_lead_back.py)) | **Killed as worded.** 45 moving lead backs led again: the new split follows his old one at r 0.26 (−0.03 to +0.51), not the new team's last split (+0.09); the interval reaches 0. Over all 116 moves, his own share of carries follows his old split (r 0.38, 0.24 to 0.51), not the team's (−0.03), as F2 and F23 say | 35%: failed (the size, r about 0.2, was close) |

- **All four bets failed** (60%, 35%, 30%, 35%). Retro 6 scores them with the rest of retro 5's new rows.
- **P15 and P13 sharpen.** The team's own trip (I192) joins the team's own habits (H5, I86) as nothing beside who is present and how good they are. Bodies hold for players (ages, injuries), not for a team's travel.
- **The backlog: 58 open.** Findings F135 (I187) and F136 (I192), and a note on F130 (I193).

### Step 9: the CEO's answers on how we're working (2026-11-27)

1. "I think one thing that would help me understand the results better is if we are explicit with what we expect to find in the build. During our exploration and brief we should use some frame of reference like an analogy to concisely summarize our expectations of the expert and how the expert will interact with other experts. This way, you can limit your explanations to only what we found to go against the grain of the expectation."
2. "yea we should either group backlog ideas into new projects or experts that we will build and therefore test the ideas, or we should plan to test them is batch sessions at night under the build and work chat. We can not afford to constantly have ideas in the backlog."
3. "I would be interested to see the how much usage or tokens each project and exploration or each idea costs. Yes it would also be interesting to see how often a result changes during a spot check or during a re-run."

Written into `CLAUDE.md` as the CEO's (the wording of each rule, and the parts marked *Claude's call*, are for the CEO's veto):

| # | Change | Where |
|---|---|---|
| W16 | **The expectation frame.** The exploration and the brief carry a short "What we expect" section: one analogy that sums up what the expert should find and how it will sit with the other experts (what it feeds, what it overlaps, what it shouldn't redo), and the few results we expect, in plain units. It is written after the CEO's hunches, so it doesn't anchor them. Reports then explain in detail only what went against the frame; what matched gets one line | Charter (starting a project; done), the brief and results templates |
| W17 | **No standing backlog.** Every open idea has a home: a project or expert we will build, whose build tests it, or a named night batch, a build-chat session that runs a group of ideas overnight. Step 1 of every retro gives each idea its home. *Claude's call:* an idea that fits neither is closed as "not planned", with its reason, and can be reopened; a new idea gets its home when it is written | Charter (the retro's step 1; ideas) |
| W18 | **Measure the process.** Every retro reports what each project, exploration and idea cost in tokens, and how often a result changed at the CEO's spot-check or at a re-run (rehearsal, the earlier-seasons check, the vault). *Claude's call:* costs come from Claude Code's local session transcripts (only the totals are committed); a build's report gives each idea's start and end time, so its tokens can be charged to it | Charter (the retro's steps 2 and 9) |

**A first cost baseline** ([`retro5_costs.py`](retro/explore/retro5_costs.py), output [`.txt`](retro/explore/retro5_costs.txt)), by the git branch each message was written on, 2026-10-28 to 2026-11-27:

- **All work so far:** 9,524 messages; 39 million fresh input tokens, 2,076 million re-read from the cache (98% of all input), 11.3 million output.
- **A night build** (its own session, so it is measured cleanly): 156 to 377 messages, 35 to 92 million cached input and 0.2 to 0.4 million output. Stabilization 87.7 and 0.38; availability 89.0 and 0.36; td-expert 91.7 and 0.37; vacated-opportunity 34.8 and 0.22.
- **The strategy chat is charged roughly:** a message lands on the branch the session started on, not the worktree it was working in, so 1,151 messages (229 million cached) sit on `main`, and `pcf/aging` shows only today. Per-idea costs need the build's start and end times (W18). Retro 6 fixes the charging by timestamps between each branch's commits.
- **Results changed at a spot-check or re-run:** not counted yet; retro 6 counts them from every SPOT_CHECK file, the rehearsals and the vault results.

### The case against this retro

- **Step 2 leaned on unmerged verdicts** (settled 2026-11-27: the CEO closed them as proposed). Aging's eight hunches were scored on proposed verdicts. If the CEO closes H117 and H119 by their written rules instead, Claude's Brier on the CEO's claims moves from 0.233 to 0.293.
- **I4's "those who play beat it" conditions on playing.** The forecast already discounts him for the chance he sits, so a player who plays beats it by construction. What the test shows is that nothing points to a cost of playing hurt. It doesn't show there is none: the forecast's "if he plays" share isn't on the yardstick board.
- **I9 and I10 tried one-number corrections.** Participation's trees already read the unlisted and new-team flags. A correction that learns by position or by depth slot might still pay. I187 tries the range instead.
- **I86 used one definition of the split** (the lead back's share). A coach's committee habit could show in another (the top two backs' share, or a concentration index).
- **H5 used the opposing offense's dropback EPA to date as "the opponent's QB",** as a team rate. A QB-level split (the starter's own rate) might differ, though P2 has failed at every level so far.
- **I185 had no shuffled copies.** 4 of 20 at a one-sided 95% bound is above the 1 expected by chance, but not by much. Stabilization's next version tests it with copies before anything ships.
- **The rehearsal re-ran 8 of 20 rates.** The stand-in and PFR rates start too late for earlier seasons. The trend's most important gains (usage: targets a route, carries a run snap) aren't among the 8.
- **The dreams are Claude's reading, in one sitting.** Their odds are guesses, as every idea's are.

---

## Retro 4 (started 2026-11-25)

> The CEO, 2026-11-25: "Start retro 4"

**Why now:** three projects finished since retro 3: `td-expert` (built 2026-11-24), `availability` (built 2026-11-24 to 25) and `roles-archetypes` (built 2026-11-24 to 25). The yardstick batch (retro 3's group D) and vacated opportunity's exploration and brief came in between. By the charter the retro was due at the second of them, before the next project starts.

**Read:** hunches H93 to H112 (20, all with the CEO's odds written before the test), ideas I113 to I139, the yardstick batch, and the projects since retro 3: `td-expert` (built), `availability` (exploration, brief, build), `roles-archetypes` (three looks, brief, build in two rounds), `vacated-opportunity` (exploration, brief agreed).

**The steps,** in the charter's order: 1. sort the backlog; 2. score the predictions; 3. run the quick groups; 4. update the patterns; 5. new ideas and a prediction for every open one; 6. the findings table; 7. workflow changes for the CEO.

### 1. The backlog, sorted (2026-11-25)

**Since retro 3:** 68 were open. The builds and the yardstick batch closed 32 (20 graduated, 12 killed) and opened 9 (I115, I117, I119, I120, I126, I127, I137, I138, I139). W9 worked: every row closed by a build left Open in the same commit.

**Housekeeping, closed by Claude** (three rows had a result but sat under Open, from before W9):

| Idea | Closed as | Why, in one line |
|---|---|---|
| I49, swap pairs inherit an absent player's snaps | **Held, small** | It became the vacated plus-minus's pair part: +2.3% (+0.1 to +4.5), with H101 and I136 (the replacement is nearer in role) |
| I25, tendencies settle fast, efficiency doesn't | **Held in part** | schemes-v2#F5: shotgun, no-huddle and man rate settle in 1-2 games, efficiency a third; pass rate over expected and depth don't settle faster |
| I23, receiver depth fit | Killed | schemes-v2#F13 left it unclear (+0.03 EPA per target, intervals touch zero, 193 movers); matchups tie (P2) and there are no new movers until the season ends |

**The sort: 58 open ideas,** by what they need and what they cost:

| Group | Ideas | Cost | Where it runs |
|---|---|---|---|
| **A. Retro-sized: data in hand, no package code** | I137 (the yardstick's rushing floor; the CEO, 2026-11-25: "Keep i137 for the next retro"), I28 (a playoff flag for the traits), I97's data check (enough quasi-random absences?) | Under an hour each | Step 3 |
| **D2. Quick runs on saved walks: a build-chat batch** | I103 (trees for opportunity-quality's horizons), I117 (trees for the other touchdown forecasts), I119 (a game's chance of 2+ touchdowns) | Quick each, but inside built experts (W7) | The build chat, as one batch |
| **E. Player value on lower-noise outcomes** | I76, I77, I78, I79, I81, I82, I97, I99, I111 (9); hunches H71, H74 | A session each; I76-I78 heavy | skill-over-expected's build (brief agreed 2026-11-20, still not started) |
| **G. Participation's next build** | I9, I10, I11, I15, I16, I51, I55, I138 (8) | A session | participation's next version |
| **B. Misses after a change, other experts** | I4, I5, I41, I54, I56, I68 (6) | A session each | team-efficiency, pace, crude-forecaster |
| **T. Teams** | I115, I127 (2) | In a build | Elo's next build (I115 with the games-lost forecast, the CEO, 2026-11-25), team-efficiency |
| **V. Vacated** | I126 (1) | Quick | vacated-offseason's build |
| **AV. Availability's next** | I120, I139 (2) | A session; I120 needs the starter's chance to keep the job | availability and td-expert |
| **H. Coaches and schemes** | I21, I71, I86, I88 (4) | One session | schemes-v2's next look |
| **J. Tooling** | I45, I62, I64, I66, I69, I72 (6) | When a build touches the harness | the build that needs it |
| **C. Ranges** | I1, I14, I42, I52, I85 (5) | One session (one coverage tool) | `pcf.validation`, then each expert |
| **M. Context's next version** | I92, I93, I110, I112 (4) | A session each; I110 and I112 on hold (the CEO, 2026-11-22) | context-retro's next version |
| **K. After the season** | I6, I8 (2) | Quick | the first retro after 2026 ends |
| **L. Parked** | I31, I32, I96, I104 (4) | | their projects |

(I97 sits in A for its data check and in E for its test, so the groups add to 59.)

**What the sort says:**
- **The backlog shrank for the first time:** 68 to 58, because three builds ran (W7's batch and the builds closed 32).
- **Group F (fatigue) is empty:** availability's review settled I29, I30 and I50.
- **Two builds would clear a third of the rest:** skill-over-expected (E, 9 and two hunches) and participation's next version (G, 8).
- **Only three are retro-sized** (group A), plus K after the season.

**Open hunches (the CEO's to close):** H5, H6 and H18 (open since retro 1, kept open at retro 3), and H71 and H74 (odds given at retro 3; they wait for skill-over-expected's build).

### 2. How the predictions scored ([`retro/explore/retro4_calibration.py`](retro/explore/retro4_calibration.py), output [`.txt`](retro/explore/retro4_calibration.txt))

**What's scored:** every bet written before its test since retro 3 that now has a result, plus the yardstick batch's and the builds' ideas. "Held in part" counts as held, as before. Bets the tests never answered are left out (listed in the script). The Brier score is the average squared gap between the odds and what happened: 0 is perfect, and always saying 50% scores 0.250.

**The CEO's first number: 20 hunches (H93 to H112), 11 held.**

| | Bets | Held | Average odds | Brier | Pays (any held-out gain) |
|---|---|---|---|---|---|
| **Retro 4: all** | 20 | 11 (55%) | 51% | **0.230** | 5 |
| Football claims | 13 | 7 (54%) | 45% | 0.213 | **4** |
| Methods | 7 | 4 (57%) | 63% | 0.262 | **1** (H109) |
| Retro 3, for comparison | 14 | 7 (50%) | 53% | 0.177 | |

- **The CEO's calibration slipped back toward a coin:** 0.177 to 0.230.
- **The CEO's 50% bets all held (5 of 5); the 30% bets mostly failed (1 of 6).** The CEO sorted the bets well and was too timid at both ends. The 60-75% bets were the weak band (H96, H99, H103, H111 failed).
- **Methods held this time (4 of 7), but only one paid.** H100, H107 and H108 held by their pass rules as descriptions, and none improved a forecast beyond what we had. H109 is the exception: the CEO's plus-minus beats "no change" by 31% on weekly absences.
- **The running total over three retros:**
  - held: claims 22 of 31 (71%), methods 6 of 19 (32%);
  - paid, this round: claims 4 of 13, methods 1 of 7.

  So "football claims pay more than methods" still stands, on paying more than on holding.
- **A sharper split than claim or method** (for step 4): the CEO's claims about players' bodies held 5 of 5 (H93, H94, H95, H97, H98, all injury). The claims about what teams decide or how schemes match up failed 6 of 6: H103 scheme fit, H104 coaches seek roles, H105 teams target roles, H106 matchups, H110 intake after efficiency losses, H112 efficiency after intake.

**Claude, on the CEO's claim as worded (W6): 20 bets, 11 held, average odds 50%, Brier 0.193.**
- On claims Claude was sharp: Brier 0.139, against the CEO's 0.213.
- On methods Claude was worse than the CEO: 0.292 against 0.262. Claude bet low on H108 (25%) and H109 (35%), which held, and high on H99 (65%), which failed. P4 made Claude expect methods to fail on their pass rules, when they mostly fail on paying.
- **Bet by bet, Claude was closer on 13 of the 20, the CEO on 7.**

**Claude's side bets and ideas: 68 bets, 35 came true (51%) at average odds of 56%. Brier 0.220, better than retro 3's 0.260.**

| Claude's stated odds | Bets | Came true |
|---|---|---|
| 0 to 35% | 8 | 25% |
| 35 to 55% | 21 | 29% |
| 55 to 75% | 23 | **70%** |
| 75% and up | 16 | 69% |

- **The 55-75% band is fixed** (retro 3: 23%; now 70%).
- **The 35-55% band is too high:** 29% came true at 44%.
- **Size bets are still the weak spot: 6 of 23 came true at average odds of 57%.** Retro 3's lesson ("a size bet should start nearer 40%") wasn't applied enough: the size bets written after retro 3 still averaged in the mid-50s, and about a quarter came true. Examples:
  - a hamstring repeating 2x (1.22);
  - part-timers gaining 0.05 (−0.002);
  - proneness adding 0.5% (0.04%);
  - the hysteresis band's 14% (14.05%).
- **Lesson for Claude, made a rule for itself:** a bet on a size starts at 35% unless an earlier result of the same kind measured it.

### Waiting on the CEO (asked 2026-11-25)

1. **H5, H6 and H18** (open since retro 1, kept open at retro 3): keep them open again, or close them as not tested?
2. **Group A:** run I137, I28 and I97's data check here in step 3?
3. **Group D2** (I103, I117, I119): send them to the build chat as one batch, like the yardstick batch?
4. **For step 7:** what in the last two days' way of working helped, and what wasted time?

**The CEO's answers (2026-11-25):** "1; can we test those hunches? 2; no, we will test those ideas within the build and i want to do builds at night when i am asleep. 3; i do not have any new workflow ideas. 4; yes run group a now. then when group a finishes. please review all of our ideas and hunches to then spontaneously - and thoughtfully - create three to ten more ideas that we can test now or later. the goal is to almost replicate the google deepmind paper on large language models sleeping. we want to create a dataset of football knowledge so that we can iteratively improve our experts and find new features."

- **H5, H6 and H18 get tests** (designs below). All three have the CEO's odds from 2026-11-15, written before any test, so they count as before the test.
- **Group D2 (I103, I117, I119) is tested inside each expert's next build**, not as a batch. **Builds run at night,** while the CEO sleeps.
- **No new workflow ideas from the CEO.** Step 7 has Claude's proposal.
- **Group A ran (step 3).** Then the backlog and the hunches were read again for new ideas, modelled on Google's "Language Models Need Sleep" paper (step 5).

### 3. The quick groups, run (2026-11-25, discovery only; scripts in `retro/explore/retro4_*.py`)

**Group A:**

| Idea | Result | Claude's odds, scored |
|---|---|---|
| I97's data check: enough quasi-random absences? ([`retro4_i97_absences.py`](retro/explore/retro4_i97_absences.py)) | **Too few for the QB test.** The weekly roster codes mark the COVID list (R59, 2020-2021), fixed suspensions (R40) and indefinite ones (R30). Regulars (top players, and each team's main QB) missed **202 games** on these lists after their first game for the team: OL 74, DL 48, WR 26, TE 18, RB 17, **QB 9** (nine players, one game each). Suspensions almost all start before a player's first game, so they leave the count. For scale, vacated's absences for any reason number 2,737 | 50% that the free data mark too few: **came true** for QBs. The 40% QB slope and the 20% for other groups can't be tested |
| I28, a playoff flag for the traits ([`retro4_i28_playoffs.py`](retro/explore/retro4_i28_playoffs.py)) | **The bias is real, and the flag doesn't pay.** On 218 playoff rows, actual less forecast: pass rate over expected +0.010, shotgun +0.015, +0.44 seconds a snap (the sizes schemes-v2 found). A flag learned on earlier seasons changes playoff squared error by −1.9% (−6.8 to +2.2), +1.1% (−1.2 to +3.4) and −0.5% (−5.9 to +4.2): all ties. A constant shift is small beside one game's noise. A side result: the same teams pass *less* than forecast in their last three regular-season games (−0.015) | 75% (medium) that a flag beats the blends at about the stated sizes: **failed.** The sizes held; the forecast gain didn't |
| I137, the yardstick's rushing floor ([`retro4_i137_floor.py`](retro/explore/retro4_i137_floor.py)) | **The guess was wrong: it isn't the penalty pick.** The grid tops out at 1.0 while the target's SD is about 27 yards, so the picks are nearly least squares. But scaling the grid to the target changes nothing (role-table copies −0.53% to −0.55%). A one-standard-error rule, about 10 times the penalty, halves the copies' cost (−0.30%), and it also shrinks real gains (the role table +0.74% to +0.22%) and flips four verdicts (fine back roles lose; carries per run snap gains on rushing; on receiving the coordinates and their backs-only version lose). On rushing, the copies cost about 0.08% per noise column. The floor is the board's size (15,383 rows, few backs), not the rule | 55% that the copies' cost falls under −0.15%: **failed** (−0.30% at best). 70% that no counted input loses its verdict: **failed** under the one-SE rule |

**What it means:** a no-signal input costs about −0.5% on the rushing board under any reasonable rule, so a rushing gain means something only beside its copies, as test 4 already requires. The yardstick doesn't change. But the rushing verdicts depend on the penalty rule, so each night's replay re-scores them under a second rule (I142).

**Closed by Claude:** I28 and I137 killed; I97 killed (its QB test can't be run on 9 games; the usable part, the 202 non-QB games, became I143). **The backlog: 58, less these three, plus 6 new ideas (step 5): 61 open.** After the CEO's W10 yes: less I140 and I142, plus 8 dreams: **67 open.**

**H5, H6 and H18: how they'll be tested** (pre-registered now; the CEO's odds from 2026-11-15 stand, written before any test):

| Hunch | The test | Pass rule | Cost | The CEO's odds | Claude's odds |
|---|---|---|---|---|---|
| **H5** strength is conditional | Elo's saved walk-forward margins, 2016-2024. Each team's residual margin (actual less Elo's) split by four conditions: home or away; the opponent's QB in the top or bottom third (by dropback EPA to date); the opponent pass-heavy or run-heavy (pass rate over expected to date); leading or trailing at the half. For each, does a team's condition gap repeat between a season's halves, and does a team-by-condition term lower next games' squared error beyond Elo, walk-forward? | Held if at least one non-home condition repeats (split-half r 0.2+, interval above 0) **and** its term adds with an interval above 0 | Under an hour each (saved histories): retro-sized | 30% a large effect; 50% nothing worth keeping | 10% for a large effect; 75% that only home holds (P2, matchups tie). Unchanged |
| **H6** consistent measures predict other outcomes (sharpened, 2026-11-15) | Inside the first dream batch (I141): every measure in CONSISTENCY.md with a week r, scored on the yardstick boards it wasn't built for, with 19 copies each | Held if measures with week r 0.5+ count on another outcome more often than measures under 0.5, the difference's interval above 0 (bootstrap over measures) | A night build | "almost certainly true" (given for the first wording) | **50%** for the sharpened claim; 75% that few forecast beyond the overall rating |
| **H18** schemes predict whom teams pay | Contracts (the OverTheCap file snap-leverage read once) by team, position and signing year, 2017-2024: the share of new money a team spends at TE, WR and RB, on its last-season personnel rates (12 and 11 personnel, pass rate over expected), beside need (the group's departures, age, last season's spend) | Held if a scheme term adds to the need-only model with an interval above 0, held out by season | A session (the contract table's join) | 20% a modest effect; 50% nothing | **35%** (was 60%): P13, the CEO's claims about team decisions failed 6 of 6, and H105 found teams don't shop for roles |

### 4. The patterns, updated

| # | Pattern | New for it | New against it, or its limit |
|---|---|---|---|
| P4 | **Methods tie the simple version, or lose** | Refined: methods now hold as **descriptions** (H100, H107, H108 held) and still don't pay. The one that paid, H109, brings new information: who sat | Claude bet against methods' pass rules (H108 25%, H109 35%) and lost those bets: P4 is about paying, not about holding |
| P11 | Role first | The role table beats the coordinates and the pooled PCA (I113's build, F76); I135 (the table counts without his own target rates); I136 | |
| **P13 (new)** | **Bodies and usage hold; front-office decisions don't** | Claims about players' bodies held 5 of 5 (H93 to H98, injury). Claims about what teams decide failed 6 of 6: H103 scheme fit, H104 coaches seek roles, H105 teams target roles, H106 matchups, H110 intake after efficiency losses, H112 efficiency after intake. A team gives the role after arrival (H104's side bet); it doesn't shop for it (H105) | Not usage: how teams *redistribute* share when a player sits is real and pays (H109). It's the decision (whom to sign, which scheme to fit) that the free data can't see: contracts, medicals, price |
| **P14 (new)** | **Real but small loses to the board's noise** | I28 (a real playoff bias, too small to beat one game's noise), I137 (no-signal copies cost 0.5% on a small board), I97 (natural experiments too rare), H94 and H95 (real, never tried as forecasts). 31 hunches are real and never paid | The cure is pooling (I140 to I142): many small, real effects, tried together on every outcome with a false-discovery control, not one at a time |

**What the patterns say to do:** the CEO's next football bets should lean on bodies and usage (P13), not on what front offices decide. A method is worth testing when it brings new information (P4). The record now holds 31 real hunches that never paid and many consistent measures. That bank is the "day's experience" the sleep paper consolidates (step 5).

### 5. New ideas and predictions

**The paper** ([arXiv 2606.03979](https://arxiv.org/abs/2606.03979), Behrouz, Hashemi, Javanmard and Mirrokni, Google, July 2026; read from its abstract and two explainers, not the full text):
- language models learn well in context but can't move that short-term knowledge into their long-term parameters without forgetting old skills;
- the fix is a **sleep** phase after waking:
  - **consolidation** distils the short-term knowledge upward into long-term capacity, keeping the old;
  - **dreaming** has the model write its own practice data and keep only what makes a test copy better, so new learning doesn't overwrite old.

**The football version:**
- **Waking:** the day's builds and explorations. Their findings sit in many files, as short-term memory.
- **Sleep:** each night after the builds.
  - **Consolidation:** everything learned goes into one football knowledge dataset (I140).
  - **Dreaming:** the system writes its own candidate features from that dataset and tests each on a sandbox copy, the yardstick with shuffled twins. It keeps only what beats the copies (I141).
  - **Rehearsal:** it replays what we already know, so a change can't silently overwrite an old finding (I142).

**Six new ideas, as Claude's** (in IDEAS.md with their odds; size bets start at 35%, step 2's rule):

| # | Idea | The bet | Claude's odds |
|---|---|---|---|
| I140 | **The football knowledge ledger (consolidation):** one machine-readable table, a row per tested claim, measure or input. Each row has its id (H, I, F) and kind (claim or method). It has its subject (bodies, usage, skill, role, team decision, scheme, market) and its level. It holds the outcomes tried, its consistency (week r, season r, movers' share kept), its gain on its own target and on each yardstick board with intervals, and real? and pays?. It also holds when it's known, where its column lives (table, run id) and the odds written before. Built from HUNCHES, IDEAS, CONSISTENCY, FINDINGS and RESULTS, and rebuilt each night | It parses every F row and every closed H and I row with an outcome; it reproduces retro 4's calibration with no hand entry | **80%** for the parse; 60% that it reproduces retro 4's Brier scores within 0.005 |
| I141 | **Dreaming: a nightly candidate batch.** Candidates come from the ledger by fixed rules, not by hand: (1) **transfer:** every real-but-unpaid measure (31 hunches, plus consistent rows in CONSISTENCY.md) on every yardstick board and expert target it wasn't built for; (2) **within role** (P11); (3) **recency** variants. Each runs through `score_input` with 19 copies, and is kept only if it counts and survives a false-discovery control across the night (Benjamini-Hochberg at 10%). Kept ones enter the ledger as discoveries, never a champion without a build. **H6's test runs inside it** | The first night's batch | **55%** at least one candidate passes; 25% three or more; 35% the best adds 0.3%+ on some board |
| I142 | **Rehearsal: replay what counts.** Each night, every input the ledger marks as counting is re-scored on its board under today's code and data (the vault closed), and under a second penalty rule (I137's one-SE). A flip is flagged as forgetting before it reaches a build | The first replay | **40%** at least one counted input flips under today's code; 35% that a quarter or more flip under the second rule |
| I143 | **The COVID-list knockouts check vacated-live** (from I97's count): absences for injury may be confounded (a player playing hurt loses share before he sits). The 202 games regulars missed to the COVID list are close to random, so group-mates' share changes there should match the transfer rates fit on all absences | The plus-minus's pooled same-group rates on COVID-list absences against injury absences, the difference's interval | **65%** they agree (interval covers 0); 25% the COVID rate is higher |
| I144 | **A self-model: the ledger predicts verdicts.** A plain logistic on the ledger's tags (kind, subject, level, whether a cheaper input exists, consistency), fit on every bet through retro 4, predicts whether the next 20 bets hold and pay, before their tests. Scored against our own written odds | Brier on the next 20 bets | **35%** it beats Claude's odds on "holds"; 50% it beats both of ours on "pays" (the subject tag carries P13) |
| I145 | **Upward distillation into the crude forecaster:** fit the yardstick's lasso on a blend of the true outcome and the champion experts' walk-forward forecasts (soft targets), to steady the small boards (rushing) | The rushing and receiving rest-of-season boards, distilled against plain, with copies | **30%** it lowers rushing's squared error clearly. A yardstick change needs the CEO's yes; it's also a candidate for `player-opportunity` |

**Predictions moved by this retro:**

| Bet | Was | Now | Why |
|---|---|---|---|
| H18 (Claude's number) | 60% | **35%** | P13: team-decision claims 0 of 6; H105 |
| H6, sharpened (Claude's first number for it) | (none) | **50%** | The test exists now (I141) |
| I9, movers over-projected (participation's next build) | medium | medium | I84 and I122 gave it a slot and a vacancy prior; still open |
| I126, H111 where the group was left empty | 25% | **20%** | P13 and H111: who receives among stayers is a small slice |

Retro 3's predictions for the other open ideas, and for H71 and H74, stand.

### 6. The findings table

- **F89 (I25):** a new head coach's tendencies (shotgun, no-huddle, man rate) settle in 1-2 games, efficiency in many more.
- **F90 (I28):** playoff teams pass more over expected, use the shotgun more and play slower than their regular season says (+0.010, +0.015, +0.44 seconds a snap), but a playoff flag doesn't improve the forecast.
- **F91 (I137):** on the yardstick's rushing rest-of-season board, signal-free inputs cost about 0.08% per column under any reasonable penalty rule. Read a rushing gain only beside its copies.
- **"Use and ignore":** the teams' row adds F89 and F90.

### 7. Workflow changes, proposed (the CEO accepts, edits or rejects)

**How retro 3's accepted changes worked:**

| Change | How it went |
|---|---|
| W7, quick build work goes to the build chat as a batch | Worked: the yardstick batch ran and closed 8 ideas. The CEO now prefers ideas tested inside each expert's build (D2) |
| W9, an idea leaves Open with its result | Worked for every build since; three older rows were left over (cleaned at step 1) |

**Proposed now:**

| # | Change | Why |
|---|---|---|
| W10 | **Rehearsal and dreaming, inside the retro** (rewritten after the CEO's direction below; first written as a nightly cycle). Two new steps: **rehearsal** re-reads the findings table against everything since and marks contradicted rows unclear; **dreaming** reads all three logs (ideas, findings, hunches) and writes new, abstract ideas outside the normal path, each tagged `dream, retro N`. Every idea carries an origin tag (`project`, `retro N`, `dream, retro N`), past ones flagged too, and each retro scores how often each origin pays | The CEO's direction (2026-11-25, below): the three logs already consolidate; the dream is a retro step, not a nightly job, and not its own project |
| W12 | **Retros are triggered by two finished builds,** never by explorations or briefs started. Builds run at night; spot-checks and finishing in the morning | The CEO (2026-11-25): "So after builds, we should trigger retros" |
| W11 | **Claude's size bets start at 35%** unless an earlier result of the same kind measured the size | Size bets came true 6 of 23 at 57% (step 2). This is Claude's own rule, listed so the CEO sees it |

**The CEO on W10 (2026-11-25, word for word):** "Okay, so well, I think your consolidation and dreaming and the rehearsal is fair, but it's not quite what I was looking for. So what I was kind of looking for was instead of every night, it would be more of um, within the retro analysis or like these projects that we're doing right now, this retro analysis for, I would say like, okay, we have all of these ideas and hunches, and I guess I forgot about the findings table. I think you could use the findings table also because that also consolidates information that we have discovered. So I think it would be ideas, findings, and hunches. You look at all three of those, and because it's already consolidated, we're consolidating them when we build and when we explore and when we create briefs, right? We're logging those findings, we're creating new ones, we're testing them when we're doing the builds. And then I was thinking within the retro, we basically go over like a couple things. We go over like how have we been doing? Are we working together well? Do we think there's like, I don't know, do you think there's a new pattern we can do to be better and be more effective and discover more things with the data? And then also, it would be to basically allow you to do this sort of like um, this dreaming where you look at all of our past ideas, findings, and hunches, and you say, okay, this is what we thought, this is what happened, and if we extrapolate that, if you think about it and extrapolate it, just look at the patterns and say, okay, well, these worked, so can we make some really cool ideas from our past ideas, just the patterns, not even thinking about any project in the future or whatever, just like just really creative, really abstract, really new and fun and different. And then you write those up and now you just made a couple more ideas, and those ideas basically came from a process that's outside of our normal process because our normal process is, brief exploration or exploration, brief, and then build, right? That's and then spot check. That's our normal process, which is great, and we do a lot in that normal process, but it's guided a lot by me. And if you're coming up with ideas on the side within these retro analysis, I think that could be really powerful, and I think we can learn a lot, and we can create some really cool things with your guesses, with your dreaming. So I don't think it should be every night. I think having the builds done at nighttime is good. Um, but I think for the dreaming and the rehearsal, it should be during the retros. So during the retros, it's like, okay, and it doesn't have to be a huge process. It's just like it's we can make it its own project if you want it to be a really big process. If you think that would fit into our entire goal of building this product, if you think it should be its own project, like, okay, we're going to do a dreaming, or we're going to do um, a large language model sleep project or whatever, we can make that a new thing that we do once in a while, just like how we do retro once in a while. But I think it could just stay within the retros. And I also think for the retros should come after builds. They should be triggered by the builds. They shouldn't be triggered by the explorations. So just because we start a project, if we started 5 projects, that does not mean we should do a retro. But if we built 2 projects and we finish them, then we should do a retro, because if we're building stuff, that means we tested a bunch of ideas. We already did the exploration. We already did the brief. You tested all the hunches. So after builds, we should trigger retros. The brief and exploration should just be to start everything, and then at nighttime I can set the builds up and you can just run them while I'm sleeping, and then in the morning I can do the spot checks and we can finalize the builds. What do you think?"

- **W10 as written (nightly) is not what the CEO wants.** Dreaming and rehearsal belong inside the retro, read from the three logs that already consolidate what we learn: ideas, findings and hunches. Builds still run at night; the CEO's spot-checks and the builds' finishing happen in the morning.
- **Retros are triggered by finished builds** (two of them), never by explorations or briefs started.
- **Claude's answer:** agreed; dreaming stays inside the retro (an hour of reading and writing whose output is ideas, which already have a home), with an origin tag so later retros can score dreams against project-born ideas; rehearsal becomes a retro step too; the workflow step opens with the CEO's questions.

**The CEO's decisions (2026-11-25):** "Yeah, so you can rewrite W10 and W12 this way. I think that's great. I think what you listed out is great. But also, and you can totally start the your dreaming now. That would be great too. But one thing too to make sure is could you because you mentioned labeling the ideas as dreams or if they came from a dream or came from a retro. So if you do that, which I think is great, but could you also go back and look at our past retros and find which ideas you came up with and then go back and flag those ideas? So we have, some backwards data too, because I know we did this in the past, but that'll also be great to do moving forward. So yeah, you can proceed. Please dream now."

| # | Decision | Where |
|---|---|---|
| W10 (rewritten) | **Accepted:** rehearsal and dreaming are retro steps 5 and 6; every idea carries an origin tag, past ones flagged | `CLAUDE.md`, "The retro"; origins in `IDEAS.md` (below) |
| W11 | Claude's own rule (size bets start at 35%) | Claude's numbers from retro 4 on |
| W12 | **Accepted:** retros follow two finished builds | `CLAUDE.md`, "The retro" and the lifecycle's done step |

### After the CEO's yes: I140 to I142 re-sorted (2026-11-25)

- **I140, the ledger: closed, superseded.** The three logs already are the consolidated knowledge (the CEO's W10 direction), so a separate table would copy them.
- **I141 rewritten as one night build:** every real-but-unpaid measure scored on the boards and targets it wasn't built for, with copies and a false-discovery control. H6's test runs inside it.
- **I142 graduated into the retro:** rehearsal is now step 5 of every retro, run on the findings later work leans on.
- **I144** now reads its tags from the three logs; I143 and I145 are unchanged.

### Rehearsal (the new step 5, first run 2026-11-25)

Every one of the 91 findings was re-read against what came after it. Nothing was re-run this time: the CEO asked for the dream first, and the findings later work leans on most are F1 (target share is the player's), F23 (a moving back's share comes from who is left) and F76 (the role table). All three feed vacated-live, so its night build re-runs them as its first step, before anything is built on them.

| Finding | What later work says | Done |
|---|---|---|
| F62, QBs' red-zone carries | The vault (2025) reversed it; the row already says unclear | Stays unclear. I147 asks whether its seasons-won count would have warned us |
| F81, the rushing board's floor | F91 (I137) answered the cause F81 left open: the board's size, not the penalty pick | F81 now points to F91 |
| F40 and F45, the after-pressure part | F40 holds on the old provider; on the new one (2023 on) the trait sits in the pressure part (F45). Both rows already say so | No change |
| F36 and F37, efficiency | Not a conflict: efficiency earns more chances (F36) and doesn't last as efficiency (F37) | No change |
| F38 against F62 and F63 | F38 (kind of chance adds nothing) is for backs and receivers; F62 was QBs only and is now unclear | No change |
| F55, the row rule | Participation's yardstick worth moves 3-4 times with the row rule. The yardstick kept its own rule (participation's chance of a snap), so the later board rows (F74, F78, F82) are read as worth among players already expected to play | No change |

No other finding is contradicted by anything learned since.

### Dreaming (the new step 6, first run 2026-11-25)

**What was read:** all 145 ideas, all 91 findings and all 112 hunches. Five threads run through them:
- simple inputs from another expert pay (volume, role, the line, availability);
- fast traits are real but rarely pay;
- forecasts miss after changes;
- team totals are easier to forecast than player shares;
- the vault punishes inputs that win narrowly.

Eight ideas came out. They are tagged `dream, retro 4` in IDEAS.md with their odds, and none is tied to a project.

| # | The dream | From | Claude's odds |
|---|---|---|---|
| I146 | **The experts' miss matrix:** read every expert's misses against every other expert's outputs, and let the cells with signal say which feature should pass between experts | P9, P11 (what paid was another expert's output) | 60% one cell passes; 35% it adds 0.3%+ once built |
| I147 | **Seasons won as a vault-risk test:** an input that wins overall but in few of nine seasons is a vault risk | F62's reversal | 55% F62's input won fewer seasons than the median; 35% the count separates clearly |
| I148 | **Fast traits as a change alarm:** shotgun, no-huddle and quick-pass rates jump when an unrecorded change happens (a new play-caller, a hurt QB); the efficiency forecast shortens its memory after a flag | F89, F5, I47 | 45% flagged weeks miss more; 25% it pays |
| I149 | **Players must add up to their team:** scale player forecasts to the team forecast by their error variances (retail's reconciliation) | F54, F58 (team totals are readable) | 50% beats on receiving; 35% by 0.3%+ |
| I150 | **The market's update as a target:** do our Saturday experts forecast the move from the opening to the closing line? | F7, F50, F58 | 60% they explain 10%+ of it; 15% an edge |
| I151 | **Hidden injuries read from usage:** a healthy-listed player far below his snap forecast is likely hurt | I4, I143's confound | 50% beats the chain on absence; 30% pays |
| I152 | **Role drift:** where a player's role is heading, not only where it is | F76, F79 | 40% adds; 30% by 0.3%+ |
| I153 | **Historical analogs:** forecast a player-season from its 20 nearest past ones (weather's analogs) | F76, movers and rookies are thin | 25% beats alone (P4); 40% the blend adds |

**Where they go:**
- I147 is cheap: retro 5's rehearsal runs it on saved walks.
- I146 is a night build on saved walks only.
- I148, I149, I151, I152 and I153 go inside their experts' next builds.
- I150 waits for the betting cousin.

### Where ideas came from: the backward flags (2026-11-25)

Every idea born in a retro is now tagged in IDEAS.md. The tags were read from each idea's source and from each retro's own list of new ideas.

| Retro | Ideas born there | Count |
|---|---|---|
| 1 | I46-I53 (new ideas), I54-I56 (the follow-ups of I47, the retro's first pick) | 11 |
| 2 | I76-I78 (new ideas), I79 (the CEO's), I80-I83 (the idea review), I84-I88 (the backlog) | 13 |
| 3 | I113, I114 | 2 |
| 4 | I140-I145 (from the CEO's sleep question); dreams I146-I153 | 6 + 8 |

**How each origin has done so far** (counting closed ideas that had a test; I140 and I142 were closed without one, as were project-born I7, I12 and I18):

| Origin | Tested and closed | Graduated | Paid as a forecast |
|---|---|---|---|
| Retro-born | 12 | **8 (67%)** | 4: I80 (+4.2% receiving), I84 (backs), I113 (the role table), I114 (the opener, teams +5%) |
| Project-born | 64 | **28 (44%)** | not yet counted row by row |
| Dream-born | 0 | — | first scored at retro 5 |

**What it says:** retro-born ideas graduate more often. There are two cautions.
- With only 12 of them, the interval runs from about 40% to 85%.
- They were written with the patterns in hand, later, and often as the CEO's requested "safe" bets (I80).

Retro 5 counts "paid" for the project-born rows as well, and scores the first dreams.

**The CEO on the head start (2026-11-25, word for word):** "It seems like a head start, because you're already looking at all the other patterns and you're looking at the ideas and findings and what worked, what didn't work, and you're kind of making a guess on what would work in the future or what would be interesting to test, or even making an idea that you think will fail is good too, because then we know not to do that. We know that that path is blocked or constrained or restricted. So it's good to have failings too. It's what is really good is the thing that we really want is to know what we know and to know what we do not know. That's really the goal of everything in this project, and everything we do. We want to know what we don't know. And I think it is a head start, but that's kind of the point. The point is that it's a head start. The point that when you do this dreaming step, we can kind of like leapfrog some work or some tests or some thought process or some brainstorming. We can leapfrog it, and we can kind of like get ahead of the curve. So it's kind of the point to have a head start. And then I think which dream should run first? I guess. I don't know. You can do any of them. Any of them that are easy to test right now, go for it. And then if any of them fit like within an expert down in the future, like we can keep them there. But I mean, like any of them that are easy right now, just do. And if you don't do it, we'll revisit in the next retro. So I think you can do whatever you think. Your call."

- **The head start is the point.** A retro or dream idea that graduates more often is the step working, not a bias to correct. The score compares origins so the dream step can be judged, not so retro ideas are marked down.
- **A dream expected to fail is welcome.** A closed path is knowledge: we know what we don't know. Dreams may carry low odds on purpose.
- **Run the dreams that are easy now** (Claude's call); the rest wait in their experts' builds or come back at retro 5.


### The easy dreams, run (2026-11-25, the CEO: "Any of them that are easy to test right now, go for it"; discovery only)

Three of the eight could run on saved walks (2016-2024, the vault untouched). The rest need a build or new data, or re-runs:
- **I147:** the saved walks don't keep each input's base version, so it needs re-runs.
- **I149, I152, I153:** need `player-opportunity`'s build.
- **I150:** needs the betting cousin.

| Dream | Result | Claude's odds, scored |
|---|---|---|
| **I146, the miss matrix** | **34 of 180 cells pass.** It re-finds the yardstick's known inputs (participation, opportunity-quality and availability in the crude forecaster), a check that it works. New: participation's snap-share misses are read in production forecasts (the fantasy lasso +1.7%, opportunity-quality +0.7%); team-efficiency and Elo fill each other's misses (+0.4% to +0.6%); schemes-v2's tempo misses what pace knows (+1.7%). Graduated; F92 | 60% a cell passes: **came true**. 35% for 0.3%+ once built: waits for the builds |
| **I151, hidden injuries** | Real and small: after a big snap drop, the next game's absence is 1.2 points above the forecast (+0.4 to +2.0), in all 8 seasons; as a flag it ties. Killed; F93 | 50% beats the forecast: **came true, small**. 30% pays: **failed** |
| **I148, the change alarm** | Outside known changes, team-efficiency misses more after an alarm (offense +10%, defense +15% of the squared miss) but neither interval clears 0. Stays open for the shorter-memory test in team-efficiency's build | 45% flagged weeks miss more: **unclear, leaning yes** |

**What it means:**
- The dream step's first scores: one dream paid as a discovery, one was real but small, one is unclear.
- F92's new cells are named candidates for three builds:
  - **participation:** read production forecasts, F36's "efficiency earns opportunity" from the other side;
  - **team-efficiency and Elo:** read each other;
  - **schemes-v2's tempo:** read pace.
- F93 is a closed path. The report already knows most of what a snap drop says.

**The backlog after the run:** 67 open, less I146 and I151: **65 open.**

### The case against this retro

- **Step 2's scores lean on Claude's sorting.** Claim or method, and which side bets count, were sorted after the results (W2 was rejected). H111 as a method and H102 as a claim could each go the other way.
- **P13 rests on one week of hunches** from three projects (availability, roles, vacated). The six team-decision failures share data limits (no contracts, no medicals), so P13 may be "the free data can't see decisions" more than "decisions aren't football".
- **I137 tried only three rules.** A rule fit across several holdout seasons, or a stronger penalty grid, wasn't tried.
- **I28's test is small:** 196 rows, 8 seasons. A real 1% gain can't be ruled out.
- **The sleep mapping is Claude's reading of the paper from its abstract and two explainers,** not its full text. The football ideas stand on their own tests either way.
- **I141 is a multiple-testing machine.** The false-discovery control and the vault are what keep it honest. Its finds are discoveries, never proof.

- **I146's cells are one-column linear corrections on saved walks,** often on the overlap of two experts' rows. A cell's size is not what the input adds once built; the builds decide that.
- **The dreams are Claude's reading of the logs, in one sitting.** They are guesses with odds, as every idea is. The first honest score comes at retro 5.
- **The backward origin flags are Claude's judgment** for the follow-ups (I54-I56 are counted as retro 1's, though they came from running I47).

---

## Retro 3 (started 2026-11-23)

> The CEO, 2026-11-23: "Let's start the retro analysis for iteration number 3. What do you need from me?"

**Why now:** two projects finished since retro 2: `context-retro` (built 2026-11-22) and `opportunity-quality` (built 2026-11-22). `context-v2` (explored, its build was context-retro) and voe's fourth and fifth looks came in between.

**Read:** hunches H78 to H92 (15, all with the CEO's odds written before the test), ideas I84 to I112, and the projects since retro 2: `skill-over-expected` (third and fourth looks, brief agreed), `context-v2` (four looks), `context-retro` (built), `opportunity-quality` (built), `voe` (fourth and fifth looks).

**The steps,** in the charter's order: 1. sort the backlog; 2. score the predictions; 3. run the quick groups; 4. update the patterns; 5. new ideas and a prediction for every open one; 6. the findings table's summary; 7. workflow changes for the CEO.

### 1. The backlog, sorted (2026-11-23)

**Housekeeping first.** 19 rows sat under "Open" in IDEAS.md although they had a result (I13, I19, I22, I24, I33-I38, I40, I47, I73, I74, I89, I90, I94, I95, I102). They now sit under Graduated (7) or Killed (12), with their source, test and odds kept in the row. The real open count was 75, not 94.

**Closed by Claude (the CEO, 2026-11-20: "You have authority with the ideas, but I still want to learn about the ideas"):**

| Idea | Closed as | Why, in one line |
|---|---|---|
| I80, where a player's chances come from, in the yardstick | **Held** | opportunity-quality's build ran it (R14): expected receiving yards +4.15%, rushing +4.55% beside participation, above Claude's 1 to 3% |
| I46, incentive states beyond seed-locked | Killed | Its main bet failed in retro 2's batch; the rest needs standings math we don't have, and seed-locked already covers the big case |
| I26, matchup types learned from results | Killed | Real but tiny (r +0.03 to +0.05) and matches no charted style; matchups have tied every time (P2) |
| I27, outside runs against man-heavy defenses | Killed | One term of 308, at the edge of chance, and a matchup |
| I39, the play weights without DML | Killed | A reweighting of the same plays (P4), only needed for futures, which has no brief |

**The sort: 70 open ideas,** by what they need and what they cost (quick: under an hour; a session; expensive):

| Group | Ideas | Cost | Where it runs |
|---|---|---|---|
| **A. Quick, data in hand: run in this retro** | I87 (the total after a QB change), I91 (the rushers' forecast), I98 (the sorting test for VOE), I103 (trees for opportunity-quality's longer horizons) | Under an hour each | Step 3 |
| **D. Yardstick inputs: one batch** | I48, I58, I59, I60, I61, I67, I70, I75, I84 | Quick each through `score_input`; one batch | Step 3, after A (retro 2 sorted them and they never ran: the slip to fix) |
| **E. Player value on lower-noise outcomes** | I76, I77, I78, I79, I81, I82, I97, I99, I111; hunches H71, H74 | A session each; I76-I78 expensive in compute; I97 needs a data check first | skill-over-expected's build |
| **M. Context's next build** | I92, I93, I110, I112 | A session each; the CEO, 2026-11-22: "No split idea for now" on I110 and I112 | context-retro's next version |
| **B. Misses after a change, fixed inside an expert** | I4, I5, I9, I10, I11, I41, I54, I55, I56, I68 | A session each, inside that expert's next build | team-efficiency, participation, pace, crude-forecaster |
| **C. Ranges** | I1, I14, I42, I52, I85 | One session together (one coverage tool) | `pcf.validation`, then each expert |
| **G. Playing time** | I15, I16, I49, I51 | One session | participation's next build |
| **H. Coaches and schemes** | I21, I23, I25, I28, I71, I86, I88 | One session | schemes-v2's next look |
| **F. Fatigue** | I29, I30, I50 | A project | injury-fatigue |
| **J. Tooling, not bets** | I45, I62, I64, I66, I69, I72 | Done when a build next touches the harness | the build that needs it |
| **K. Wait for a live season** | I6, I8 | Nothing until 2026 ends | after the season |
| **L. Parked** | I20 (graduated, the CEO's answer below), I31, I32, I43, I57, I96, I104 | | their projects |

**What the sort says:** 13 of the 70 can run now (A and D). 36 wait for a build of an existing expert (B, E, G, H, M), so the backlog shrinks mostly when builds happen, not at retros. Group D is the one that should have shrunk since retro 2 and didn't: it was sorted as "one session" and no session picked it up.

**Open hunches (the CEO's to close):** H5 (strength is conditional), H6 (consistent measures predict other outcomes), H18 (schemes predict who teams pursue), all open since retro 1; H71 (the latent space of 22) and H74 (other experts as confounders), open since VOE's kickoff with no odds asked.

### Waiting on the CEO (asked 2026-11-23)

1. H71 and H74: odds now (they're untested, so they count as before the test), or park them with VOE.
2. H5, H6, H18: keep open, or close as not tested.
3. I20 (the CEO's consistency discovery): graduate it, since `CONSISTENCY.md`, the findings table and skill-over-expected's "whose trait is it?" now do what it asked?
4. For step 7: what in the last week's way of working helped, and what wasted time.

**The CEO's answers (2026-11-23):** "H71; 30% h74; 40%. H5, h6, and h18 keep them open. I20 yes graduated." On the workflow: "I think our current workflow is good. I like splitting my work/input between strategy and vision where I think thoughtfully. Then I let you build on your own and give me updates in the build and work chat."

- H71 30% and H74 40% are in HUNCHES.md, beside Claude's numbers from retro 2 (25% and 35%). They count as before the test: neither has been tested.
- H5, H6 and H18 stay open.
- I20 is graduated. **69 ideas are open.**

### 2. How the predictions scored ([`retro/explore/retro3_calibration.py`](retro/explore/retro3_calibration.py), output [`.txt`](retro/explore/retro3_calibration.txt))

**What's scored:** every bet written before its test since retro 2 that now has a result. H84 and I94 are left out (unclear), and so are bets the tests never answered. "Held in part" counts as held. The Brier score is the average squared gap between the odds and what happened: 0 is perfect, and always saying 50% scores 0.250.

**The CEO's first number: 14 hunches (H78 to H92 without H84), 7 held.**

| | Bets | Held | Average odds | Brier |
|---|---|---|---|---|
| **Retro 3: all** | 14 | 7 (50%) | 53% | **0.177** |
| Football claims | 8 | **7 (88%)** | 60% | |
| Methods | 6 | **0 (0%)** | 43% | |
| Retro 2, for comparison | 16 | 10 (62%) | 62% | 0.249 |

- **The CEO's calibration improved a lot:** 0.249 to 0.177. At retro 2 the CEO's odds did no better than a coin; now they clearly do.
- **The whole error is in one place: claims are under-bet, methods over-bet.** Claims came true 88% of the time at average odds of 60%. Methods came true 0% of the time at 43%.
- **The running total over both retros:** claims 15 of 18 held, methods 2 of 12.

**Claude, on the CEO's claim as worded (W6, first used this round): 14 bets, 6 held, average odds 39%, Brier 0.114.** Claude's numbers sat lower on methods (16% against the CEO's 43%) and about level on claims (57% against 60%). Most of Claude's edge is the methods, where Claude bets second, after seeing the design.

**Claude's side bets and ideas: 29 bets, 10 held (34%) at average odds of 52%. Brier 0.260, worse than a coin.**

| Claude's stated odds | Bets | Came true |
|---|---|---|
| 0 to 35% | 5 | 40% |
| 35 to 55% | 8 | 25% |
| **55 to 75%** | **13** | **23%** |
| 75% and up | 3 | 100% |

- **Claude was badly overconfident on its narrower bets in the 55 to 75% band** (3 of 13 came true). At retro 2 that band was right (9 of 12).
- **What the misses share:** most were bets on *how big* or *how precise* something would be once it was real: movers keeping 75%+ (14% kept), a weighting raising the fit (+0.02), the gap halving (44%), the 200-400 gap halving, time to throw being the QB's (it is partly the offense's). Claude got the direction right and the size too generous.
- **Lesson for Claude:** a side bet about size should start nearer 40% than 60%. Retro 3's new predictions (step 5) apply it.

### 3. The quick groups, run (2026-11-23, discovery only; scripts in `retro/explore/retro3_*.py`)

**Group A:**

| Idea | Result | Claude's odds, scored |
|---|---|---|
| I87, the total after an in-season QB change | **No edge.** The total is 0.57 points too high in games 1-4 after (-1.39 to +0.24), and the under wins 49.7%. With I83, the line prices a QB change on both the spread and the total | 45% that it's 1+ point too high: failed. 20% for an edge: right to be low |
| I91, the pass rushers' forecast | **It was the role.** Across outside linebackers, pressures add +15.1% to next season's sacks. Within rushers they add +0.8% (-4.4 to +5.5), and past sacks forecast nothing there either | 65% that the gain falls under half: held. 75% that it stays above zero: failed (the interval spans zero) |
| I98, the sorting test for VOE | **Closed without a run.** The movers' repeat already answers it (0.08 against stayers' 0.27), and here the test is confounded, because good teams sign genuinely good players | Not scored |
| I103, trees for opportunity-quality's longer horizons | **Moved to the build chat.** It needs harness runs inside a built expert | |

**Group D (nine yardstick inputs) goes to the build chat as one batch.** Each input is a new feature put through `score_input`, which is a build session's work, not a retro's. Retro 2 sorted it as "one session" and no session picked it up. W7 below is the fix. The batch's brief:
- **Run:** I48, I58, I59, I60, I61, I67, I70, I75, I84, and the new I114.
- **The rule for each:** it beats its shuffled copies and its interval clears zero, beside participation, as I69's rule says. The 2025 vault stays out.
- **Odds:** each idea's own row in IDEAS.md, written before this retro. Step 5 updates I84 and I59.

**The backlog after this:** 69 open, less I87, I91 and I98 (closed), plus I113 and I114 (step 5). **68 open.**

### 4. The patterns, updated

| # | Pattern | New for it | New against it, or its limit |
|---|---|---|---|
| P1 | "This habit is real, and it belongs to X" | H82 (sacks are the QB's, as pressure to sack), H83 (broken tackles are the runner's), H81 (coverage traits are weak but travel), I89 (throw depth is the QB's and the receivers'; time to throw is partly the QB's) | Narrowed again by P11: much of what travels is the role, not the skill |
| P4 | **Cleverer methods tie the simple version, or lose** | **The strongest pattern in the record.** H85 (diffusion, worse on all 11 outcomes), H89 (success), H90 (predictable plays), H91 (replacement level), H92 (a net and interactions), I95. The CEO's methods since retro 2: 0 of 6; over both retros: 2 of 12 | None. The one exception is a method that brings new information (H86: conditioning on the real pressure), which is really a claim about data |
| P5 | The gains are where history is stale or blind | H78's who-is-left (+6.8%); the blame split | **Limit: the market already sees the obvious changes** (I83, I87: the line prices a QB change on spread and total). Our edge from P5 is for players and props, not for the game line |
| P7 | Real is not the same as useful | H79, H80, H81, H83 are all real, and none was tested as a forecast; H86 is real but not a forecast; F43 (season over-expected priors don't pay) | I80 paid more than expected (+4%) |
| P9 | Volume carries player forecasts | I80: expected yards, which is volume weighted by where the chances happen, add 4% beside participation | |
| P10 | On-field value is the team's, except at QB | VOE's fourth and fifth looks: no outcome, reference, weighting or model makes a non-QB's plus-minus his own | |
| **P11 (new)** | **Role first: much of what repeats and travels is the player's role, not his skill** | I91 (a rusher's 15.1% was knowing who rushes), H80 (the outside linebacker's 97% was role), H79 (plain catch rate repeats more than catches over expected because it holds his role), H84 (measuring over the situation adds nothing: the situation he's put in is his role), H78 (who is in the backfield, not how good) | Not every trait: after-pressure handling is the QB's skill (F33, F40). Role is volume's cousin (P9): both say "what he's asked to do" carries more than "how well" |
| **P12 (new)** | **Before the snap, context explains little whatever the method; facts from after the snap explain a lot** | H84 and context-v2 (the situation explains 1 to 9% of an outcome), H85 (a bigger model doesn't raise it), H86 (given the real pressure, sack loss falls 31%), F41 | It's for retrospective experts (blame, credit) and never for forecasts before kickoff. It fits Claude's I99 and I111: credit each player on what happened at his job |

**What the patterns say to do:** read every player measure within his role before calling it skill (P11), and give player credit from after-snap facts (P12). Expect methods alone to tie (P4), so a method is worth a look only when it brings new information. The game line already knows about changes (P5's limit), so the betting edge has to come from props and player rates, where P9 and P11 live.

### 5. New ideas and predictions

**Two new ideas, as Claude's** (in IDEAS.md with their odds; Claude's size bets now start nearer 40%, as step 2 says):

| # | Idea | The bet | Claude's odds |
|---|---|---|---|
| I113 | **A role table:** for every player-season, his role in a few numbers (a rusher's rush share; a receiver's slot, wide or inline share and his depth; a back's share of his backfield), as the standard input every skill measure is read within (P11) | At least half of skill-over-expected's 14 measures repeat less once role is held | **65%** for half or more; size: the median repeat falls 0.05 or more, 40% |
| I114 | **The betting lines as yardstick inputs:** the spread and total known before kickoff, in the crude forecaster's team yards and the players' yards (P5's limit turned around: if the line knows, use it) | Team yards gained and allowed: the total and the spread add 2%+ of the remaining error | **75%** for team yards; 40% for players' yards (participation and expected yards already carry the volume) |

**Predictions moved by this retro:**

| Bet | Was | Now | Why |
|---|---|---|---|
| H71, the latent space of 22 (Claude's number) | 25% | **20%** | P4: methods 0 of 6 since retro 2. The CEO's is 30% |
| H74, other experts as confounders | 35% | **30%** | P12: the context explains little before the snap, so matching on it adds little. The CEO's is 40% |
| I84, running backs: the new backfield's split wins or ties | 65% | **75%** | H78: who is left in the backfield beats the old habit (+6.8%) |
| I86, the backfield split is the coach's | 55% | **35%** | H78 again: the coach's past split lost to who is in the room |
| I59, a pass-heavy team's receivers score more | 35% | **30%** | P9 and P11: volume and role carry it |
| I76 to I78, the causal player-value methods | open, as forecasts | **20% each to beat the plain version as forecasts** | P4, P10. They're still worth running for the question they answer: how much is the player's |

Retro 1's and retro 2's predictions for the other open ideas, and for H5, H6 and H18, stand.

### 6. The findings table

- **F49 (I91):** an outside linebacker's pressures forecast next season's sacks only because they say who rushes.
- **F50 (I87):** the closing total prices an in-season QB change, as the spread does.
- **"Use and ignore" now has a VOE row** (use the lasso for team values and a QB's plus-minus; ignore any non-QB's plus-minus as his own, and F46 to F48's methods). The pass rushers' and teams' rows now cite F49 and F50.
- **Still to do:** the first full fill, every project finished before retro 2. FINDINGS.md has said so since 2026-11-20.

### 7. Workflow changes, proposed (the CEO accepts, edits or rejects)

**How retro 2's accepted changes worked:**

| Change | How it went |
|---|---|
| W1, the obvious-input check | Worked. It's what made I91 visible: the obvious input for a rusher's pressures is whether he rushes |
| W3, odds with the hunch | Kept: all 15 hunches since retro 2 had the CEO's odds before the test. H71 and H74 got theirs today |
| W4, a backlog read at each exploration | Partly: I90, I94 and I95 were checked in context-v2, but group D sat untouched |
| W5, the findings table | Built and used (F1 to F50). The first full fill is still owed |
| W6, Claude's number on the exact claim first | Used on all 15. It shows the gap is in methods: on claims Claude's odds and the CEO's were about level |
| The sorted backlog | It shrinks when builds happen: 36 of 66 ideas wait for a build |

**Proposed now:**

| # | Change | Why |
|---|---|---|
| W7 | **Quick work that needs new features or harness runs goes to the build chat as a named batch,** with a short brief in RETRO.md, and is not left in the retro | Group D sat for a retro cycle. It's build work, and the CEO's split is strategy here, builds there (the CEO, 2026-11-23: "I let you build on your own and give me updates in the build and work chat") |
| W8 | **A stop rule for method looks:** when two looks in a row fail on one expert's data with methods alone, the next look must change the data or the outcome | VOE had five looks. The last two were methods on the same plays and failed as P4 predicted; the ideas that change the data (I97, I99) waited behind them. The CEO can still overrule it for any one look |
| W9 | **An idea with a result leaves "Open" in the same commit as its result** | 19 closed rows had piled up under Open, so the backlog looked like 94 when it was 75 |

**The CEO's decisions (2026-11-23):** "w7; approved. w8; declined. w9; approved."

| # | Decision | Where |
|---|---|---|
| W7 | **Accepted** | `CLAUDE.md`, the retro's step 3 |
| W8 | **Declined.** No stop rule: a method look can follow two failed method looks on the same data. Claude still states its odds first, and P4 stays in its numbers | |
| W9 | **Accepted** | `CLAUDE.md`, "The hunch scoreboard" (ideas) |

### The buckets after step 3, and what blocks each (the CEO's question, 2026-11-23)

> The CEO, 2026-11-23: "Can you tell me the buckets for backlog open ideas? What is stopping each bucket and which buckets are most appropriate for a retro analysis; which buckets need a build?"

68 open ideas. Group A (quick, run in the retro) is now empty.

| Bucket | Ideas | What's stopping it | Needs |
|---|---|---|---|
| **D. Yardstick inputs** | I48, I59, I60, I67, I70, I75, I84, I114 (8; I58 and I61 moved to td-expert's build) | Nothing but scheduling: each is a new feature run through `score_input` | **A build-chat batch: the CEO's pick, 2026-11-23** ([brief](crude-forecaster/YARDSTICK_BATCH.md)) |
| **E. Player value on lower-noise outcomes** | I76, I77, I78, I79, I81, I82, I97, I99, I111, I113 (10); hunches H71, H74 | skill-over-expected's build hasn't started (brief agreed 2026-11-20). I76 to I78 are heavy in compute; I97 needs a data check first (are there enough quasi-random absences?) | **A build** (skill-over-expected) |
| **B. Misses after a change** | I4, I5, I9, I10, I11, I41, I54, I55, I56, I68 (10) | They live in experts that are done (team-efficiency, participation, pace, crude-forecaster), and none has a next version scheduled | **Builds**, each inside its expert's next version |
| **H. Coaches and schemes** | I21, I23, I25, I28, I71, I86, I88 (7) | schemes-v2 is done, and no next look is scheduled. I23 and I25 already have first looks | **Mixed:** I23, I25 and I28 are discovery checks on tables we have (retro-sized); the rest need schemes-v2's next look |
| **J. Tooling** | I45, I62, I64, I66, I69, I72 (6) | Not bets: they're fixes to the harness or a model, done when a build next touches it | **A build** that needs them |
| **L. Parked** | I31, I32, I43, I57, I96, I104 (6) | Their projects don't exist yet (futures, roles-archetypes, the game simulator), or the CEO said wait (I104) | **Their project's kickoff** |
| **C. Ranges** | I1, I14, I42, I52, I85 (5) | No shared coverage tool in `pcf.validation` yet | **A build** (one tool, then each expert) |
| **G. Playing time** | I15, I16, I49, I51 (4) | participation's next build isn't scheduled | **A build** (participation) |
| **M. Context's next version** | I92, I93, I110, I112 (4) | The CEO, 2026-11-22: "No split idea for now" (I110, I112). I92 has no free data source, so it's a session; I93 needs a kickoff | **A build**, when the CEO lifts the hold |
| **F. Fatigue** | I29, I30, I50 (3) | injury-fatigue is still an idea in the registry | **A project kickoff** (strategy chat), then a build |
| **K. Wait for a live season** | I6, I8 (2) | The 2026 season has to finish (January 2027) | **A retro**, after the season: both are quick checks against ECR |
| **N. Inside a built expert** | I103 (1) | Harness runs inside opportunity-quality | **A build** (opportunity-quality's next version) |

**Retro-sized** (discovery on data we have, no package code): K after the season, I23, I25 and I28 in H, and I97's data check in E. That's 6 of 68.
**Build-sized:** the other 62. **The backlog now shrinks only when builds are scheduled.** Three builds would clear about half of it: the yardstick batch (D, 10), skill-over-expected (E, 10) and participation's next version (G plus B's participation rows I9, I10, I11 and I55: 8).

**The CEO's pick, 2026-11-23:** "Ok, the build chat should do the yardstick batch, d." The brief is [`crude-forecaster/YARDSTICK_BATCH.md`](crude-forecaster/YARDSTICK_BATCH.md). Writing it, Claude made three calls for the CEO's veto:
- **I58 and I61 leave the batch for `td-expert`'s build.** They're about touchdowns, and the yardstick is yards only, so the batch runs 8 ideas.
- **I48 is scored in yards**, not fantasy points.
- **I114 needs its timing settled first.** The schedule's lines count as known at kickoff, after the yardstick's Saturday moment. The batch reports the kickoff line as a ceiling and the earlier lines (ESPN openers from 2022) as the honest number.

### The case against this retro

- **The claim-or-method sort is Claude's,** made after the results (W2 was rejected). H86 and H87 could be read as methods and H88 as a claim. Moving them changes the counts (claims 7 of 8 could become 5 of 6; methods 0 of 6 could become 2 of 8), but not the gap.
- **The CEO's methods since retro 2 were all on exploratory or parked projects** (VOE, context-v2), where P4 was already expected to bite. That's part of why 0 of 6 looks so stark.
- **I91 rests on 164 rusher seasons,** so "+0.8%, spanning zero" can't rule out a real gain of 3 to 5%.
- **I98 was closed by argument, not by a run.** A run with a prior-season control could have been less ambiguous than the argument says.
- **P11 and P12 are fitted after the fact** on a few projects (skill-over-expected and context-v2 supply most of both). They are hypotheses until I113 and the build batch predict something in advance.


---

## Retro 2 (2026-11-20)

Read: hunches H50 to H77, ideas I46 to I79, and the five projects since retro 1: `crude-forecaster` (done), `opportunity-quality` (explored), `context-live` (done), `td-expert` (explored), `voe` (paused). Scoring: `retro/explore/retro2_calibration.py` and `.txt` (each bet as a row, its odds and whether it came true).

### 1. How the predictions scored

**Retro 1's predictions:** about 45 were written; **one has a result** (I47, high, held). Every other idea in retro 1's table is still open. The backlog check stopped after I47, and the open list grew from 32 to 60 ideas. That is a finding about the workflow (W4 below), not about football.

**The CEO's odds.** 16 hunches had odds written before their test. Left out: six whose odds came after the result (H58, H61, H62, H64, H65, H66), two unclear verdicts (H53, H63), H76 (odds not asked, Claude's slip), and the open ones (H71, H74, H77). "Held in part" counts as held.

| The CEO's confidence | Bets | Held | Which |
|---|---|---|---|
| 25 to 30% | 2 | 1 (50%) | H57 held, H60 failed |
| 40 to 50% | 3 | 2 (67%) | H54, H67 held; H68 failed |
| 60 to 70% | 5 | 2 (40%) | H50, H55 held; H52, H70, H73 failed |
| 75 to 80% | 4 | 4 (100%) | H51, H56, H59, H69 |
| 90% | 2 | 1 (50%) | H75 held in part; H72 failed |
| **All** | **16** | **10 (62%)**, at an average confidence of 62% | |

**The same 16 bets, the CEO's odds against Claude's** (Claude's number for the CEO's own claim, from the "Claude expected" column). A Brier score is the average squared gap between the odds and what happened: 0 is perfect, 0.25 is a coin flip.

| | Bets | Held | The CEO's average confidence | Claude's | The CEO's Brier score | Claude's |
|---|---|---|---|---|---|---|
| **Football claims** (what is true) | 10 | **8 (80%)** | 58% | 60% | 0.229 | 0.101 |
| **Methods** (how to measure it) | 6 | **2 (33%)** | 68% | 49% | 0.282 | 0.215 |
| All | 16 | 10 | 62% | 56% | 0.249 | 0.143 |

Claims: H50, H51, H52, H54, H55, H56, H57, H59, H67, H68. Methods: H60, H69, H70, H72, H73, H75 (Claude's sort; W2 would make it the CEO's).

- **In plain words: your football claims are better than your odds say** (8 of 10 held at 58%), **and your odds on methods run too high** (2 of 6 at 68%). Both of your 90% bets were methods (H72 in-game injuries, H75 the VOE model with sums). Retro 1 said claims pay more often than methods; this is the first time it shows in the odds themselves.
- Your 75 to 80% band went 4 for 4, and all four were "this is consistent" claims (H51, H56, H59, H69). That's P1 again.
- Claude's number was closer on 12 of 16. **That is partly position, not skill:** Claude writes after hearing the hunch, after seeing the data's shape, and designs the test that settles both bets.

**Claude's own 47 bets** (every probability in the "Claude expected" columns of H50 to H75 and the ideas I47 to I74 that have results): Brier 0.169, against 0.244 for always saying the base rate.

| Claude's confidence | Bets | Came true |
|---|---|---|
| 5 to 30% | 14 | 1 (7%) |
| 35 to 50% | 10 | 2 (20%) |
| 60 to 70% | 12 | 9 (75%) |
| 80 to 85% | 7 | 4 (57%): over-confident (H66a players repeat 0.5+, H68a red-zone chances in the top three, H72a a QB leaving mid-game shows a drop) |
| 90 to 97% | 4 | 4 (100%) |

Claude's low bets came true less often than stated, and the 80 to 85% band is the weak spot. Most of Claude's bets are "the usual way wins", which is usually right and is also the cheap bet to make.

**Sizes.** The CEO gave few. They ran small for volume (H51: "about 50%" of the explained variance from yards; it was 90 to 99%) and about ten times too large for situational and player effects (H63: 10% of rushing yards' error, it was 0.8%; H66: 10 points of success rate, it was 0.84). Claude's ran large for player effects too (H66: 1 to 2 points), and stated I47's size in a unit that couldn't be checked.

### 2. The backlog check (proposed; the CEO picks, as at retro 1)

Open ideas that cost under an hour, highest confidence first, with how each bears on the next cousin:

| Idea | Claude's odds (retro 1) | Cost | Why now |
|---|---|---|---|
| I53 which usage rates travel with a mover | high (target depth) | under an hour | The first rows of the per-position map (I79) |
| I44 clutch as a trait | high that it fails | under an hour | A "repeats or not" test, the map's kind of question |
| I21 stayers for coaches | high | about an hour | A difference in differences: the causal kind the CEO asked about |
| I17 a final-week share in playoff forecasts | high | under an hour | No link to the cousin; cheap and high-confidence |
| I14 ranges widen with swing | high | under an hour | No link; cheap |

Not under an hour: I4 and I55 (they need the harness). I26 and I27 need the 2025 vault, which is spent once.

### 3. The patterns, updated

| # | Pattern | New for it | New against it, or its limit |
|---|---|---|---|
| P1 | "This habit is real, and it belongs to X" | H55 (boom-or-bust repeats for backs and receivers), H59 (expected points 0.84 week to week), H57 (a mover keeps most of his role), H67 (touchdown tendencies are the team's) | **Narrowed:** it holds for what a player *does* (usage, habits, role), not for how well his team does while he plays (P10). H62 failed |
| P2 | "A matters only against B" | H65 (both sides' calls add up, nothing extra from the combination, on single plays too), H60 (scheme fit) | None. It now holds at play level as well, which retro 1 had as its exception |
| P3 | Don't throw plays away | No new test | |
| P4 | Cleverer methods tie the simple version | The small MLP did worse than the lasso; VOE's slots added nothing over the plus-minus sum; I74's prior barely moved values; H76 gave identical values; H60 | None |
| P5 | The gains are where history is stale or blind | I47 held (three experts biased after a change); I75 (the share of plays by new players: +4.6% offense, +6.6% defense); whole games missed (QB −0.049 EPA a play); participation first on all 9 player tables (H50) | H72: absence within a game showed nothing |
| P6 | Fatigue shows in who is on the field | No new test | |
| P7 | Real is not the same as useful | The strongest gain of any pattern: H55, H56 (goal-line chances worth 3+ points, nothing beyond counts), H58 (tight ends only), H66 (real, a tenth of the size), H68 | H61: efficiency did add +0.94% |
| P8 | Small exploration gains shrink in the build | context-live: rushing 2.5% became 1.2%, the box count 0.8% became 0.23 points, H66 0.84 became 0.7 | H50 held in the build |
| **P9 (new)** | **Volume carries player forecasts.** Who plays and how often explains nearly all of what can be forecast about a player's yards and points; efficiency adds under 1% | H51 (yards-only inputs keep 90 to 99%), H50 (participation first on all 9 player tables), H53 (attempts +13.6 to 29%, yards per attempt +0.4 to 2.7%), H56, H68 | H61 (+0.94%: efficiency earns opportunity), H54 (recent form, small). The limit: tested on totals (yards, fantasy points), not on rates, which some props bet on |
| **P10 (new)** | **On-field value belongs to the team, except at QB** | H69 (a mover's plus-minus repeats 0.07, a QB's 0.40, QBs carry +13.9% of a team's next offense), H70, H72, H75, I74, H76; earlier H27, H31; a whole game without the main QB costs 3 to 4 times what any other starter does | Usage travels (H36, H57). Untested: outcomes with less luck than EPA, which is exactly H77 |

**What the patterns say about the next cousin, before it starts:**
- **P10:** it works where one player owns the outcome (a pass rusher's pressure, a QB's completion) and struggles where a unit shares it (a lineman's pressure allowed, a runner's yards, which belong partly to his blockers).
- **P9:** even where it's real, it will forecast fantasy points mostly through volume. Its worth is rankings, the per-position map (I79) and rate-based props, more than the fantasy middle.
- **P4:** the causal methods (I76 to I78) will tie the plain version as forecasts. They are worth running for the questions they answer (how much is the player, how much the team), not for accuracy.

### 4. New ideas and predictions

New, as Claude's, each with its odds in [IDEAS.md](IDEAS.md): **I76** (the movers model, from labor economics: the player's part and the team's part), **I77** (double machine learning for rotating players), **I78** (synthetic control for long absences), **I79** (the per-position map of what to use and what to ignore: the CEO's idea, logged as an idea because it is a view to build, not a football bet).

The open hunches:

| Hunch | Claude expects | Confidence |
|---|---|---|
| H77 lower-noise outcomes show player value | Holds for pass rushers and QBs, fails for runners and for linemen credited one by one (P10) | 80% pass rushers, 70% QBs, 30% runners (the row's numbers) |
| H71 the latent space of 22 | Ties the plus-minus sums on EPA; more use as an input to other experts | 25% it adds 0.2%+ of a play |
| H74 other experts as confounders | Ties context-live on outcomes; helps as a control in I77 | 35%, 60% |
| H5, H6, H18 | Retro 1's predictions stand | |

Retro 1's predictions for the older ideas stand. One moves: **I59** (a pass-heavy team's receivers score more than their numbers say) from 45% to 35%, by P9.

### 5. Workflow changes, proposed (the CEO accepts, edits or rejects)

**How retro 1's accepted changes worked:**

| Change | How it went |
|---|---|
| Odds before every test | Mostly kept: 16 of 27 hunches since were scorable. It slipped when a hunch came in the same message that asked for a run (six odds given after the result; H76 with none) |
| The noise ceiling first | Worked: VOE's room (about 0.4% of a play) was known before anything was built on it |
| The crude forecaster | Built; it scored H50 to H55 on one yardstick |
| Strategy chat apart from builds | Working: context-live and crude-forecaster were built in their own sessions |
| The change lens | In the miss report (decision 0035) |
| Real? and pays? | Used on every row; it is what made P7 and P10 visible |

**Proposed now:**

| # | Change | Why |
|---|---|---|
| W1 | **The obvious-input check** (from retro 1, still undecided): every new trait is tested beside the one input most likely to carry it already, before a build is planned | H56 and H68 were volume in disguise; VOE's roster gain was partly the share of plays by new players, found only in the second look (I75) |
| W2 | **Tag each hunch as a claim or a method** (from retro 1, still undecided), by the CEO when it's made | It is this retro's biggest finding, and Claude had to sort the rows by hand after the fact |
| W3 | **Odds in the same reply that records a hunch, and no test in that reply** | H76's slip, the six after-the-fact odds, and H71 and H74 never asked |
| W4 | **One backlog idea per exploration:** every exploration also checks one open idea that touches its data | The open list doubled (32 to 60) while one idea was checked |
| W5 | **The per-position map as a standing view** in CONSISTENCY.md (I79), updated at every project's done step | The CEO's direction: "tell them exactly what they need to look at" |
| W6 | **Claude states its number for the CEO's exact claim first,** then any side bets | So the scoreboard compares us on the same event without anyone picking the closest number later |

**The CEO's answers (2026-11-20):**

On the claims-versus-methods result: "I think it kind of makes sense that my methods don't always hold true. I don't have like perfect knowledge of data science or like data science techniques or methodologies. So really like a lot of my stuff is pretty aspirational when I talk about methods. But I think also when I'm talking about methods, I'm more so talking about like maybe pushing you to try different techniques instead of just a really simple and basic one, because I think a really simple basic one almost always does pretty well ... But when I'm talking about football, it's really just like I'm kind of just like describing, you know, simple patterns that I've noticed or that I've heard people talk about ... If we apply those football theories to data, what do we expect to find? And that's really all I'm doing."

| # | Decision | The CEO's words | Where |
|---|---|---|---|
| W1 | **Accepted** | "testing each new trait beside its most obvious input, I think that's totally fine. I think that's good. We can do that." | `CLAUDE.md`, lifecycle step 2 |
| W2 | **Rejected** | "I don't want to tag each hunch as a claim or a method. I think that's too tedious." Claude sorts them at each retro, and says so | |
| W3 | **Edited:** odds stay with the hunch; when something said wasn't clearly a hunch, the CEO may add odds afterwards, marked and scored apart | "I think we mostly try to keep the odds with the hunches. I try to do that too, but it's not perfect. So sometimes I might say a hunch, but it didn't really like come across as a hunch, or I might be saying just my knowledge and it might come across as a hunch. So I think like I can apply retroactive odds. I'll try and be like as honest as possible." | `CLAUDE.md`, "Every bet states its odds first" |
| W4 | **Edited:** every exploration starts with a quick read of the backlog; it checks an idea only when one fits | "I think the explorations don't need to check a backlog idea. I think it should be practiced, at least at the very minimum, look at the backlog ideas, because those can really pile up ... if it fits perfectly within this expiration, then boom, that's great, let's do it. But it doesn't have to." | `CLAUDE.md`, lifecycle step 2 |
| W5, W6 | **Asked again, in plainer words** | "I don't know what W5 means ... Also, I don't know what W6 means" | Answered in section 7 |

H77's odds came in the same message, before any test: 70% for runners and defensive linemen (HUNCHES.md). That is the opposite end from Claude's 30% for runners. The next cousin settles it.

On `line-play` and `qb-talent`: "we can keep it more general than the line play and the QB talent, so this can feed into the line play and the QB talent." `skill-over-expected` stays general and feeds both (registry).

### 6. The idea review, before the merge (the CEO's ask)

The CEO, 2026-11-20: "before you merge Retro 2, I would like you to kind of do another review of the ideas and try and look at, like, okay, which ones held, which ones failed, and try and come up with 3 or 4 new ideas that we haven't tried that you think are, you know, that balance aspiration and integrity and validity, and, you know, give your odds."

**The record of the 83 ideas:** 23 have a result; the other 60 are open, three of them with a first look.

| | Ideas | What they have in common |
|---|---|---|
| **Held** (8) | I2, I13 (partly), I19, I33, I36, I38, I47, I73 (in part) | All but one are about **what history can't see yet** (P5): who changed, who is missing, what a team is playing for. I33 (the noise ceiling) is measurement hygiene |
| **Failed** (10) | I3, I22, I24, I34, I35, I37, I40, I63, I65, I74 | **Cleverer methods** (I34 luck-stripping, I35 stacking, I37, I40, I74: P4), **fit and matchups** (I22, I24: P2), and **team calls as a trait** (I65) |
| **Unclear** (5) | I1, I23, I25, I26, I69 (partly tested) | Mostly too few rows. Beside them, first looks only: I5, I9, I41 (the bias is still there) |

Claude's ideas follow the same split as the CEO's hunches: claims about where history is blind pay; new ways to weigh the same data tie. The backlog's open ideas lean the wrong way: about half are method or matchup ideas (I7, I12, I15, I16, I26, I27, I32, I39, I44, ...), which the record says will mostly tie.

**Four new ideas, from safe to long shot** (each in IDEAS.md with its test):

| # | Idea | The bet | Claude's odds | If it works |
|---|---|---|---|---|
| I80 | **Where a player's chances come from, in the yardstick**: opportunity-quality's expected points per game beside participation | Safe: volume weighted by where the chances happen (P9), and it repeats 0.84 | **85%** it adds to receiving yards; size 1 to 3% | A steady gain on the player forecasts that matter most for fantasy |
| I81 | **Linemen's absences measured on pressure, not EPA** | Middle: a lower-noise outcome on the natural experiment that already half-worked (I73) | **75%** for offensive linemen; 55% defensive; 35% that the size follows the player | The first per-lineman value with a natural experiment behind it |
| I82 | **What the coaches see**: snaps that rise or fall more than production explains, as a read of skill | Long shot: coaches watch film and practice; their choices may carry it | **25%** | Borrowed private information on rookies and backups, where our own numbers are thinnest |
| I83 | **Does the closing line share our blind spots after a change?** | Longest shot: I47's biases, checked against the market's spread | **15%** for an edge against the spread; 60% the line shows no bias | The first route to beating the closing line, PCF's first success test |

The case against the four: I80 may be past targets in disguise (P7, now checked first by W1). I81 has two seasons of expectations, so wide intervals. I82's signal may be the same box score the coaches read. I83 tests many games for a small edge, and the market has priced coaching and QB changes for decades.

### 7. The CEO's answers after the review (2026-11-20)

**W5, accepted and widened into a findings table.** The CEO: "I think W5 is pretty smart. I think having some sort of consolidation of information is definitely the way to go ... we're almost like running an organization in a way, like ... a lab, like we're doing a bunch of research, and we're having a bunch of findings, and we're almost like we're writing papers ... and it's all like gobbled up, and some is over here, some more is over there. It's not all in the same spot ... So I think things need to aggregate, just like it needs to be hierarchical, or else you and I will basically miss the findings ... that's my idea for, at least with the modeling, how we have like level 1, level 2, level 3, level 4 ... we're taking super complex raw data, and we're compressing it and expressing it and compressing it and expressing it over and over until we get one final answer that we can use confidently ... And I think the same applies for the findings ... for every position or for a team or for a season, we need to be able to say like, hey, this feature, it works. Oh, this other feature does not work. Oh, this feature is able to predict from here to here to here, but not over there. So it's almost like we would need like a table, like it would be like a meta table that talks about results and says, okay, like here's a feature. What's the granularity? Like how consistent is it? Like how predictive is it? What positions does it affect? What study did it come from? What idea did it come from? What hunch did it come from? All that kind of stuff ... I don't think we need to do it like that, but something like that." The design is Claude's call ("if you think that is the best way to do it, then that's how we should do it"). It becomes `projects/FINDINGS.md`, the top of the findings hierarchy (CLAUDE.md, "The findings table"); the first fill is a next step.

**W6, accepted.** "Sure, we can move forward with W6" (the voice transcript reads "W62"). Claude's first number beside a hunch is for the CEO's exact claim (CLAUDE.md, "Every bet states its odds first").

**The four new ideas.** "I think definitely linemen miss games measured on pressure instead of EPA. That's smart. I think ... idea 83 is the most intriguing because that would like right away give us some really good bets to take, but I don't know if ... it's actually going to be real or manipulatable. So out of the four ideas that you gave, they're all cool, but ... none of them really stick out at me as like we should go at the most." No CEO odds on I80 to I83.

**A new first step for every retro: sort the backlog.** "60, that's really surprising. I'm very surprised we still have 60 after all these things that we've been doing ... every time we do net retro analysis, we should look at all of the open-ended ideas and we should group them, cluster them and say, okay, these ones are really easy to do. Oh, these ones are a little bit harder to do, and these ones are, very computationally expensive. And then, okay, well, let's not do the computationally expensive ones right now, but let's group up the other ones and say, okay, well, these ones all fit under this project, and we can do them basically simultaneously ... I think that should honestly be the first step of a retro analysis is like do do the backlog of ideas because we just can't have that many ideas. Like what's the point of a retro analysis if we don't have this data to work from? ... If we always do this, we're always improving, then we'll make a good product." Written into CLAUDE.md, "The retro", as step 1. Retro 2's own sort (the 60 open ideas) is still to do; it replaces the five-idea check proposed in section 2.

**The merge:** "you have my approval to merge both. So I think it's all good to go." `pcf/voe` and `pcf/retro-2` merged into `main` the same day.

### 8. The backlog, sorted and a first batch run (2026-11-20, after the merge)

The CEO, 2026-11-20: "keep the findings table to just settled stuff ... I think for the ideas are mostly for you. I think it's good for you as Claude to like look for ideas and then label them, test them, and close them on your own, because it's a lot of them are pretty technical. For the hunches, you can ask me. We can keep that more my side ... You have authority with the ideas, but I still want to learn about the ideas ... I think for idea 83, the betting line idea, I think there's probably a 10% chance that holds. Well, maybe 15 ... I'd like it if you started with a backlog right now, sort the ideas, figure out which ones are pretty similar to each other, which ones are not too expensive to do, and then go ahead and figure out those ideas, log them in the findings ... Make 5 more, because now you have more data to look from." Written into CLAUDE.md ("The hunch scoreboard", "The findings table").

**The sort.** The 60 open ideas, by what they need and what they cost:

| Group | Ideas | Cost | Where it runs |
|---|---|---|---|
| **A. Quick, data in hand: run now** | I16 (step 1), I17, I44, I46 (final week), I53, I83 | Under an hour each | This batch (below) |
| **B. Misses after a change, fixed inside an expert** | I4, I5, I9, I10, I11, I41, I54, I55, I56, I68 | A session each, inside that expert's next build | team-efficiency, participation, pace, the lasso, crude-forecaster |
| **C. Ranges** | I14, I42, I52, I85 | One session together (one coverage tool) | `pcf.validation`, then each expert |
| **D. Yardstick inputs** | I48, I58, I59, I60, I61, I67, I70, I75, I80, I84 | Quick each through `score_input`; one crude-forecaster session for all | crude-forecaster |
| **E. Player value on lower-noise outcomes** | I20, I71, I76, I77, I78, I79, I81, I82 | The cousin's exploration; I76-I78 heavier in compute | skill-over-expected |
| **F. Fatigue** | I29, I30, I50 | A project | injury-fatigue |
| **G. Playing time** | I15, I16 (step 2), I49, I51, and I17's fix | One session | participation's next build |
| **H. Coaches and schemes** | I21, I28, I86, I88 | One session | schemes-v2 |
| **I. Markets** | I87 | Under an hour | the next batch |
| **J. Tooling, not bets** | I45, I62, I64, I66, I72 | Done when a build next touches the harness | the build that needs it |
| **K. Wait for a live season** | I6, I8, I27 | Nothing until 2026 ends | after the season |
| **L. Parked** | I31, I32, I39 (team-efficiency, only if futures need them), I43, I57 (roles-archetypes) | | their projects |
| **Closed by Claude** | I7, I12, I18 | | IDEAS.md, Killed, with reasons |

The groups are where the work is cheapest, not an order. Expensive in compute: I76 to I78 (the corrected movers model, double machine learning, synthetic control) and I45 (refits with several seeds).

**The batch (group A), discovery only, 2016-2024** (I83 2006-2024), scripts in `retro/explore/retro2_*.py`:

| Idea | Result | Claude's odds, scored |
|---|---|---|
| I83, the line after a change | **No edge:** 51.1%, 50.9% and 50.0% against the spread, none beats 52.4%. But the line is 1.0 point too kind after an in-season QB change (13 of 19 seasons) | 60% no bias: wrong in part. 15% an edge: right to be low. **The CEO's 10 to 15%: right to be low** |
| I44, clutch | **No trait:** QBs 0.08 against a null of 0.09, RBs 0.00, receivers -0.01 | High, no trait: held |
| I53, usage that travels | Target share (88% kept) and depth (85%) travel; carry share doesn't (35%); goal line in between | Depth travels: held. Target share is the room's: **failed** |
| I16, script tendencies (step 1) | Repeat for RBs (0.25) and TEs (0.29), not WRs | Medium, they repeat: held for two of three |
| I17, rested starters in the playoffs | Regulars on seed-locked teams +9.2 points of share in the first playoff game, fill-ins -9.7 | High, 3 to 6 points: held, larger |
| I46, eliminated teams (final week) | Young players: nothing (+0.3 points); Elo's margin +2.3, unclear | Medium, +1 to 3 points: **failed** |

Claude's batch: 4 of 6 main bets held, at a stated confidence around 70%.

**A correction found on the way.** I47's two in-season rows compared each team's games after a change only with its own other games after a change, because the flag is empty before any change. Against every team-game, an in-season change of starting QB leaves the offense over-forecast for 4 games (-0.039 EPA a play, 9 of 9 seasons) with no rebound after (+0.008). Elo's margin misses by 1.8 points in those games. So I54 is restated (a level for the new starter from his first game, not a lag), and the findings table carries the corrected version (FINDINGS.md, F5). Retro 1's "held in discovery" for I47 stands; only the rebound half of the QB row is withdrawn.

**Five new ideas** (IDEAS.md, I84 to I88), from what the batch found:

| # | Idea | Claude's odds |
|---|---|---|
| I84 | Each mover's usage prior from whoever owns it: his own for receivers, the new backfield's for running backs | 80% receivers; 65% running backs |
| I85 | Ranges after a QB change: the point-sized miss lives in a few blowouts, so the ranges there are too narrow | 60% coverage 4+ points low |
| I86 | The backfield split is the coach's | 55% |
| I87 | The total after a QB change: do unders win? | 45% a 1-point bias; 20% an edge |
| I88 | A coach's aggressiveness as his own read of his team's strength | 20% |

**The CEO's reading of I53 (2026-11-20), and a new hunch.** "It doesn't really surprise me that a running back's carry share does not travel with him, because running backs tend to be, in my opinion, tend to be extremely dependent upon their surroundings. So first of all, you have the entire offensive line, which is 5 people, sometimes even the tight end, which could go up to 6 people that have to block for you. And if any one of them makes a mistake, you instantly get tackled behind the line of scrimmage without any opportunity ... it's hard for a running back to create opportunity. They have to thrive within opportunities, and the team around them has to create the opportunities for them ... So why give the ball to someone when you know you can't help them succeed? With a wide receiver, they're much more independent. They only have to beat the cornerback and possibly maybe a safety ... They create their own opportunities ... the bare minimum is maybe they need the offensive line to have pass protection that is sufficient for their quarterback to even throw the ball, but that only matters for deep throws usually, because every other throw can be performed under 2 seconds." It agrees with P10 and F2. From I84 the CEO built H78 (HUNCHES.md, 30%): a moving back's share comes from who is in the new backfield and how good they are, not from the backfield's habit.

**The backlog after this:** 60 open, 7 settled or closed (I17 and I53 graduated; I44 and I83 killed; I7, I12, I18 closed), 5 new: **58 open**, each now with a group, a cost and a home. Quick ones left for the next batch: group D (one crude-forecaster session) and I87.

### The case against this retro

- The same reader sorted the patterns, scored both of us, and wrote half the bets. Nothing here is held out.
- Claude's better Brier score is partly position (it bets second, after seeing the data and designing the test). A fair head-to-head needs W6 and odds written before Claude sees the data.
- 16 scored CEO bets is few. One verdict changes a band by 20 to 50 points.
- P9 leans on `crude-forecaster` and P10 on `voe`: each pattern is mostly one project.
- The batch (section 8) is discovery on seasons our experts have seen. I53's movers are few (78 to 150 per rate) and chosen by volume in both seasons, so a back who lost his job on moving is missing from F2. I17 rests on about 100 regulars. Each fix still has to win through the harness.
- I83 tested three pre-registered sides and showed eight changes. The 1-point miss after a QB change was the one clear row, and it was predicted by I47's direction.
- "Held in part" counted as held is generous to both of us. Counting it as half (and H50, H54, H55, which held for one part only) moves the CEO's claims from 8 to 6 of 10 and methods from 2 to 1 of 6: the gap stays.

---

## Retro 1 (2026-11-15)

Read: all 50 rows of HUNCHES.md (H1 to H49), all 45 ideas (I1 to I45), and KNOWLEDGE.md. Not re-read: each project's RESULTS.md in full, so the sizes below are the logs' own.

### The record

| | Held | Failed | Unclear | Open |
|---|---|---|---|---|
| The CEO's hunches (50) | 21 | 15 | 11 | 3 |
| Ideas with a result (13 of 45, most of them Claude's) | 4 (I2, I19, I33, I36) | 7 (I3, I22, I24, I34, I35, I37, I40) | 2 (I13, I25) | 32 |

Of the tested hunches, 45% held. That is a good rate for bets against the usual way, and it hides a large spread between kinds of bet, which is the point of this page.

### Patterns

| # | Pattern | For it | Against it, or its limit |
|---|---|---|---|
| **P1** | **"This habit is real, and it belongs to X."** Claims that something repeats and has an owner (a coach, a player, a pair) hold about nine times in ten. This is the CEO's strongest kind of hunch | H10 (tendencies follow the coach), H23, H26, H28, H29, H33, H36 (tandems, r 0.83), H37, H38; I25 in part | H31: defenders carry a third of what skill players do. H27: QBs carry little to a new team |
| **P2** | **"A matters only against B."** Matchups, fit and conditional strength at the level of teams and games haven't held once | H9, H11, H12, H13, H14, H16, H49, H2b; I22, I26 so far | Real interactions exist on single plays (passing into 8-man boxes +0.12 EPA, schemes-v2#F21) and vanish at game level. About 4,000 games is too few (H9 needed 7,000), so this says "not measurable here", not "not true". Untested with player-level samples |
| **P3** | **Don't throw plays away.** Using every play, measured against an expectation, beats any filtered sample. The largest gains on the board | H22 (pace on every play: 0.85 against 0.66), H41 (every play counted: +3.9 to 7.5% over the garbage-time rule), I2 | None yet. Only tried on teams |
| **P4** | **Cleverer weighting, cleaning or method ties the simple version.** Whoever proposes it | H3, H4, H40, H42 (double machine learning), H43 (grains), H44, H45 (leverage weights); Claude's I34, I35, I37, I40 | H41's weights gained +0.3 to 0.9%, about the size of their own split luck. Methods mostly cost nothing either: they tie, they rarely hurt |
| **P5** | **The gains are where history is stale or blind.** Who is available, what a team is playing for, what changed since last season. The second-largest gains | H1 (absences), H2a (the pull between seasons, 0.21 points), H8 (seed locked, 0.43 points in the final week), the new-coach prior (+11.1% in weeks 1 to 4), I19, I13 | H2b: scaling the pull by roster turnover failed. I37: a mid-season QB change ties (the old QB's games still describe the offense) |
| **P6** | **Fatigue shows in who is on the field, not in how they play** | H34 held (linemen come off after two or three snaps); H24 and H25 failed (pace doesn't cause injuries or late collapses) | I29 and I30 are open leads the other way |
| **P7** | **Real is not the same as useful.** A trait can repeat strongly and add nothing once a simpler input is in the model | H33 (team substitution habit: nothing on top of the players' own habits), H35 (nothing on top of two snaps of memory), H15 (failed the vault), H28 ("a tell of the call more than a cause"), efficiency beside Elo (r 0.90) | Some redundant traits found a use elsewhere: `leverage_usage` as a feature, series success rate for its own future |
| **P8** | **A small gain in the exploration doesn't survive the build.** Gains under about 0.3% came back as ties or losses; gains of 2% or more held | Shrank: H45 (+0.14% became −0.23%), H42 (+0.2% to a tie), H44. Survived: H32 (1.9%), H41's full sample (4.6%), H36 (0.47% at the build) | The new-coach prior held at +0.3% in the backtest and then lost the 2025 vault. The models' own fitting noise is 0.1 to 0.2% (snap-leverage#R5) |

One more, from KNOWLEDGE rather than the verdicts: **nothing we've built adds to the closing line on sides and totals** (elo#F4, team-efficiency#R6, schemes-v2#F28). Where a consensus has shown a bias, it has been the fantasy consensus on specific kinds of player (questionable players, players at home: miss-lenses#F12, F13).

### What the patterns say to do

- Spend hunches where the record is strong: **who owns a measure (P1)** and **what the model can't see yet (P5)**. The CEO's open I20 ("whose trait is it?") is the highest-prior idea on the board.
- Treat any **team-level matchup** idea as a long shot until it's tried where samples are large (P2).
- Before any filter or reweighting, try **every play, counted equally (P3, P4)**.
- Ask of every new trait, in the exploration: **what does it add beyond the one obvious input (P7)?**
- Read a gain against the **noise ceiling and the fitting noise (P8)**, now the first step of every exploration.

### Predictions for everything open

Written 2026-11-15, before any of these is tested. Each idea's line is also in IDEAS.md ("Expected before the test").

| Expected to hold | Confidence | Expected to tie or fail | Confidence |
|---|---|---|---|
| I20 whose trait | high | I15 script-adjusted share | high |
| I21 stayers for coaches | high | I26 learned matchup types, live | high |
| I4 playing while questionable | high | I27 outside runs against man | high |
| I14 ranges widen with swing | high | I39 play weights without DML | high |
| I17 final-week share in the playoffs | high | I44 clutch as a trait | high |
| I47 the change lens | high | I7 multiplying conditions (in trees) | medium |
| I9 vacated snaps for movers | medium | I12 pre-trained tabular model | medium |
| I10 no depth-chart slot | medium | I16 script tendencies (repeat, but no gain) | medium |
| I5 rookies improve in season | medium | I23 receiver depth fit | medium |
| I8 ECR and home players (half size) | medium | I30 pass defense after a long half | medium |
| I28 a playoff flag | medium | I32 pass defense shrinkage | medium |
| I31 series success for drives | medium | I6 ECR and top questionable players (shrinks) | low |
| I41 new coach's defense (half size) | medium | I11 the bye (fades) | low |
| I42 season-shift ranges | medium | I29 long drives and injuries (shrinks) | low |
| I43 the passing-down role and contracts | medium | | |
| I46, I48, I49, I51, I52 (new) | medium | | |
| I50 backups rise with fatigue | medium | I50's second half: that it explains I30 | low |
| I53 target depth travels | high | I53: target share travels | medium that it doesn't |
| I1 ranges and expert disagreement | low | | |

The open hunches. The CEO's own odds were added on 2026-11-15, word for word in HUNCHES.md: H5, 30% for a large effect and 50% for nothing worth keeping; H6, "almost certainly true"; H18, 20% for a modest effect and 50% for nothing with our data.

| Hunch | Claude expects | Confidence |
|---|---|---|
| H5 conditional strength | Home holds, as it always has. Strength against the opponent's QB, coverage or game state fails at team level (P2) | medium |
| H6 stabilization | It finds consistent conditions (P1). Few of them forecast beyond the overall rating (P7) | high, then medium |
| H18 schemes predict the players a team seeks | Holds, small: coach-owned traits (P1) should show in who a team signs, mostly through personnel groupings (a team heavy in two-tight-end sets signs tight ends) | low |

### New ideas

I46 to I53 in [IDEAS.md](IDEAS.md), each with a test, a confidence and an expected size:

| # | Idea | From |
|---|---|---|
| I46 | Incentive states beyond seed-locked: eliminated teams, and clinched ones, in the last three weeks | P5 |
| I47 | One "games since a change" lens on every expert's misses | P5 |
| I48 | Garbage-time production counts for players too | P3 |
| I49 | Swap pairs say who inherits an absent player's snaps | P1, P5 |
| I50 | Fatigue shows as who is on the field | P6 |
| I51 | A probable starting QB from practice reports, not a yes-or-no one | P5 |
| I52 | Real but redundant traits belong in the ranges | P7 |
| I53 | Which usage rates travel with a player (the CEO's I20, for fantasy usage) | P1 |

### Workflow changes

**Accepted by the CEO (2026-11-15), now in `CLAUDE.md`:**

| Change | The CEO's words | Where |
|---|---|---|
| Confidence and expected size on every hunch and idea, before the test | "adding confidence and expected effect size is smart to each hunch and idea" | "Every bet states its odds first"; new columns in HUNCHES.md and IDEAS.md; the brief template |
| Football claims first; Claude more exploratory with methods; the CEO stays involved in methods | "I will try to focus more on football claims rather than methods, but I will ask for you to be more exploratory with methods"; "I do like to be involved in the methods, though" | "Football claims first, methods together"; a Methods section in the brief template |
| The noise ceiling first in every exploration | "Putting noise ceiling first in exploration is very smart" | Lifecycle step 2; the brief template; definition of done |
| Scheduled backlog checks and retros | "we could schedule backlog checks or retro analysis like this so that we always improve our building capabilities" | "The retro": after every second finished project |
| A crude forecaster to score incremental gains; the vision is many models and several products | "The vision can really be multi-model. I have a vision for a dashboard, summarized betting advice, a website, and general forecasts and diagnostics"; "we can draft a crude and simple forecaster to measure incremental gains" | "One yardstick for incremental gains"; `crude-forecaster` in the registry (an idea: its kickoff and brief are still to come) |
| Two questions beside every verdict: real? and pays? | "I think that will be useful to know, because it might suggest a discovery is significant when predicting a different outcome. So yes." | "The hunch scoreboard"; two new columns and a second tally in HUNCHES.md (rows before H50 filled in by Claude from each row's text) |
| The change lens in every miss report | "yes please add the change lens to the miss report" | The lens list of 2026-11-15 in `pcf.validation.misses`: `player_change` and `team_change` (decision 0035) |
| A strategy chat apart from the build sessions | "This chat is just the strategy and vision chat so we will only complete briefs and exploration in this chat" (later the same day, after "we can wait for now") | "Two kinds of session" in `CLAUDE.md`; first used for `crude-forecaster` |

**Rejected by the CEO (2026-11-15):**

- **A build bar** (a gain under the fitting noise makes a project an investigation). The go rule stays "unless there's literally zero signal": "I think this will be more of a in the moment call on the vision of the product. Some experts can be useful for telling a coherent story rather than explicitly as a distinctive forecaster. So I think the literal zero rule can hold." The noise ceiling is still reported first, as the evidence for that call.

**Proposed, not decided:**

1. **The obvious-input check.** In every exploration, each new trait is tested beside the single most obvious input that might already carry it (P7), before a build is planned.
2. **Tag each hunch as a football claim or a method** in HUNCHES.md, so the next retro can score the two kinds apart without Claude classifying them afterwards.

### Since retro 1

**I47, the change lens (2026-11-15, the CEO's first pick; `retro/explore/i47_change_lens.py` and `.txt`).** Discovery only: saved walk-forward histories for 14 forecasts, 2016–2024, each expert's average miss just after a change against the same weeks' other rows, weeks resampled.

| Expert | Change | Gap (result minus forecast) | Share of its typical miss | Seasons with the same sign |
|---|---|---|---|---|
| team-efficiency, defense | New head coach, games 1–4 | +0.034 EPA per play allowed (after: +0.010) | 35% | 8 of 9 |
| team-efficiency, offense | Starting QB changed in season, games 1–4 after | −0.024 EPA per play | 25% | 6 of 9 |
| team-efficiency, offense | The same, from the fifth game | +0.037 EPA per play | 38% | 8 of 9 |
| participation | A player's first game back from injury | +3.3 points of snap share (games 2–4: −1.0) | 28% | 6 of 6 |
| The lasso (fantasy points) | A player new to his team, his games 1–4 | −0.75 points | 16% | 9 of 9 |
| The lasso | Rookies, from their fifth game | +0.37 points | 8% | 9 of 9 |
| pace, runs | First game after a bye | +1.4 runs | 25% | 8 of 9 |

- 119 expert-and-change pairs were looked at; 19 clear the 99% bar where about 1 would by chance, 9 clear 99.9%.
- **Nothing clear** for ECR (three seasons only; its largest lean is −0.38 points for teammates of a new season-start QB in games 1–4), Elo's margin, or the scheme traits.
- **Scored against the prediction** (Claude, high: "holds for at least two experts; each bias worth 0.3 to 1.0% of that expert's range score on the rows it touches"): **held** on the count (three experts). The size was stated in the wrong unit to check here: the gaps are 16–38% of the typical miss on the rows touched, which is more than expected there, but those rows are about 5% of all rows and no correction has been fitted, so the forecast gain is unmeasured.
- **The case against:** the next-3-games targets overlap from week to week, so the team-efficiency intervals are too narrow (the season counts are the safer read). The first rows and the new-coach defense come from the same seasons as team-efficiency#R20, so that one is a sharper look, not a new test. "Games 5 on after a QB change" includes original starters coming back, which is part of why it runs high.
- **In the miss report since** (decision 0035): on participation's champion the first game back from injury is the top group (+4.3 points of share); both lenses' bias share is about 0.0%, so the biases are real and fixing them would move the overall error very little.
- **Follow-ups:** I54 (a level for each QB in the offense's rating), I55 (a games-since-return input for participation), I56 (an off-bye input for pace).

### The case against this retro

- The patterns were found and counted by the same reader, on the same rows, in one pass: no held-out verdicts. P2 leans on one project (`schemes-v2` supplies 8 of its 10 rows), P6 on three hunches.
- "Held" mixes sizes from 0.06 points to 7.5%, and mixes explorations with builds. A pattern counted by verdicts can be wrong about where the value was.
- Sorting a hunch into a pattern is a judgment. H41 sits in P3 (its full-sample part) and in P4 (its weights) at once.
- The predictions lean on the patterns, so if a pattern is wrong, its predictions fail together. That is also what makes them a fair test.
