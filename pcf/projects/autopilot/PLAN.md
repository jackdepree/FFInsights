# Autopilot: research that runs without the CEO steering it (a proposal, 2026-12-26)

**The CEO, 2026-12-26:** "I still want to pursue some sort of automated workflow that can discover gaps in our knowledge and guess at how to properly fill in those gaps and then asks Claude to reason about the next steps. The more that we can handoff from me to Claude, the better. Plus, the more we can handoff from Claude to code and automated workflows, the better."

**Status: accepted 2026-12-26** (the CEO: "Please start building the autopilot", and "My main goal is to continue to strengthen voe and war", so VOE and WAR gaps rank first). Only the first gap finder exists ([`gaps.py`](gaps.py), its list in [`GAPS.md`](GAPS.md)). Nothing is scheduled.

## Who does what

| Step | Who | How often |
|---|---|---|
| 1. Find gaps: things we looked at and couldn't tell, built experts nobody reads, positions with few findings, where forecasts miss most | **Code** | every night |
| 2. Rank them by room to improve, whether our data can see it, and how often that kind of idea has held | **Code** | every night |
| 3. Turn the top gaps into test cards: the question, the test, the odds | **Claude (Sonnet)** | every night, 3 to 5 cards |
| 4. Run each card: can the test see a planted effect? If not, stop. Then unseen seasons, 19 shuffled copies, gain by season | **Code**, one shared test kit | every night |
| 5. Reason about what came back: attack the winners, rebuild them, choose the next direction | **Claude (Opus)** | weekly |
| 6. Answer up to three football questions and one yes/no list | **The CEO** | weekly, one page |

## What it may do alone, if the CEO agrees
- Test and close **Claude's ideas**, on data we already have, on its own branch.
- Write findings, new ideas and dreams, and rerun old tests that were too weak.

**What still needs the CEO:** closing a hunch, a new expert, a new data source, anything shipped or merged, anything pushed. The 2025 vault stays closed.

## Why it should beat the search loop, which found nothing new in three laps
- The loop tried up to 40 versions of one forecast and kept the best, which is how luck wins. This runs **one test for each gap**.
- It checks first whether a test can see the answer. 19 of the last 53 hunches failed on that.
- It favors joining what we already have (3 of 4 held) over new columns (4 of 34).

## Guards
- **Luck:** every try is counted. A winner gets one exam on seasons its card never touched, plus a separate rebuild.
- **Cost:** a nightly limit on cards, and it stops for the week once 60% of the weekly allowance is used.
- **Stop rule:** after four weeks, stop unless at least one result is good enough to go into something we use.

**Claude's odds:** 45% that it passes the stop rule. 75% that it settles at least 15 of the 124 open "couldn't tell" results.

**Card rule (the review, 2026-12-26):** the effect size is the middle of the card's written odds, fixed when committed; a stopped card is closed ([`REVIEW.md`](REVIEW.md)).

## Build order
1. The shared test kit, proven on four results we already know: two that held (F1171, F1050) and two that didn't (F1170, F1172).
2. The ranked gap list.
3. One week with Opus reading every card, before anything runs on a schedule.
4. The nightly schedule. It needs this computer on, with the app open.

## What the first gap list says
- **84 findings and ideas and 40 hunches ended in "couldn't tell".** The biggest pile of unfinished work we have.
- **Linebackers and defensive backs are nearly blank:** 5 findings each on forecasting and 1 each on causes. Quarterbacks have 86 and 9.
- **Seven built experts aren't read by any finished project,** WAR among them.
- **Known faults:** it counts keywords, so the numbers are rough, and part 3 still lists I961, I1060 and I612, which N28 dealt with.

## Where it goes next (a proposal, 2026-12-26)
The CEO: "How else can we improve the autopilot researcher and where else can we deploy it? Should we start an expert with the autopilot?"

**Better at its job**
1. **Bundles.** Most gains are too small to see alone. Join several small ideas, chosen before any is scored, and test them once together. If the bundle holds, take pieces out one at a time.
2. **It keeps score of itself.** Each kind of idea's odds come from how that kind has really done, so it stops proposing what keeps failing.
3. **It learns from being wrong.** Each week it reads WAR's biggest misses and asks what they share, on 2016-2020 only; the later seasons stay for the test.
4. **More kinds of question,** in this order: play by play (being built), next season, then ranges and chances.

**Where else to use it**

| Place | Why | When |
|---|---|---|
| VOE and WAR's defenders, play by play | Fewest findings, plenty of plays | First |
| Rechecking old findings | Code only: rerun each settled number, flag what no longer holds | Next |
| Weekly player forecasts (snaps, targets, yards) | Many more rows than team games, so small gains show | After that |
| The CEO's hunches | Confidence in, answer the next morning, when a card fits; the CEO still closes them | Once two kinds of card are proven |
| Betting lines | **No.** The search loop spent a lap there and nothing passed | |

**An expert built by it: yes, `shifts`, as the trial.** Its data is play by play, its kickoff and first look are done, and WAR needs a defensive line specialist. Not `seats` (it needs that specialist first) and not `lineup-odds` (it forecasts chances, which the kit can't score yet).
- **The autopilot explores:** at most 12 cards. The first two decide most of it: does a lineman's own on/off gap repeat the next season, and does it follow him to a new team?
- **Then Opus writes a go or no-go,** and the CEO agrees a brief before anything is built, as always.
- **Stop early** if neither of the first two holds.
- **Claude's odds:** 35% that a lineman's own gap repeats well enough to use, 20% that `shifts` ends up in WAR.

## What to point it at next (2026-12-26)

The CEO: "What else should we point the autopilot at? Let us continue to dive deeper into voe and war, please."

**Where the values are weakest.** How well a VOE value repeats the next season (2016-2024, players in the top 60% by chances): backs 0.80, quarterbacks 0.75, receivers 0.74, pass rush 0.64, **coverage 0.30, run defense 0.26, and linemen have no value of their own.**

| Order | Target | Why it can work |
|---|---|---|
| 1 | **A next-season card for players:** does this stat, beside today's value, forecast his next season? | Hundreds to thousands of player-seasons; the weekly WAR test has too few games to see small gains |
| 2 | **Coverage, then run defense, then backs' yards after contact (I1245)** on that card | The two weakest values, and the CEO's credit question |
| 3 | **Matchups:** a good rush against a poor line, good corners against good receivers, beyond both teams' forecasts | The opponent was WAR's big gap (F1180); this asks which part of him |
| 4 | **WAR's misses again** once the opponent is in (read 2018-2020, test 2021-2024) | The first study paid |
| 5 | **Weekly player forecasts** (targets, yards) reading VOE and WAR | WAR is built and little reads it |

**The CEO's hunches H377 to H380 go first:** they fit the on/off card. More stats for receivers stay off the list: 22 designs failed (F1013).

## The next targets, best chance first (a proposal, 2026-12-27)
The CEO: "What are our next best options for the autopilot? Where should we point the autopilot next? Please give me a plan sorted by descending chance of success."

**The record so far:** 20 cards, 6 could be answered, 2 passed. The 14 others couldn't see the size we expected. The gains came from missing football (the quarterback's seat, the opponent), not from one more column.

**Success** = the test can see the answer and the claim holds. The odds are Claude's; where a row already had odds, they are kept. Whether each test can see its size is **not checked yet**, except where the kit has measured that kind of card.

| Order | Target | Chance | What it gives |
|---|---|---|---|
| 1 | **A plain quarterback record in WAR's seat** (I1271): his earlier points a dropback against `qb-talent` | 70% (a tie counts) | A simpler WAR; not a stronger one |
| 2 | **Fit the opponent on WAR's leftover misses** (I1290), so the unit keeps its own weight (the refit alone costs 1.1%, F1182) | 65% | The likeliest real gain: +0.7% (-0.3 to +1.2) |
| 3 | **WAR's biggest misses again**, now that it knows the opponent and the quarterback. Read 2018-2020, test one lead on 2021-2024 | 35% | How the opponent gap (F1180) was found. The easy gap is gone, and 2021-2024 has been used once |
| 4 | **Do teams miss WAR's top defensive linemen when they sit?** (I1293) | 30% | Says whether WAR's credit to linemen can be trusted. Corners, backs and offensive linemen (I1294, I1296, I1298) already stopped at the planted check ([`KIT.md`](KIT.md)) |
| 5 | **Rushers on leading teams** (H384; the CEO 50%, Claude 45% for the hunch): an even game script in place of raw snaps | 25% that it betters WAR's next-season value | Fixes the volume bias in pass rushers |
| 6 | **Coverage and run defense, two or three seasons pooled,** with throws a corner prevents (I1521) and stops above the box (I1525) | 25% | The two weakest values we have (they repeat 0.30 and 0.26) |
| 7 | **A strong rush against a weak line, play by play** (I1280) | 15% | A matchup part for WAR |

**Beside the list, code only: reopen the "couldn't tell" pile with 1999-2015 added,** for claims that need no lineups. It cut one range by 47% (I1540). 55% that at least 10 of the first 30 settle; most will settle as "no".

**Dropped: VOE and WAR as inputs to weekly player forecasts** (fifth on the last list). It was already tested: H265, -0.27%. About 10%.

**One change first:** code checks whether a target can be seen before Claude writes its card. It would have stopped 14 of the 20 cards early.

**Corrected the same day:** target 3 was first four checks at "about 60%"; three of them were already closed, so only the linemen are left.

**Agreed (the CEO, 2026-12-27):** "Yes please start a sonnet session to use autopilot targeted at 1,2,5. Please make sure the sonnet session has a plan to record meta-data so that we can audit and improve the autopilot workflow."

**In batches of at most five cards:** first 1, 2 and 5; then 3 and 4; then 6 and 7 if the check says they can be seen. 1, 2 and 3 score on the same seasons, so every try is counted, and a winner gets a separate rebuild. Nothing goes into WAR or VOE without the CEO.

**Added from the CEO's document (2026-12-27, [`war/BLIND_SPOTS.md`](../war/BLIND_SPOTS.md)):** capping any one play at 4 points (I1543, 25%) and leaving out decided plays (I1544, 10%). They share rows, so they go in one batch, the cap first.

**Results (2026-12-27, batch one, on its own branch until merged):** target 1 failed (0.74% worse), target 2 not shown on defense (-0.03%) and can't be seen on offense, target 5's snaps step not shown (-0.18%) and its WAR step can't be seen. Next in line: the cap on one play (I1543) with I1544, then target 3, once the visibility check is fixed ([`REVIEW.md`](REVIEW.md)).

## Make VOE and WAR one system first (a proposal, 2026-12-28)

The CEO: "where can we point the autopilot next? I want to keep focusing on VOE and war models"; "both experts are still kind of scattered. They're not super coherent"; "I still want to explore causal methods, especially at the play level."

**Claude agrees they are scattered.** Known cases:
- Receivers and runners are priced on different measures: VOE takes a throw apart (completion and yards after the catch over expected), WAR takes the play's whole points.
- WAR's player values (version 7) and its weekly forecast (version 6's rates) credit a back's catches differently.
- Replacement level is set two ways inside WAR (F1524), and its sizing step can jump to "no shrinking" (F1523).
- Half of a quarterback's run goes to nobody, and linemen and defenders are paid through a second method that sees the same plays again.
- 160 of the 1,154 players on WAR's 2024 board carry a flag that VOE disagrees.

**The record says small forecast columns are the wrong target.** Autopilot cards so far: 25, of which 9 could be answered and 2 passed. The gains came from missing football (the opponent, the quarterback's seat).

| Order | Work | Who | Why |
|---|---|---|---|
| 1 | **Balance the books (I1546):** code follows every play's points through VOE and WAR and lists what is paid twice, paid to nobody, or priced two ways | The autopilot | Exact answers, no luck in them, so nothing ends as "can't see it" |
| 2 | **A second debate, one question:** what should VOE and WAR each mean, and how is one play shared among the men on it? Both sides get the books first | Two Sonnet sessions, Opus judges | The first debate's wins were accounting: backs' catches (now version 7) and the faults F1523 and F1524. It found no shown forecast gain |
| 3 | **The play-level causal scoreboard (I1547):** when a man leaves the field, does his own job's result drop by what his value says? | The autopilot's on/off cards | The design that has worked (F1190); it judges VOE and WAR on the same test |

**Then** the cap on one play (I1543) with I1544, and WAR's biggest misses again. Before any forecast card: the visibility check gets its fix ([`REVIEW.md`](REVIEW.md)).

**Run 2026-12-30** ([`war/FOUR_TESTS.md`](../war/FOUR_TESTS.md)): I1548, I1690 and I1544 can't see it; I1543 failed. Nothing changes in VOE or WAR.

**Causal methods, by record.** Worked: the same man on and off in the same game (F1190), a missing quarterback against matched games (F633). Couldn't see the sizes we expect: double machine learning, causal forests, the wide search (they see about three times that size). Points a play were too noisy for corners, linemen and backs (I1294, I1296, I1298), so I1547 uses each job's own result.

**Audits.** Worth it: they caught odds set too high, a visibility check that flatters, and cards run before they were committed. Next one after two more batches, not after each.

**Nothing here is started.**

**Changed by the CEO the same day:** VOE and WAR stay **distinct**, two angles on one question ([`war/TWO_ANGLES.md`](../war/TWO_ANGLES.md)). Step 1 (started 2026-12-28) sorts each difference into chosen or accidental; the debate asks which differences to keep; I1548 joins after it. For more data: real older seasons first, filled-in numbers second (I1549).
