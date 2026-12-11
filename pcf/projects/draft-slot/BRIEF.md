# Draft slot: what a draft pick causes

> **Status: brief agreed 2026-12-11 (the CEO: "Yes I agree to the brief"), including the no-noise target; conditional.** Kickoff 2026-12-10 (retro 11's pitch B); hunches H215-H221, all closed; two looks ([EXPLORATION.md](EXPLORATION.md)). The CEO, 2026-12-11: "I think we should always explore causality, but if i744 fails then we will back-fall this expert to a rookie usage prior as the direction for the build, so keep the brief conditional." **The build opens with the causal gate (I744); its result picks between the two directions in "The build" below.**

## The usual way

Teams, analysts and dynasty players read draft capital as a measure of talent: a higher pick gets more snaps, more targets and a longer career, and draft-capital models (the rookie models behind dynasty rankings, NFL draft value charts such as Jimmy Johnson's and the Massey-Thaler surplus curves) treat that as the scouts' signal coming true. The academic side asks the causal version: does where a player was picked change how he's used, beyond how good he is? Economists answer it with a regression discontinuity: players picked just either side of a cut (the round line, or the round-1 contract with its fifth-year option) are nearly the same players, so any jump in playing time at the cut is the pick's effect, not the talent's. The best-known result is Camerer and Weber (1999) in the NBA: higher picks got more minutes than their play earned (a sunk-cost effect); later NFL work (Massey and Thaler) found teams overvalue the top picks.

## Two analogies

- **College admissions at a test-score cutoff:** students one point above and one point below a scholarship line are the same students, so the gap in their later earnings is the scholarship's effect. The round line is our scholarship line.
- **The sunk-cost fallacy in a business:** a company keeps funding the project it paid most for. A team may keep playing the first-round pick it paid for, and the question is whether that shows in snaps, and for how long.

## The data menu (plain facts; no ideas yet)

| Source | Level | Years | Main columns | Known when |
|---|---|---|---|---|
| Draft picks (`load_draft_picks`) | player | 1980 on; 6,387 picks 2000-2024 (6,109 with a `gsis_id`) | season, round (7 a year), pick, team, position, college, age at the draft; career summaries (games, seasons started, Pro Bowls, All-Pro, approximate value `w_av`, `car_av`, `dr_av`) | The day after the draft; the career summaries are hindsight and can't be inputs |
| Contracts (`load_contracts`, OverTheCap) | player-contract | Signing years through 2026; 54,222 rows | years, value, average a year, guaranteed money, cap share, draft round and overall pick; season and contract history | Our snapshot date (only the year signed is in the row) |
| Combine (`load_combine`) | player | 2000 on; 8,320 rows through 2024 | height, weight, 40, bench, vertical, broad jump, cone, shuttle; draft team, round, pick | The day after the combine |
| Snap counts (`load_snap_counts`) | player-game | 2013 on | offensive, defensive and special-teams snaps and shares | The day after the game |
| Participation and play-by-play | play | 2016 on (participation); 1999 on (play-by-play) | who was on the field; every play's outcome, EPA | After the season (participation); the day after (play-by-play) |
| Weekly rosters and depth charts | player-week | 2002 on (rosters); 2001 on (depth charts) | status, position, depth order | The start of the week |
| Player stats, NGS (receiving now signed off), PFR advanced | player-game, player-week | 1999 on; 2016 on; 2018 on | production, separation, coverage | The day after |
| Trades and transactions | transaction | 2002 on | who moved, when | The trade date |
| Our own experts | player-season | Their walk-forward histories | roles-archetypes v2 codes, VOE job values, qb-talent, aging's survival, availability | Each history's own known-at |

**What free data can't see:** the team's draft board (where a player was ranked before the pick), college film grades, medical flags at the combine, and practice reps. A pick's rookie contract is set by the 2011 wage scale, so before 2011 the contract jump at the round line was different.

## The CEO's hunches (2026-12-10, word for word)

> "I want to explore all positions regardless of offense or defense. I am 40% confident that there is a usage jump after a round ends or at the beginning of a new round in the draft. I am 30% confident that some positions have higher usage in the early rounds (1,2,&3) compared to other positions. I am 20% confident that some positions have mixed effects of usage across the rounds as they progress, so wide recievers drafted in the first round might have a higher than the round's average usage compared to those drafted in the later rounds. I am 40% confident that sophomore (second year after drafted) usage is more highly correlated with draft capital than rookie usage. I am 60% confident that some positions, like tight ends, have lower than expected usage in their rookie season and then gradually increase their usage over their career - relative to their draft position. I am 90% confident that draft capital is allocated disproportionately to some positions like quarterback."

| Hunch | The claim | The CEO | Claude, as worded | The test, in one line |
|---|---|---|---|---|
| H215 | A usage jump at a round line | 40% | 20% | A regression discontinuity at each round line, beyond placebo lines inside the rounds |
| H216 | Early-round usage differs by position | 30% | 85% | Rounds 1-3, usage relative to the position's starters, beyond shuffled copies |
| H217 | The pick curve bends differently by position (WRs in round 1) | 20% | 55% | A position x pick interaction, held out on 2021-2024 (plain twin I740, 97%) |
| H218 | Year two follows draft capital more than year one | 40% | 35% | The same players' correlations with pick, year 1 against year 2 |
| H219 | Some positions (TEs) start low and grow into their slot | 60% | 70% | Residuals from one pick curve by career year, cut players at 0 (plain twin I739, 45%) |
| H220 | Draft capital goes disproportionately to some positions (QBs) | 90% | 95% | Each position's share of draft value over its share of starting spots |

The full pass rules, sizes and Claude's reasons are in the `HUNCHES.md` rows, written before any run. **Data wall:** all six are observable in free data.

**Usage, defined for every hunch** (a technical call, open to the CEO's veto): his share of his team's snaps on his side (offense or defense; special teams for kickers, punters and long snappers), per season, from snap counts. Draft classes 2013-2024, seasons through 2024. A drafted player who is off every roster counts as 0, so a bust being cut doesn't vanish from the data (otherwise the survivors make every curve look better).

## The football claims first, then the methods (2-3 ways, one exploratory)

1. **The plain curve (the simple version, rule k):** usage on log pick, with position levels, then position x pick, by career year. Least squares with shrinkage. It answers H216-H220 and is the baseline the others must beat.
2. **The regression discontinuity (the standard causal design):** at each round line, local linear fits either side, with placebo lines at every pick inside the rounds. It answers H215, and says whether the round number itself causes anything.
3. **Exploratory: a difference in discontinuities around the 2011 rookie wage scale.** Before 2011, a top pick's contract was far larger; since then the round-1 step is smaller but carries a fifth-year option. If a jump at the round 1/2 line is the money (sunk cost), it should change in size across 2011. Snap counts start in 2013, so this arm reads **depth-chart starts** (2001 on) as the usage outcome on both sides of 2011. What it assumes: depth charts mean the same thing before and after 2011, and teams' drafting didn't change for other reasons at the same time. Cost: one extra session.

Claude's lean: all three, in that order, since the curve is cheap and the other two read off it. The CEO may bring a method of their own.

## What we expect (W16)

**The analogy: a store's price tag.** Draft capital is the price the team paid. A price tag mostly tells you the quality (smooth: better picks play more), and a little of it is the store wanting to justify what it paid (a jump at the line, the sunk cost). We expect the quality part to be large and smooth, and the sunk-cost part small or invisible at this sample size.

- Pick explains a lot of rookie usage (I740: about +20% of the squared error over position alone).
- Positions differ a lot in how fast their rookies play (H216), and QBs, TEs and tackles grow into their slot (H219).
- A jump at a round line is small, about 2 points at the round 1/2 line, and likely inside the noise (H215).

**How it sits with the other experts:** it feeds `prospects` (still an idea), `player-opportunity`'s rookie rows (I493 already uses draft round) and dynasty values; it overlaps aging (years in the league is aging's clock) and should not redo aging's survival curves, only add the pick's effect beside them.

---

## The noise ceiling

From the first look: rookie usage is 97% reliable within a season (odd weeks against even, r 0.95). Pick and position explain 41% of relative rookie usage held out (2021-2024 classes, fit on 2013-2020), position alone 4%. A forecast moves by 0.02 when the training rows are resampled, against the target's spread of 0.40. **So about 55% of the variance is real and unexplained by the draft:** the room for anything this expert adds.

## The question

How much will a drafted player play in each of his first four seasons, and how much of that is the team's intent, shown by where it picked him and what it had at his position?

## Why it matters

Every rookie and second-year projection (redraft, dynasty, best ball) starts from draft capital, and PCF has no versioned rookie prior: `player-opportunity`'s rookie rows read only the draft round (I493). A calibrated prior with ranges, by position and career year, is what dynasty values and the offseason board need first.

## Terms

- **Standard:** draft pick, round, snap share ([GLOSSARY](../../docs/GLOSSARY.md)).
- **Usage:** a player's share of his team's regular-season snaps on his side (offense, defense; special teams for K, P, LS), over the season's games; 0 when he has no snaps (cut, inactive, hurt all year).
- **Relative usage:** usage over the median usage of his position group's starters (QB 0.91, OL 0.86, DB 0.73, LB 0.71, edge 0.66, TE 0.65, WR 0.63, interior DL 0.54, RB 0.52, specialists 0.32), capped at 1.5. It puts every position on one scale: 1.0 is a typical starter.
- **Vacancy:** how much of his group's starting usage his new team didn't have locked in before the draft (the second look). **Contract vacancy** (I744) counts an incumbent as gone if his contract ran out after the season and he didn't re-sign with the team.
- **Career year:** 1 is the draft season.
- **The flexible pick curve:** usage by bins of 8 picks (or a monotone spline), never log pick alone, which undershoots every round-2 pick by about 0.10 (the second look).

## Builds on

| Project | What we use | Why |
|---|---|---|
| `participation` (snap counts) | season snap shares | the target |
| `timeline` | the draft's known-at (the day after the draft) | point-in-time |
| `aging` | years in the league as the clock (F140) | career years 2-4; don't redo aging's survival curves |
| `player-opportunity` | its rookie rows (I493, decision 0081) | the yardstick downstream |
| `roles-archetypes` v2 | not read | a rookie has no codes yet (D11's I732 tries the combine) |

**Already tried (the two looks):** a jump at the round line (none, and the line swaps the team); the 2011 wage scale (no change in the line's jump); vacancy beside the pick (adds nothing, both measures); draft capital x vacancy (no, and reversed: a top pick plays wherever he lands); the within-team round comparison (a curve artifact). **Don't redo them.**

## Assumptions

- The draft table's positions are the player's real group (rosters mislabel the front seven; flagged where they disagree).
- Usage is mostly the team's choice; injuries count as unused, which the team didn't choose (a stated limitation, and a possible split with `availability` later).
- Contract rows give only the year signed: a re-signing in the draft year counts as before the draft, though some come after (I744's leak, flagged).

## Goals

1. **The causal gate:** does a pre-draft vacancy from contracts add to rookie usage beside the pick (I744)?
2. **The prior:** expected usage and relative usage for every drafted player in career years 1-4, with 80% ranges, at the draft.
3. **The team-intent table (descriptive, either way):** for each pick, the room at his position before the draft and how far the pick followed need (I743's finding), so a user can see what the team was saying.

## The build

**Step 1, the causal gate (I744, run first, odds and rule as written in `IDEAS.md`):** contract vacancy beside log pick and position on relative rookie usage, fit 2014-2020, held out 2021-2024; holds if its gain's 90% interval is above zero and it beats 19 shuffled copies.

- **If I744 holds: the causal direction.** The expert is the prior below **plus** contract vacancy as an input, and a second, causal reading: the effect of an open room on usage by pick (the second look's direction: it should matter for later picks), estimated within team-drafts and checked against the copies. The team-intent table carries it.
- **If I744 fails: the rookie usage prior** (the CEO's fallback). The prior below, with the team-intent table as a description and no vacancy input.

**The prior's ladder (rule k; a tie goes to the simpler rung):**
1. Baseline: mean relative usage by position group and career year.
2. Linear: log pick, position levels, career year.
3. Structured: the flexible pick curve by career year, position x pick slopes (H217) and position growth by career year (H219, I739), shrunk toward the pooled curve.
4. Trees: gradient boosting on pick, round, position, career year (and contract vacancy if step 1 holds).

The rungs' takeaways carry up: the flexible curve from rung 3; position slopes are real (+2.1%); the room adds nothing beside the pick unless I744 says so.

## Tests

- **Success:** the chosen rung beats the baseline and 19 shuffled copies (pick shuffled within position and class) on held-out classes 2021-2024, career year 1 (years 2-4 reported; year 4 has two test classes); 80% ranges cover 75-85%; the earlier-seasons check on classes 2017-2020 doesn't reverse.
- **Failure:** no rung beats the linear one (the linear prior ships), or ranges cover outside 70-90%.
- **No-noise target (the CEO approves):** next season's relative usage for drafted players in career years 1-4, against the baseline (position x career-year mean). **Downstream:** `player-opportunity`'s rookie rows, the prior against draft round alone, on its rookie board.
- **Seasons:** classes 2013-2024 (snap counts start in 2013); the 2025 vault stays sealed.

## Inputs and outputs

- **Inputs:** the draft table (known the day after the draft); snap counts (the target); contracts (I744; our snapshot date, year signed only); rosters and snap counts of the season before (vacancy).
- **Outputs:** per drafted player and career year 1-4: expected usage and relative usage, an 80% range, and (if step 1 holds) the vacancy term; the team-intent row per pick. A walk-forward history by draft class (each class predicted from earlier classes only), versioned.

## How it will be used

`player-opportunity`'s rookie rows, `prospects`, `dynasty-values` and the offseason board. **Cadence:** `offseason_events` (the draft), updated once a year.

## Plan

One build session: step 1 (the gate, about an hour), then the ladder. Build bets and odds are written in the build's `BUILD_BETS.md` before any run.
