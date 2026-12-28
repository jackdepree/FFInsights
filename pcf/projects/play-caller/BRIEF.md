# Whose habits a unit follows (`play-caller`): brief

**Status:** **agreed** 2026-12-17 (the CEO: "I agree as drafted, please merge"); kicked off, explored and target widened the same day · **Layer:** expert · **Cadence:** retrospective ([template](../_templates/BRIEF.md))

**Origin:** retro 12's pitch I, picked by the CEO, 2026-12-17: "i would like to kick off the play-caller expert to estimate who is calling the plays based on natural experiments." The old parked `play-caller` entry (tendencies that follow a coach) was taken over by `coaching-choices`; this id is reused for the new question.

## The usual way

Professionals don't estimate it. They look it up. Beat writers, press conferences and headset reports name the play-caller, and analytics sites keep a hand-made list each season and pin tendencies to it. In research, a person is told apart from the place they work with **movers designs** (follow people who change employers and see which habits go with them) and **event studies** around personnel changes (does behaviour jump on the date someone takes over?). Mid-season firings are the cleanest event study: same roster, same season, a new caller.

## Analogies

- **The disputed Federalist Papers** (Mosteller and Wallace): both candidate authors had known writing, and small habits ("upon", "whilst") voted on each disputed paper. Here the head coach's and the coordinator's histories elsewhere are the known writing; a team-season's calls are the disputed paper.
- **Managers with style** (Bertrand and Schoar, 2003): executives who moved between firms carried their investment and debt habits with them, so the habits were theirs. Here: does the offense jump toward the coordinator's history or the head coach's?

## The data menu (given at the kickoff)

| Source | What it has | Years | Grain | Known before kickoff |
|---|---|---|---|---|
| Wikipedia staff table (`interim/coordinators`) | `hc_open`, `oc_open`, `dc_open`, final OC and DC, changed-in-season flags | 2006-2024, 608 team-seasons | team-season | opening staff yes; change dates in prose at best |
| ↳ natural experiments | 46 team-seasons with a head-coach change, 14 with an OC change, 8 with a DC change; 24 whose opening and final OC differ | | | |
| ↳ gaps | 91 seasons (15%) list no OC; 9 list the head coach as OC | | | |
| Schedules (nflverse) | home and away head coach per game | 1999-2024 | game | yes: dates every head-coach change to the game |
| Play-by-play | situation, pass or run, shotgun, no-huddle, fourth-down go or kick, two-point tries, timeouts, EPA | 1999-2024 | play | situation yes |
| Participation | personnel, formation, box count, pressure | 2016-2024 | play | at the snap |
| FTN charting | play action, motion, RPO, screens | 2022-2024 | play | at the snap |
| coaching-choices outputs | head-coach and coordinator-season cards: pass rate over expected, readability, aggressiveness, fourth-down policy | 2002-2024 | coach-season | March after the season |

**What free data can't see:** who holds the call sheet; handovers without a title change (a head coach taking the calls back, or giving them up at the bye); OC change dates in machine-readable form; defensive play-calling is documented even less.

## The CEO's hunches (word for word, 2026-12-17)

- **H262** (30%): "I am 30% that we can find roughly 40% of offensive coordinators handle play calling."
- **H263** (70%): "I am 70% confident that we can assign "offensive" or "defensive" to head coaches based on their past roles as coordinators."
- **H264** (50%): "I am 50% confident that given a strong claim to the affiliation of the head coach we can predict that the opposite coordinator is calling the plays, so a offensive head coach will have their defensive coordinator call the defensive plays." Conditional, so its plain twin is **I891** (Claude's).

Claude's odds, the data-wall checks and the pass rules are in [`HUNCHES.md`](../HUNCHES.md) and [`IDEAS.md`](../IDEAS.md). **All three are closed** (W39, 2026-12-17): H262 unclear, H263 held, H264 unclear; I891 killed. The build re-reads H262 and H264 with the new labels (below) but gives them no new verdict: they are the CEO's, and closed.

## Decisions so far

- **Don't wait for coaching-choices' merge** (the CEO, 2026-12-17: "This does not need to wait for coaching choices to merge"). The exploration reads its saved outputs where they sit.
- **Known truth for H263:** the CEO labels head coaches off or def in [`hc_labels.csv`](hc_labels.csv) (73 head coaches with 3+ seasons, 2010-2024). The labels are the CEO's sense of each coach's side, not of who calls the plays (the CEO: "I am less knowledgeable about their play calling ability").
- **Scope:** both sides of the ball (H264 names the defense).
- **H262's unit is the coordinator** (the CEO, 2026-12-17: "H262 means 40% of coordinators"): each OC counted once; team-seasons reported beside it.
- **H264's clear side** (the CEO, 2026-12-17: "yes that past jobs and h263 agree"): the past-jobs rule and the CEO's label agree.
- **The CEO's labels, 2026-12-17:** 25 of 73 head coaches labelled (15 off, 10 def), the rest left blank (unassigned, not a guess). "Sean McCoy: off" is Sean McVay (the CEO confirmed). Anthony Lynn changed from def to off and Sean McDermott kept off after Claude flagged both careers (the CEO: "Change Lynn and McDermott to offensive"). No public play-calling cases (the CEO: "I can't name any instances about play calling"), so the latent class has no direct check beyond the side labels.
- **The direction after the exploration** (the CEO, 2026-12-17: "I think we can expand the scope to your suggestion in 1, we should be careful when estimating who calls the plays. As long as we appropriately label our poor results then everything will be fine."): the target widens to **whose habits each unit follows** (the head coach's or the coordinator's), which free data can see. **Who calls the plays** stays in scope, but only as an estimate labelled weak wherever it fails its checks (it failed the defensive-head-coach check in the first look). A change to what the target means, signed off by the CEO.
- **Defense follows its coordinator** is expected (the CEO: "It does not surprise me that defensive schemes follow the coordinators, especially because more head coaches are offensive minded").
- **Verdicts closed** (W39, 2026-12-17): H262 unclear, H263 held, H264 unclear; I891 killed; I892 logged for the build.

## The question

**Primary:** for each **unit-season** (a team's offense or its defense in one season), how much do its calls follow the head coach's habits and how much the coordinator's? One number per unit-season, between 0 (all head coach) and 1 (all coordinator), with an interval, and a label saying how far to trust it (below).

**Secondary:** who actually calls the plays? Free data can't see the call sheet, so this stays an estimate, **labelled weak wherever it fails its checks**, and it can't be better than the labels let it.

## Why it matters

- **The coach card's key.** Coaching-choices keys every card to the head coach (F725, F726). If a defense's habits belong to its coordinator, the defensive card should be keyed to him, and a new coordinator under the same head coach should reset the forecast (the blitz-rate carry drops from r +0.67 to +0.17).
- **The simulator's calling policy.** `game-simulator` needs to know whose habits to apply when the head coach and the coordinator are both new, or only one is.
- **Honesty about what credit means.** What we credit to coordinators may partly belong to their head coaches (F726 unclear). A share with an interval says how much, and a label says whether to believe it.

## What we expect (W16)

**Analogy: a restaurant.** On offense the menu reads like the owner's (the head coach) whoever is cooking; on defense the kitchen serves the chef's (the coordinator's) own dishes. So this expert finds **whose habits a unit follows**, side by side with the coach card, and does not claim who holds the call sheet.

- **Feeds:** the coach card's key (defense keyed to the coordinator) and the calling policy in `game-simulator`. **Overlaps:** F385, F391 and coaching-choices' card; it shouldn't redo them. **Shouldn't claim:** a betting edge (F727).
- **Offense:** the coordinator's share about 0.3 to 0.4 (the first look: weights head coach +0.40, coordinator +0.18; latent class 0.35). A blend beats the team's own last season by little or nothing.
- **Defense:** the coordinator's share about 0.75 to 0.8 (weights +0.18 and +0.75; latent class 0.81), whichever side the head coach is on.
- **Who calls:** weak on offense, and weak by construction on defense. Expect the labels "weak" or "no signal" for both, and the report to say so plainly.
- **What goes against the frame** gets the detail in RESULTS.md; what matches gets a line.

## Methods

Three ways to build it, each a rung on the ladder below, the third the exploratory one:

1. **A fixed blend** of the two men's histories and the team's last season. Assumes the weights are the same for every unit on a side. Cheap.
2. **A per-unit share by regression:** the same blend, with the weights allowed to move with the head coach's side, the coordinator's tenure and the length of each man's history. Assumes those few things explain who leads. Cheap.
3. **The latent class** (the exploratory method, Mosteller and Wallace's authorship test): each unit-season is "the coordinator's" or "the head coach's", with a probability. Assumes the two men's habits are told apart by the calls, and treats the measures as independent, so its intervals are too narrow (the case against, below). Costs more, and a share near 0.55 to 0.6 means nothing was learned (the planted check).

## The noise ceiling (from the exploration)

| Measure (team-season) | Odd against even weeks r | Season to season r | Fitting noise |
|---|---|---|---|
| Offense pass rate over expected | +0.68 | +0.45 | 3% |
| Offense readability | +0.48 | +0.38 | 12% |
| Shotgun / no-huddle | +0.93 / +0.89 | +0.63 / +0.53 | 1% |
| Fourth-down go | +0.31 | +0.41 | 14% |
| Defense blitz / box | +0.66 / +0.77 | +0.42 / +0.41 | 2-3% |
| Defense pass rate faced | +0.28 | +0.23 | 5% |

Fitting noise is small; the noise is in the football (a team-season's calls are only moderately its own from one year to the next).

**Room:** a hindsight oracle that picks the better of the two histories per unit-season removes 22% of the offense's error and 21% of the defense's. Fake coaches give 3% and 6%. The head coach's history alone removes 10% of the offense's error and nothing of the defense's. Every gain below is read against this room, and against how little of it any real forecast can use.

## Terms

- **Standard terms used** ([glossary](../../docs/GLOSSARY.md)): neutral situation, box count, readability, walk-forward history, vault, planted leak, shuffled null and shuffled copy, crude forecast, coach card, opening coach, range score, EPA. Also used as in coaching-choices: pass rate over expected, blitz rate (five or more rushers), z-score of a call against that season's other teams.
- **New terms this project introduces:**
  - **Unit-season:** one team's offense, or its defense, in one season. About 510 clean ones per side with both men named, 2006-2024.
  - **A man's history elsewhere:** his team-seasons as a head coach, or as that unit's coordinator, at **other** franchises, never shared with the other man, pulled toward the league when thin (shrunk by (1 - r) / r with r the measure's season-to-season repeat, clipped 0.1 to 0.7; decision 0102).
  - **Testable pair:** a unit-season whose head coach and coordinator both have a history elsewhere. 204 offensive and 221 defensive unit-seasons; for H262, 63 of 155 offensive coordinators. A sample of well-travelled pairs, not of everyone.
  - **Habit share (the coordinator's share):** a number from 0 to 1 per unit-season. 0 means its calls follow the head coach's history, 1 the coordinator's, 0.5 equally. Rungs 1 and 2 compute it from the weights, share = w_coordinator / (w_coordinator + w_head coach), negatives clipped to 0, and call it undefined if both weights are under 0.05. Rung 3 computes it as the posterior chance that the unit-season is the coordinator's class. The output says which method made it.
  - **Calls:** a unit-season's plays minus the chance the league situation model gives (fit on earlier seasons only, W27), in z-scores. Offense, neutral snaps: pass rate over expected, readability, shotgun, no-huddle, fourth-down go. Defense: blitz rate and box count (2017 on), and the pass rate offenses choose against it.
  - **Calibrated error:** the mean squared error of calls in z-scores after each predictor gets a slope fit on other seasons (a longer history has a larger spread). 1.0 is about a guess of the league average; lower is better.
  - **The fake-men band:** the habit share (per rung and side) when the two men are replaced by men from other teams of the same season. The gate computes it; a real share inside it means nothing was learned.
  - **Label** (strong, weak, no signal): defined by the written rules below.

## Builds on

| Project | What we use | Why |
|---|---|---|
| `coaching-choices` | Its situation model (calls over the situation's chance), `history.parquet` and cards for head coaches and coordinators; F726 (readability follows a man from coordinator to head coach, r +0.33, 57 pairs, suggestive), F725 (a new head coach's own average forecasts worse than the team's) | The measures and the walk; the card this expert re-keys |
| `schemes-v2` | F385 (how a team plays follows its head coach, how well doesn't), F391 (a defense's faced tendencies follow its DC, not its head coach), F386 | The two findings the exploration confirms and extends |
| `player-opportunity` | F490 (a player's target share drops more when a play-caller changes, suggestive) | A downstream sign that the key matters |
| `wikipedia_staff` table | Opening and final staff 2006-2024, change dates where the words give them | The only source of who held which job |

**Already tried:**
- Event study on mid-season changes (the exploration): head coach 37 events, OC 11, DC 3; nothing moves beyond ordinary drift (slope toward the new man -0.07 on offense, interval -0.25 to +0.15). The interim usually runs the old playbook. **Don't redo it as a main design**; it stays as the planted-effect gate's detector only.
- I891 (the opposite coordinator calls, no condition): killed as worded; the defense half holds (+0.080, +0.004 to +0.149).
- I262 and F412: a defense's blitz **pressure** (the result) doesn't follow a new DC in a usable way; the blitz **rate** (the call) does, in the first look (I892).
- F727: coach cards add nothing to a game's margin or total beyond the lines. **This expert does not bet on the margin.**

## Assumptions

Each is tested or flagged in the report.

- **A man's habits travel.** Tested in the exploration (movers), and the reason the design works at all. Where his history is shared with the other man, it is dropped.
- **Only well-travelled pairs are testable.** 63 of 155 OCs have a history elsewhere, so first-time coordinators, the interesting ones, are left out. Flag: the output labels a unit-season "untestable" instead of guessing, and the report says how many that is.
- **The staff table starts in 2006 and has gaps.** 91 seasons (15%) list no OC; 9 list the head coach as OC. These unit-seasons are dropped, not filled.
- **The table is retrospective.** Opening staff are known by September; titles and change dates come from prose written afterwards. The outputs are a retrospective record (March after the season), never a live feature.
- **The defensive sample is small.** 221 testable defensive unit-seasons, and fewer with charting (blitz and box from 2016-2017: 35 in the first look). Intervals are wide (about +-0.16 at a 50/50 truth). Flag: the label rule widens its demands for the defense, and the defense can't be called "strong" on a width above 0.30.
- **Shared history isn't fully removed.** Two men from the same coaching tree share habits (the case against). Flag: a tree check, below.
- **The head coach's history mixes his coordinators' calls.** A head coach who never calls still predicts his staff through philosophy and personnel. This is why "habit share" is the primary target, and why "who calls" is secondary.
- **A defense's carry can be roster.** A new DC often arrives with new players. The blitz-rate drop isn't proof he calls; the unit-season's habit share is a statement about habits, not a cause.

## Goals

1. A habit share with an interval and a label for every testable unit-season, both sides, 2006-2024, by the simplest rung that earns it.
2. An honest "who calls" estimate for the same unit-seasons, labelled by its checks.
3. The defense keyed to its coordinator in the coach card, if and only if the defensive label is strong.
4. A report of which rung each side needs, so the simulator reads the cheapest thing that works.

## The ladder (rule k: simple first; a tie goes to the simpler, cheaper model)

Every rung is scored on the same thing: the calibrated error of the unit's calls, **walk-forward** (each test season forecast from earlier seasons only), test seasons **2019-2024**, on testable unit-seasons, teams resampled (1,000 times) for the intervals. "Gain" is the percentage cut in squared error against the rung below. A tie is an interval that includes zero (VALIDATION §4), and **the tie goes to the lower rung.** Each rung says which takeaways of the rung below it used (rule k). Pass rules are written here, before any run.

| Rung | What it is | Pass rule (all must hold) | Claude's odds and size (W38 shrink applied) |
|---|---|---|---|
| **R0: the baseline** | The unit's own last season (z-score), with the league's level removed | Always ships as the floor and the comparison. No rule. | Error offense 0.904, defense 0.882 in the first look (own last season; league average 1.080 and 0.932) |
| **R1: a fixed blend** | Own last season, the head coach's history elsewhere and the coordinator's history elsewhere, with **one set of weights per side**, fit on seasons before each test season and frozen for it | (1) Gain over R0 with an interval above zero, **by side**. (2) The gain beats the best of **19 shuffled copies** (each man's history permuted among units of the same side and season). (3) **No reversal on the earlier seasons** (below). (4) The planted-effect gate passes (below). A side that fails (1) ships R0 with the label "no signal" | **Defense:** 50% it clears; +0.8% of the squared error (80% -1% to +3%), after W38 (the first look's DC history beat the team's last season by 2.5% of the squared error alone; the joint fit wasn't measured, so the bet is a fifth of an assumed 4%). **Offense:** 35% it clears; +0.4% (80% -1.0% to +2%). Increments beside the strong baseline start at a fifth of the exploration's size |
| **R2: a per-unit share (regression)** | R1's weights allowed to move with: the head coach's side (past-jobs rule), the coordinator's tenure with this head coach, and each man's history length. Shrunk toward R1 by a ridge penalty chosen inside the folds | Gain over R1 with an interval above zero **and** above the best of 19 shuffled modifiers (the modifier columns permuted among units) **and** no reversal on earlier seasons **and** a planted per-unit difference recovered (below). A tie ships R1 | 20%; +0.2% (80% -0.5% to +1%). A modifier-wise claim is **I893** (below) |
| **R3: the latent class** | Each unit-season is "the coordinator's" or "the head coach's" with a posterior probability; the share is the posterior mean, with an 80% interval | Used for the habit share only if its forecast built from the posterior (the two histories weighted by it) beats R2's with an interval above zero and no reversal. **It always runs** (it is the only source of "who calls"), but ships the habit share only on a pass. A tie ships R2 | 15%; +0.1% (80% -0.5% to +0.6%) |

**The rung that ships is the highest that passes, and never above a rung that failed below it.** If R1 fails on both sides the project ships only R0's floor and the labelled descriptive shares, and the coach card keeps its key (see failure, below).

**Frozen choices, written before any run** (so a result can't change them): the situation model is coaching-choices' (fit on earlier seasons only), the neutral snaps, the shrink of histories, and the test seasons. No rung is tuned on the test seasons.

## Tests

The defaults are in [`docs/VALIDATION.md`](../../docs/VALIDATION.md). What is specific here:

**The planted-effect check (W37), as a gate that runs first.** Before any rung's number is read, its code is run on the real calls with the two men replaced by fake men from other teams of the same season (as in the exploration), with a known effect planted. Per side and per rung:

- **Nothing planted:** the habit share lands inside the fake-men band, and the slopes on each history are within 0.10 of zero.
- **A share planted** at 0, 0.5, 0.8 and 1.0: the recovered share is within **0.10** of the planted one on offense and **0.15** on defense (the first look recovered 0.08, 0.48, 0.73, 0.90 and 0.10, 0.56, 0.76, 0.92 for the latent class, so these bars are met by the old code and held by the new).
- **A per-unit difference** (R2 and R3): coordinator share 0.8 for units whose head coach is labelled defensive and 0.3 for the rest: found with the right sign in at least 90% of 20 draws, at about its size.
- **The mid-season shift** detector stays as the exploration had it: a planted shift at strength 1 is found in at least 90% of draws, and nothing at strength 0 (5% false positives allowed).
- **If a rung fails the gate on a side, that rung's output on that side ships with the label "no signal" at best**, whatever its number.

**Success looks like (each with its yardstick):**

- **The primary:** on defense, R1 or higher beats R0 (the team's own last season) on calls, gain above zero, beats its 19 shuffled copies, held out on 2019-2024, no reversal on the earlier seasons, and the defensive habit share is labelled **strong** or **weak**, not "no signal". A defense keyed to its DC then forecasts next season's blitz rate over expected better than keyed to the team (I892, below).
- **The offense:** the habit share ships with its label whatever it is; "no signal" is a result, not a failure. A rung above R0 on offense is a bonus.
- **The coach-card key:** the defensive card is re-keyed to the coordinator only on a "strong" defensive label. On "weak" it stays keyed to the head coach and the share is reported beside it. Offense keeps the head coach as key.
- **The yardstick read** (crude-forecaster): add the I892 blitz-rate forecast to the crude forecaster's defense-side yards allowed. **A report only**, not a pass condition: the expectation is nothing (F727). Claude's odds: 15% it clears; +0.0% (80% -0.2% to +0.4%) of the yardstick's squared error.

**Failure looks like:**

- The gate fails on a side: that side's shares ship as "no signal" and nothing downstream reads them.
- R1 doesn't beat R0 on either side: the habit share is descriptive only, the coach card's key doesn't change, and the project closes as "the team's own last season already knows it" (a result, kept).
- A rung that beats the test seasons but reverses on the earlier seasons (its interval sits below zero) **doesn't ship** until the cause is found or the CEO gives the go (CLAUDE.md, W14).
- The latent class' share lands inside the fake-men band on both sides: "who calls" ships as "no signal" on both, in the report's first paragraph.

**The earlier-seasons check (W14).** Each shipped rung is also scored on walk-forward seasons **2012-2018** (offense), and, where the charting reaches, **2017-2018** for the blitz and box measures, and 2012-2018 for the pass rate faced. Reported beside the test seasons. A reversal blocks shipping; a tie is reported only.

**A tree check.** Pairs where the two men share a coaching tree (the same head coach in an earlier job) are flagged and the gain is reported without them. Reported, not a gate.

**The shuffled null.** Each history permuted among units of the same side and season, 19 copies. The shuffles are run **after** the planted-effect gate shows they can lose a planted effect (P39: shuffled copies kept the signal twice). A gain must beat the best copy.

**Gains per season (W13).** Every tested input's gain is saved for each test season beside the pooled gain, as a small table in the outputs. A gain carried by one or two seasons graduates flagged small (the CEO, 2026-11-28), and the report names the seasons.

**Seasons.** Staff table 2006-2024 (history start 1999 for calls where it matters). Walk-forward test 2019-2024; earlier-seasons check as above. **The 2025 vault stays closed unless the CEO opens it** (and the staff table ends at 2024 in any case).

**No-noise target** (expert): the unit's calls next season, against the team's own last season, as above. **CEO approves.**

### The labels, by written rule

Written before any run, so a result can't change a word.

**The habit share's label** (per side, set once per run, using the gate's fake-men band for that rung and side):

- **Strong:** the gate passed; the shipped rung beat R0 with an interval above zero and beat its 19 shuffles; no reversal on the earlier seasons; and the share's 80% interval is no wider than 0.30 and sits outside the fake-men band.
- **Weak:** the gate passed and the interval sits outside the fake-men band, but one of these fails: the rung only ties R0, the interval is wider than 0.30, or the earlier seasons tie. A weak share is a description, not a forecast input.
- **No signal:** the gate failed, or the share's 80% interval overlaps the fake-men band.

**Per unit-season:** takes its side's label, then is capped at **weak** if either man's history elsewhere is under 3 team-seasons, and marked **untestable** (no share given, R0 only) if either man has no history elsewhere. The defense is capped at **weak** while its testable sample is under 150 unit-seasons (221 in the first look, so the cap bites only if the charting years drop it).

**The "who calls" label** (the secondary estimate, per side):

- **Checked** (the best it can be): the gate passed, the 80% interval is no wider than 0.30 and outside the fake-men band, **and** it passes the defensive-head-coach check: under head coaches the CEO labelled defensive (or by the past-jobs rule where the labels agree), the offense's share "coordinator-called" is **at least 0.70** with its 80% interval above the fake-men band's top edge (the first look gave 0.49 against a fake-men 0.55 to 0.61).
- **Weak:** the gate passed but a check fails or there is none.
- **No signal:** the share's 80% interval overlaps the fake-men band (a share near 0.55 to 0.6 means nothing was learned).
- **The defense's "who calls" can't be "checked"**: we have no truth for it, so it is labelled **weak** at best whatever the number. This is stated in the output's first line.

Expected in the first look: both sides weak or no signal. H262's 29% (16% to 48%) reads as **weak** or **no signal** by this rule, and the report says so in those words.

## The backlog (every build runs it; odds first)

I892 and every open idea in `IDEAS.md` that fits this data. W38's shrink is applied where the exploration measured a size.

| # | Idea | Claude's odds, middle and 80% range | Run here? |
|---|---|---|---|
| **I892** | A defense's blitz rate belongs to its coordinator: a card keyed to the DC forecasts next season's blitz rate over expected better than keyed to the team or head coach (walk-forward 2019-2024, a planted check first) | **55%.** The exploration measured 8% of the squared error on seasons after a DC change (80% -3% to +18%) and about 2% overall. **W38: a fifth, because it sits beside the team's own past:** middle **+1.6%** after a DC change (80% -1% to +5%), **+0.4%** on all unit-seasons (80% -0.5% to +1.5%). The brief stays at the shrunk size unless the build says why not | **Yes**, it is the defense rung's test on one measure |
| **I893** (new) | Offense: the coordinator's share is smaller under head coaches the past-jobs rule calls offensive than under defensive ones (the first look: 0.37 against 0.49, 54 and 16 unit-seasons) | 55% the sign holds. Middle difference **0.10** (80% -0.10 to +0.30) of share. The exploration measured 0.12 with wide error; kept near it, because it is a trait of the labels, not an increment beside a strong baseline, so W38 doesn't apply (flag) | **Yes**, it is R2's first modifier |
| **I894** (new) | Offense: the unit's calls carry from one season to the next less with a **new head coach** than with a new OC under the same head coach (the offense's version of the defense table: r +0.67 with both kept, +0.17 with a new DC) | 70% the sign holds (offense follows the head coach). Middle gap in r **+0.15** (80% 0.00 to +0.30). The exploration measured the carry only for the defense; the offense figure is Claude's gut and is not shrunk (nothing was measured) | **Yes**, cheap, on the pass rate over expected and readability |
| I782 | A new head coach's first season as a blend of his card and the team's past, weighted by where his card was built | Claude, 2026-12-13: 50%; +0.1% of log loss on first seasons over the team key (80% -0.1% to +0.3%) | **No.** Its home is `game-simulator`'s build (unrun), and it needs the simulator's pass-or-run harness. This build's R1 weights give it the blend's weights |
| I780, I781, I783 | Down-and-distance bins plus slopes; a recent league level in the situation model; fourth-down grades with the offense's own execution | I780 70%, +0.2% of log loss (80% 0.0% to +0.3%); I781 80%, +1.5% (80% +0.5% to +2.5%) (Claude, 2026-12-13); I783 as in its row | **No.** Coaching-choices' policy rungs, home `game-simulator`; not about whose habits |
| I419 | A head coach's efficiency arrives in his second season | 20% the carry is above stayers'; +0.1% of the team board's squared error (80% -0.2% to +0.5%) (Claude, 2026-12-01) | **No.** Efficiency, not calls; home night batch N21, and it needs team-strength's walk |
| I411, I382 | One shift table for every change (head coach and coordinator among the kinds); the new starter's time with the coach | I411 40% it ties or beats; about +0.3% (80% -0.2% to +0.8%); I382 30%; +0.5% (80% -1% to +2%) (Claude, 2026-12-01) | **No.** Team-strength and the games 1-4 rows; home N21 |
| I786b, I789b | The head coach's pass lean and readability, with designs that can see a small effect | I786b 25% it adds, +0.2% (80% -0.5% to +1.0%); I789b 8%, +0.05% (80% -0.15% to +0.3%) (Claude, 2026-12-15) | **No.** Their homes are N23; this build's planted gate could serve them later, and the report names it |

The report lists any backlog item it didn't run with its reason. I893 and I894 are new ids, above I892 (and above the highest on every unmerged branch, W36: I892, F882, H264). **They need logging in `IDEAS.md` when the brief is agreed**, with this build as the home (the strategy chat does it; this draft doesn't edit the ideas file).

## Inputs and outputs (interface card draft)

| | |
|---|---|
| **Inputs** | `interim/coordinators` (`wikipedia_staff`: opening and final staff, dated changes where the words give them, 2006-2024), `game.schedule` (head coach per game), `play.pbp` through the gateway, `play.participation` (defense, 2016 on), coaching-choices' `history.parquet` and `cards.parquet` and its saved situation model. The CEO's `hc_labels.csv` is used only as a **check**, never as a feature. Each source's known-at is in `docs/DATA_SOURCES.md`; the staff table is retrospective prose |
| **Grain** | Unit-season: team, season and unit (offense or defense) |
| **Outputs** | `outputs/play-caller/<run_id>/`: `shares.parquet` (season, team, unit, hc, coordinator, method, share_coordinator, q10, q90, label, thin_flag), `whocalls.parquet` (the same with its own label and which checks it passed), `history.parquet` (walk-forward forecast of each measure per rung, with q10/q50/q90), `gains.parquet` (gain per rung per test season), `gate.json` (planted-effect results and the fake-men bands), `checks.txt` |
| **Interval** | An 80% interval per share, from teams resampled (rungs 1-2) or the posterior (rung 3) |
| **Cadence** | Retrospective: the record of a finished season |
| **Known at** | March after the season. The staff table's titles are prose written afterwards, so no row is a live feature |
| **How to use it** | The habit share is a description and a **key** for the coach card (the defense's, only on a strong label; the offense keeps the head coach). "Who calls" is a labelled estimate, never a feature on its own, and not read by the simulator |
| **Feeds** | The coach card's key in `coaching-choices` (re-keying the defense on a strong label); the calling policy in `game-simulator` (whose habits a new staff inherits) |

## How it will be used

- **The coach card:** one key per side, set by the label: defensive card keyed to the coordinator on "strong", otherwise as before.
- **The simulator:** reads the habit share with its label, never "who calls".
- **The CEO and friends:** a table of every team-season with the share, an interval and a label. Anything labelled weak or no signal says so on its face, in words.

## Plan

- **Build:** one overnight build in the build chat (Sonnet, medium effort; Opus reviews and merges). Order: the gate first, then R0 and R1, then R2 and R3, then the earlier-seasons check, the gains per season, the labels, the backlog items, and the outputs. Time box: one session; code goes in the package (`experts/play_caller/`), tested.
- **Rungs planned:** R0 to R3. The ladder stops when a rung doesn't beat the one below, and R3 still runs for "who calls".
- **Not planned:** the mid-season event study as a main design; a new data source (call sheets, headset reports); the margin (F727).

## The case against

- **The testable pairs are a special group.** First-time coordinators are left out. The shares don't apply to them, and the output says untestable.
- **Shared history isn't removed.** A coordinator who learned under this head coach at another team shares habits (the tree check reports it, it doesn't fix it).
- **The head coach's history mixes his coordinators' calls**, so a head coach who never calls still predicts his staff. The primary target is habits, not calls, for this reason.
- **Defense carry can be roster.** A new DC arrives with new players.
- **Measures overlap** (pass rate and shotgun) and the latent class treats them as independent, so its intervals are too narrow. The gate's width bar (0.30) is wider than the exploration's offense interval for this reason.
- **The offensive labels are the CEO's sense of each coach's side**, not of who calls, and H263 is nearly circular (a coach's reputation mostly comes from his past jobs). The defensive-head-coach check rests on 2 to 3 coaches' worth of seasons.

## Technical calls made in this draft (the CEO's veto)

1. The test seasons are 2019-2024 and the earlier-seasons check 2012-2018, matching coaching-choices' walk.
2. A single habit share (the coordinator's, 0 to 1) rather than two numbers; the head coach's is one minus it.
3. The gain's yardstick is the calibrated error of calls in z-scores, with teams resampled; the crude forecaster is a report only (F727).
4. The label thresholds (interval width 0.30, a fake-men band, 0.70 for the defensive-head-coach check, caps at weak for under 3 team-seasons or a defensive sample under 150) are Claude's, set from the first look's numbers, so a label is a rule and not a feeling. The words (strong, weak, no signal) are a taste call, in the questions.
5. Rungs: a fixed blend, then regression, then the latent class, and a tie goes to the simpler one (rule k).

## The CEO's answers (2026-12-17, at agreement)

The CEO, 2026-12-17: "1; that is enough. 2; if The Who calls passes the noise threshold rule then it ships with its label. 3; we can keep this one time data idea for version two, we can collect the data one time then make a simple model that makes a prediction on known labels to apply to the future years. 4; we can wait for my approval after the build. I agree as drafted, please merge"

1. **Labels:** strong, weak and no signal are enough. No more shades.
2. **"Who calls" ships in the outputs with its label only if it passes the noise threshold**, meaning its label isn't "no signal" (the gate passed and its 80% interval sits outside the fake-men band). Otherwise it stays in the report only.
3. **No hand list in this version.** The one-time list of known play-callers goes to **version two** (`play-caller-v2`, I895): collect it once, fit a simple model on the known labels, and apply it to the other years. Collecting it needs the CEO's yes on a new data source when v2 starts.
4. **No automatic re-key.** A strong defensive label doesn't switch the defensive coach card to the coordinator. That waits for the CEO's approval after the build.

## Open questions for the CEO (taste calls; answered above)

1. **Are the three label words enough?** Strong, weak, no signal, set by the written rules above. If you'd rather have more shades (for instance "usable with care" between strong and weak), say so before the build.
2. **Should "who calls" ship in the outputs at all, or sit only in the report?** I'd ship it with its label so nobody has to look it up; the simulator never reads it. The alternative is the report only, so the card stays clean.
3. **Do we stay on free data for "who calls", or approve a one-time hand list?** A list of known play-callers per team-season, built once from public reports, would be a new data source and needs your yes; you said you can't name any cases yourself, so the default is no.
4. **On a strong defensive label, re-key the defensive coach card to the coordinator at once, or leave it for you to approve after the build?** It changes what the card means, so it needs your sign-off either way.
