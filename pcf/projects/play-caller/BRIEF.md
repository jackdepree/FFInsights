# Who calls the plays (`play-caller`): draft brief

**Status:** idea, kicked off 2026-12-17 in the strategy chat. Draft: the exploration and the agreed brief fill in the rest ([template](../_templates/BRIEF.md)).

**Origin:** retro 12's pitch I, picked by the CEO, 2026-12-17: "i would like to kick off the play-caller expert to estimate who is calling the plays based on natural experiments." The old parked `play-caller` entry (tendencies that follow a coach) was taken over by `coaching-choices`; this id is reused for the new question.

## The question

For each team-season, and each stretch within a season, who calls the plays: the head coach or the coordinator? Free data never says. The coach card is keyed to the head coach, and coordinator cards don't carry to new jobs (F726, unclear), so what we credit to coordinators may partly belong to their head coaches.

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

Claude's odds, the data-wall checks and the pass rules are in [`HUNCHES.md`](../HUNCHES.md) and [`IDEAS.md`](../IDEAS.md).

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

## Open (for the exploration and the agreed brief)

- What we expect (the expectation frame, W16), the noise ceiling, the pass rules' final wording, the planted-effect check for the attribution null (W37), and the success and failure tests.
