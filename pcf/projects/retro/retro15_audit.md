# Retro 15 audit, session B: the brain, the rules, the causes (audit parts 5, 3 and 6)

Reading and counting only. No new football test, no 2025 or later season opened, nothing outside this file and `brain_test/` and `audit15/` changed.

## The three answers

**1. Did the pass map make its readers forecast better? No.** Readers given the whole lists did better than readers given the map, and the map's readers did no better than readers given nothing. Brier score, lower is better (guessing 50 on everything scores 0.25): lists **0.156**, nothing **0.218**, map **0.232**. Map less lists +0.076 (90% interval +0.043 to +0.116). *How sure:* fairly sure that this one page lost to the whole lists on these 29 questions; very unsure what it says about a knowledge base in general, since the lists were about 100 times longer than the page.

**2. How many working rules have no recorded case of catching a mistake or changing a decision? 25 of 61 (41%)**, counting the guards that would show nothing if they work (6 of the 25). The charter could be **about a quarter shorter** (roughly 10,000 to 12,000 of 44,600 characters), mostly by moving history and quotes to `RETRO.md`, not by dropping rules. *How sure:* the count is one reader's judgement over a search of the records, so read it as "30% to 45%". The quarter is an estimate; I didn't draft the shorter charter.

**3. How causal is what we know? About 1 finding in 5.** Of 594 rows, 115 (19%) rest on a change compared before and after or on matched cases (58), or on the same person at a new team (57). Another 12 (2%) hold other things fixed. More than half (315, 53%) are forecast gains, 74 are two things going together, and 78 are about method or data. *How sure:* the shape is solid; the exact 19% isn't (I disagreed with myself on 2 of 40 rows on a re-read).

## Claude's odds from the plan

| Claim (odds fixed before the run) | Result |
|---|---|
| At least a third of the rules have no recorded case (60%) | **Held**, 25 of 61. Without the guards it's 20 of 61 (33%, just under) or 20 of 56 (36%), so it turns on how guards are counted |
| Under a fifth of findings rest on a change, a move or matched cases (55%) | **Held by four rows** (115 of 594 = 19.4%). That margin is smaller than my sorting error, so I wouldn't learn from it |
| Findings from those designs changed less often at a second look (45%) | **Failed**: 10 of 14 changed, against 13 of 33 for the rest |
| Map readers forecast better than lists readers (40%) | **Failed** |

---

## The brain test

Exam, answers, scorer, every reader's numbers and the scores are in [`brain_test/`](brain_test/). The exam was committed before any reader started. One question was dropped then, before any reader, because the frozen lists held most of its answer. 29 questions remain (13 yes), in 12 related groups; the interval resamples the groups.

| Reader | Had | Score |
|---|---|---|
| lists 1, lists 2 | findings, hunches and ideas as they stood when the map froze (`de81f071`), tested rows' odds blanked | 0.159, 0.153 |
| map 1, map 2 | the frozen pass map, the odds column removed | 0.239, 0.226 |
| none 1, none 2 | the questions only | 0.229, 0.208 |

Lists less nothing: −0.062 (−0.099 to −0.029). Map less nothing: +0.014 (−0.024 to +0.059).

**Where the map helped** (squared gap, map less lists): trailing teams' passes that gain nothing (−0.17), the slump's second half (−0.11); four others by 0.02 or less.

**Where it hurt most:** whether both calls together explain at least 0.5% of error (+0.52), whether the pair of calls changes the read (+0.28), turnovers when trailing (+0.25), time to throw explaining a quarter of pressure (+0.21), yards after the catch short of the sticks repeating (+0.22). My reading, which the test can't prove: where the map states a lean ("conflict", "the calls may meet in the read"), its readers followed the lean; the lists' readers had the sizes of past results to anchor on. Every kind of reader was badly wrong on the blitz and deep-throw pairing and on the checkdown question.

**Readers:** all six stayed where they were told (map readers opened one page, lists readers read all 22 pages once, the others used no tools). **None replaced.**

**What it can't show**
- A two-page summary against 1.3 million characters isn't a test of equal reading. It says the page loses most of what the lists hold, not that the lists are a better way to work: each lists reader spent about 570,000 tokens.
- The map was written from those lists, and the questions are passing only, mostly set up by the map's own tests.
- Two readers a kind, all the same model. 29 questions in 12 groups.
- Readers weren't blank: each saw the project's short instruction file, the memory index and recent commit titles (which name a "brain test"). The same for all six, with no answers in them.
- One page, one day. It tests this page, not the idea of a brain.

**What this suggests for the brain (a proposal, untested).** Keep the sizes. The page's words ("fair", "weak", "the gap") carried less than a row with a number, a season range and where it came from. A second page could give each link its number and its kind of evidence, and be tested the same way on the run game, with questions fixed before the page is written, so the page can't be written toward them.

---

## The rules (audit part 3)

**Record:** *case* = a file records it catching a mistake or changing a decision. *none* = I found no such record. *guard* = it forbids something, so working well looks like nothing happening. CEO limits are kept without a verdict on their worth. "Cost" is what following it takes.

| # | Rule | Record | Where | Cost | Proposal |
|---|---|---|---|---|---|
| 1 | a. `old/` read-only | guard | | none | keep (CEO's limit) |
| 2 | b. Free data only | guard | | rules out blocking and coverage (F507) | keep (CEO's limit) |
| 3 | c. Point-in-time | case | leaks caught in `elo`, `player-pace`, `grain-tables`, the fantasy column (`retro/retro14_draft.md`), F610 | checks on every model | keep |
| 4 | d. Backtest, calibration, uncertainty | case | F117, F346, F983 (ranges wrong until measured) | part of every build | keep |
| 5 | e. Versioned, walk-forward handoffs | case | H178 (`retro/RETRO.md`, P30) | saved histories | keep |
| 6 | f. No hardcoded paths | none | | none | move to `docs/CONVENTIONS.md` |
| 7 | g. Data out of git, secrets | guard | | small | keep, shorten |
| 8 | h. Football sanity check | case | `aging/RESULTS.md` (specialists' chain, not shipped) | judgement only | keep |
| 9 | i. Notebooks only explore | none | | none | move to `docs/CONVENTIONS.md` |
| 10 | j. Modularity | case | decisions 0035, 0057, 0101 (duplication flagged) | a search first | keep, one line |
| 11 | k. A tie goes to the simpler | case | F447, F145, F534 | none | keep |
| 12 | k. Ladder; a rung uses takeaways | none | the ladder stops at F447; no record that takeaways changed a result | a list per rung | shorten to the ladder |
| 13 | k. Experts beat a shuffled copy | case | F81, F560 | copies per test | keep |
| 14 | k. Selection inside folds | guard | | none extra | move to `docs/VALIDATION.md` |
| 15 | k. Products beat simple baselines | case | fantasy projections against ECR | a baseline run | keep |
| 16 | l. Questions with context | none | the CEO's preference | longer messages | keep (CEO's) |
| 17 | m. Everything declares timing | case | F353 doesn't ship (weather era), F522 | a registry line | keep, shorten |
| 18 | Axioms, and break two each retro | none | too new to score (W66) | a section a retro | keep the list, watch the break step |
| 19 | Roles; technical and taste calls, veto list | case | F327 (the CEO's call over rule k) | a list before each merge | keep |
| 20 | Kickoff: usual way, analogies, hunches | case | hunches became findings throughout `projects/HUNCHES.md` | CEO's time | keep |
| 21 | Data menu before hunches (W30) | none | | one message | keep (CEO asked) |
| 22 | Expectation frame (W16) | none | | a section, and every report follows it | cut, or one line |
| 23 | Analogies when stuck | none | | small | one line |
| 24 | Test rather than argue | none | | under a session a time | one line |
| 25 | Two tests; consistency log | none | F564 found consistency doesn't predict usefulness elsewhere | a run and a row per measure | keep test 2, shorten |
| 26 | Hunch scoreboard, ownership | case | the retro's calibration tables | a row per bet | keep, shorten |
| 27 | A proposed verdict closes itself (W39) | case | many rows "closed as proposed under W39" | none | keep, one line |
| 28 | Odds first | case | `RETRO.md` scores; the CEO's and Claude's calibration | a row before each test | keep |
| 29 | Data-wall check (W26) | case | P28 | a line | keep |
| 30 | Second outcome below margin (W32) | none | P31 is the reason; no result it changed | a second target | keep, one line |
| 31 | CEO's claim first in the odds (W6) | none | scoring design | none | one line |
| 32 | Size as middle and 80% range (W15, W19) | case | coverage 55% to 82% (retro 14) | a range per bet | keep, drop history |
| 33 | Claims first, one exploratory method | case | claims held 8 of 10, methods 2 of 6 (`RETRO.md`) | an extra design | keep |
| 34 | A conditional claim gets a plain twin | case | conditional 1 of 19, additive 10 of 12 | one more test | keep |
| 35 | Retro trigger (W12, W31) | none | | a retro | keep, one line |
| 36 | Sort the backlog; every idea a home (W17, W24, W28, W29, W33) | case | ten closed rows had slipped; batch follow-ups 0 of 15 (P29) | a session's sort | keep the rule, drop history |
| 37 | Score predictions and measure process (W18) | case | merges 13% of tokens led to W21 | token and change counts | keep |
| 38 | Quick groups in the retro (W7) | none | | | one line |
| 39 | Patterns | case | P36, P38 set later bets | a section | keep, one line |
| 40 | Rehearsal (W10) | case | F726, F650, F510 to F522 | re-runs | keep |
| 41 | Dreaming, lenses, floor of 8 (W10, W25) | case | dreams paid 23% against 35% for ideas born in projects | the dreams and their tests | keep (CEO's), shorten |
| 42 | Blind read of dreams (W64) | case | caught a circular test (I901) and a broken null (I924) | one session a round | keep |
| 43 | Pitches and their guards (W34) | case | the CEO picked new experts from them | a section | keep, shorten |
| 44 | New ideas with predictions (step 8) | none | overlaps dreaming | | merge into 41 |
| 45 | Findings update and unshipped list (W68) | case | found two proven things not shipped | a list | keep |
| 46 | How we're working | case | the W changes come from it | CEO's time | keep |
| 47 | Origin tags | case | the dream floor is scored with them | a tag | one line |
| 48 | Findings table, settled only | case | the lists readers above; downstream builds read it | rows per project | keep, shorten |
| 49 | One yardstick | case | F347, F116, F563 | a board run | keep |
| 50 | Search loop paragraph | none | parked | 700 characters read by every session | cut to the link |
| 51 | Two chats and their sessions | case | W21 batched merges; role files hold the detail | | two lines |
| 52 | Assumptions first; brainstorm then build | none | the CEO's preference | messages | one paragraph |
| 53 | Discover, then confirm (vault) | case | F62 reversed on 2025 | the vault stays closed | keep |
| 54 | Case against, every merge | case | reviews changed verdicts (`maps/pass/REVIEW.md`, `game-simulator/REVIEW2.md`); those were reviews more than the author's own section | a section, a review | keep |
| 55 | CEO's spot-check | case | H217 +2.1% to +0.01%; F115 rewritten | CEO's time | keep |
| 56 | CEO sign-off list; git rules, no push | guard | | waiting | keep (CEO's) |
| 57 | Ids above every open branch (W36) | none | the reason is recorded, no save since | a lookup | keep, one line |
| 58 | Earlier-seasons fits and the earlier-seasons check (W27, W14) | case | H178; F953, F973. W14 flagged inputs and has blocked no shipped one | a second walk | keep, shorten |
| 59 | Noise ceiling; backlog look; light exploration | none | F306 records a ceiling that read near 0 and was wrong | a measurement per exploration | keep the ceiling (CEO's), cut the other two to a line |
| 60 | Obvious-input check, planted-effect check, gains per season | case | F563; `RETRO.md` (planted checks missed planted effects, P39); F854 rests on one season | extra runs | keep all three |
| 61 | Definition of done | none | repeats the lifecycle | 1,400 characters | cut to the items the lifecycle lacks |

**Count:** 36 with a case, 20 with none, 5 guards. Where one row holds several charter sentences, splitting them would move the count, so read the share, not the number.

**"No case recorded" isn't "useless".** Rows 30, 31 and 57 are cheap and have a written reason; they have simply not saved anything yet. Rows 1, 2, 7, 14 and 56 are guards. The ones that cost something and show nothing are the expectation frame (22), the noise ceiling's measurement (59) and the definition of done (61).

**How much shorter.** The charter is 44,600 characters. "How we work together" is 24,500 of them, and the retro alone 9,000. Brackets holding who said what and when are 5,600. Moving those to `RETRO.md`, cutting the retro section to its steps (about 4,000 more, partly overlapping), and cutting the definition of done, the search loop paragraph and rows 6, 9, 14, 22, 44 comes to roughly 10,000 to 12,000: **a quarter**. The cost of doing it: the CEO's words would no longer sit beside the rule they made.

---

## Causes (audit part 6)

Every row of `FINDINGS.md` (594) is sorted in [`audit15/finding_kinds.csv`](audit15/finding_kinds.csv). Rule: an input that improves a forecast is a "forecast gain", whatever else was done; a trait's repeat counts as "same person, new team" only if movers are the evidence.

| Kind of evidence | Rows | Share |
|---|---|---|
| Something changed: before and after, or matched | 58 | 10% |
| Same person at a new team | 57 | 10% |
| Other things held fixed | 12 | 2% |
| Two things go together (or repeat) | 74 | 12% |
| A forecast gain | 315 | 53% |
| Method or data | 78 | 13% |

**Hand check.** I read all 594 to sort them (on their first few hundred characters), then re-read 40 drawn at random and changed 2 (F590, F929). That is me checking myself, not a second reader.

**Which kind survived a second look.** A hand-picked list of 47 rows that were tested again ([`audit15/second_look.py`](audit15/second_look.py)). Changed means reversed, marked unclear, superseded or materially reworded.

| Kind | Held | Changed |
|---|---|---|
| Forecast gain | 15 | 9 |
| Method or data | 3 | 1 |
| Go together | 2 | 3 |
| Changed or matched | 1 | 3 |
| New team | 3 | 7 |

So **forecast gains held best, and new-team findings worst**, the opposite of the odds I wrote. Don't read much into it: the list isn't a census, the counts are tiny, and movers are few, so a second look at them often just finds a wide interval. It does say a causal design is not sturdier here merely because it is causal.

### Every "X drives Y" on the pass map

| Claim on the page | Evidence | Kind |
|---|---|---|
| Calls shape the play more than they decide it | F25, variance explained | goes together |
| Pass or run is the head coach's, partly the QB's | F721, F844 | same coach, new or same QB |
| Blitz and coverage are the coordinator's | F565 | new team (six overlapping owners, suggestive); F622 weaker |
| The pair of calls adds nothing | H65, H14 | held fixed, forecast (F1019 since found one pairing) |
| A lineman out, the ball comes out sooner | F656 | **before and after** |
| A backup QB, fewer and shorter passes | F390 | **before and after** |
| The QB has a part in pressure | F305 | forecast gain |
| Offense more than defense in pressure | H153 | goes together (spread of teams) |
| A rusher's pressures are his; a lineman's are his line's | F9, F10 | **new team** |
| The receiver and the design get him open | F503, F995 | **new team** for the receiver; the design: none |
| Play action raises completions | F389 | **matched** (openness as the reason: F1020 since, small) |
| The play caller writes the read order | none | **the CEO's account** |
| Target share moves more with a play caller change than a QB change | F490 | before and after, a hint |
| A longer clock goes with pressure | F32 | forecast, direction unknown |
| Holding time is partly the QB's | F21, F24, F650 | **new team** |
| Scrambling is the QB's | F186, F661 | **new team** |
| Sacks are partly his | F650 | **new team** |
| Depth is the receiver's | F640 | **new team** |
| Bad throws are the QB's | F186 | new team |
| Contested catches don't repeat | F643 | goes together (repeat) |
| Yards after the catch are the receiver's | F641, F981 against F661 | **new team**, contested |

The "who owns it" links rest mostly on movers, which is real evidence about ownership. The **arrows between links** (call to read, clock to pressure, read to outcome) have almost none: that is the page's weak side, and no forecast gain fills it.

### What we already know about causes in the run game

| Claim | Evidence | Kind |
|---|---|---|
| A back's carry share belongs to his backfield | F2, F23, F130 | new team |
| The backfield split follows the lead back, not the coach | F130 | new team (coach moves and lead-back changes) |
| Yards after contact are his; before contact, his line's | F11, F657 | new team |
| Broken tackles are his | F22, F511 | new team (small) |
| Rushing yards over expected repeat only if the expectation sees the blocking | F12 | new team |
| Run defense is the front's, more than the offense's line | F317, F328, F313 | forecast gain |
| Run blocking forecasts games once pulled properly | F306, F327 | forecast gain |
| Net of its carriers, an offense has almost no stuff trait | F521 | goes together (found by looking) |
| A lineman's run credit is his line's | F446 | new team |
| Run defense value follows the player | F441 (movers keep 77%) | new team |
| Teams run more against a poor run defense | F991 | goes together |
| Leading teams call safer plays | F408 | goes together (the score and the calls, F409 couldn't separate them) |
| A single run is mostly noise before the snap; more in the box, fewer yards | F414 | goes together (**the box is the defense's answer**, so this isn't the box's effect) |
| A missing starting lineman barely shows in rushing yards | F928 | before and after (within a team-season) |
| The opposing front moves rushing yards, already carried by efficiency | F927 | held fixed |
| Free data names no blocker | F507 | data wall |

**For the next page:** the run game has good ownership evidence and **very little on arrows**. The one before-and-after design is F928. Ready-made natural changes, none run: a lineman out on yards before contact by gap; a new run-game coordinator; the same back behind two lines in one season; a lead back out on the box count.

---

## The case against this audit
- **The brain test compared a short page with a very long archive.** A fairer test would give the lists' readers a page-sized summary of the lists. As run, it can't separate "maps don't help" from "compression loses information".
- **The questions lean to the page's own tests**, which were chosen because nobody knew the answer. Questions about old findings would have favoured a summary of them.
- **The rules count is mine alone**, from a search of the records. A save nobody wrote down counts as none, and much of what a rule does is stop a mistake from happening.
- **The causes sort used a short cut of each row**, so a design described late in a long row may be missed. "Forecast gain" also absorbs rows with real controls.
- **The second-look result is the weakest thing here.** I chose the 47 rows and judged "changed" myself.
- I wrote the plan's four odds and then scored them.

## For the CEO (through the strategy chat)
1. When you picture the brain helping, is it a page you read, or something a session reads before it forecasts? The test measured the second.
2. For the run game page, which arrow do you care about most: the line to the back, the box to the call, or the score to the call?

## Follow-ups noticed, not done
- F1019 (a blitz and a deep throw pair) came after the map froze and contradicts its "pairs add nothing" for version 2.
