# Night batches: where every open idea lives

> W17 (retro 5, the CEO, 2026-11-27: "We can not afford to constantly have ideas in the backlog"). Every open idea in [`IDEAS.md`](IDEAS.md) has a home. The home is either a project we will build, whose build tests it, or one of the night batches below. A night batch is a named build-chat session that runs a group of ideas overnight. An idea that fits neither is closed as "not planned", and it can be reopened. A new idea gets its home when it is written: its Status cell names the home, and this page lists it.

**How a batch runs** (the build chat, at night, from this page and the ideas' rows):
- **Odds first.** Every idea already has its odds in `IDEAS.md`. A batch adds a pass rule for each idea to its script's header before the run, and it doesn't change the odds.
- **Discovery only.** The 2016-2024 test seasons; the earlier-seasons check where the walk has them (W14); gains per season (W13). The 2025 vault stays closed.
- **Every row closes in the same commit as its result** (W9): Graduated (into a project's brief or a finding) or Killed, with one line. An idea that turns out to need more than the night goes back with a new home and the reason.
- **The report** is `projects/retro/batches/<batch>.md`. Each idea gets a start and end time, so its tokens can be charged to it (W18). The report gives one line for each idea that matched its odds, and detail for each that didn't (W16).
- **The merge** needs the CEO's yes in the morning, as with any build.

**When batches run** (the CEO, 2026-11-27: "Builds should take priority because they tend to carry more ideas with them, but we can always queue batches of ideas to test after builds are complete or after a 5 hours reset of usage"):
- **Builds come first.** A night with an agreed brief runs its build.
- **A batch fills the spare time:** after a build finishes within its night, or when the 5-hour usage window resets and no build is waiting. It takes the next batch in the order below.
- **A batch never delays a build.** It stops at an idea boundary, closes what it finished, and leaves the rest open with the same home.

**Sorted 2026-11-27** (the CEO: "Ok let's find homes for the backlog."). There were 59 open ideas. 57 got a home and 2 closed as not planned (in `IDEAS.md`'s Killed table).

## Homes in a build

| Build | Ideas | Status |
|---|---|---|
| **`aging`** | I157 (killed), I158 (held in part), I188 (built in `pcf.validation`), I200 (killed, 2026-11-28, the CEO's ask): all closed by the build | Built 2026-11-27; the CEO's spot-check of snaps left done 2026-11-28 (`projects/aging/SPOT_CHECK.md`); the CEO's answers in (the scale at every position; the below-40% miss a known pattern); merge approved |
| **`career-snaps`** | I201 (snaps left's remaining bias: the share forecast on an unweighted count), I202 (whole-number ranges for seasons left), I205 (draft round in the life table) | Reads aging's history (registry); not kicked off |
| **`player-opportunity`** | I5 (rookies improve in their first season), I145 (distillation into the crude forecaster: a yardstick change, so it needs the CEO's yes first), I149 (players add up to their team), I152 (role drift), I184 (expected attempts from a forecaster), I191 (usage momentum, graduated small from N1, carried mostly by 2021: to confirm on rest-of-season rushing); from N1, homed here (the CEO, 2026-11-28: "they should go into player opportunity build"): I138 (`active` recalibrated on listed rows), I51 (a probable starting QB, published on QB rows), I220 (starters and backups off a bye, with the CEO's H135) | The registry's next composite; it isn't kicked off. It waits for the CEO's pick of what comes after aging |
| **`environment`** | I194 (wind and rain beyond the closing total), I195 (the cold mix beyond the lines), I210 (the market moves toward the wind), and the CEO's H128 | Built 2026-11-27 (`environment/RESULTS.md`): I194 and I210 graduated (F150-F152), I195 killed, I56's build form failed (its pace form stays in N4), H128 proposed failed (the CEO closes it). Follow-ups I211 (N11) and I212-I215 (N12) |
| **`qb-talent`** | I196 (the one-step credit split, with the next-season context), I197 (the style ability as a feature), I198 (do CPOE and EPA follow a mover), I199 (his value in points against the market's spread), I221 and I224 (pooling and the play-by-play rating, graduated from the fifth look: the in-season update and a next-season rung) | Brief agreed 2026-11-28 with the fifth look's five changes (I222, I223 and I225 closed; H136 re-tested in the build). **The CEO's go, 2026-11-28: "Yes it can trigger after aging tonight"** (aging's build is done and merged) |
| **`line-play`** | I99's line part (reads the build's outputs); I81 stays in N8 (rung 3 covers part of it) | Brief agreed 2026-11-30 (the CEO: "A"); **the CEO's go for tonight's build**. Branch `pcf/line-play` |
| **`market`'s exploration** | I150 (the market's update from open to close as a target) | Waits for odds-collection's lines (free lines only) |

## The night batches

In the order Claude proposes. The first three feed player-opportunity and the yardstick most directly. Sizes are per batch: "quick" is under an hour an idea, "session" is a few hours.

| # | Batch | Ideas | Shared code and data | Size | What we expect (W16) |
|---|---|---|---|---|---|
| N1 | **Participation v2** (**run 2026-11-28**, [`retro/batches/N1.md`](retro/batches/N1.md): I138, I51, I191 graduated; I11, I15, I16 killed; I220 new) | I11 (bye weeks over-forecast snaps), I15 (share adjusted for the game's margin), I16 (players' script tendencies), I51 (a probable starting QB), I138 (recalibrate `active` on Questionable rows), I191 (usage momentum within a season) | participation's champion and harness runner; availability's report table | A night | Participation as a well-tuned engine: most tweaks tie. About 2 of 6 pay, with I138 the likeliest |
| N2 | **Stabilization v2** | I173 (movers' pull, and where the new team adds), I183 (the opponent-adjusted faced rate), I186 (the trend for teams), I189 (k from the role, not the position), I203 (aging's share in the next-season ridge), I229 (why QB and TE touch share's career stage ties before 2016; W14's flag, the CEO's fix) | stabilization's pulls and walks; the role table | A night | Second pulls and trends paid there before (F124), so about 2 of 4 pay, small |
| N3 | **Saved walks** | I66 (blend trees with the linear rung, context-live), I103 (trees for opportunity-quality's other horizons), I117 (trees for td-expert's other forecasts), I119 (a game's chance of 2+ touchdowns without a Poisson), I120 (a QB's season of thrown touchdowns as a mixture), I139 (the COVID reserve codes, read right) | each built expert's saved features and walks | A night (quick each) | Trees win where they won before (rushing, next game) and tie elsewhere: about 3 of 6 pay |
| N4 | **Misses after a change** | I41 (a new head coach's defense), I54 (the offense's rating lags a QB change), I56 (teams run more after a bye), I68 (a new starting QB's first games), I85 (ranges after a QB change), I148 (fast traits as a change alarm) | team-efficiency, pace, Elo and the crude forecaster's walks; I47's change flags | A night | The misses are real (they've been measured twice), but they're few games: about 2 of 6 pay, on the rows after a change only |
| N5 | **Team ratings** | I31 (series success rate), I32 (more shrinkage for pass defense), I42 (rest-of-season ranges for whole-season shifts), I115 (Elo over a rest-of-season window, with roster inputs; the CEO routed it to Elo's next build), I127 (teams hit by injuries rebound), I227 (the opponent in every next-game player forecast; retro 6's dream) | Elo and team-efficiency's walks; availability's games lost | A night | Elo and team-efficiency are hard to beat: about 1 to 2 of 5 pay |
| N6 | **Harness and ranges** | I1 (wider ranges where ECR's experts disagree), I45 (count the seed's luck in the no-noise interval), I52 (real but redundant traits widen ranges), I62 (a post-game mode for the shared harness), I64 (refit each week), I72 (FTN's "0 pass rushers" as missing), I226 (the league's drift in every long walk; retro 6's dream) | `pcf.validation` and the harness | A night | Tooling more than findings: I45 and I62 change the code every later build uses (a shared-module change, so the CEO sees it before the merge) |
| N7 | **Coaches and calls** | I21 (stayers for coaches), I71 (a defense's call pattern as a scheme trait), I88 (aggressiveness as a read of strength), I93 (propensity models for the calls) | schemes-v2's tables, context's calls, the coach table | A night | Coaches' traits repeat but rarely pay (H78, I86): about 1 of 4 pays |
| N8 | **Nearest outcomes** | I81 (linemen's absences on pressure), I92 (expected yards after contact per game; the CEO's addition 2026-11-26), I99 (measure each player on the outcome nearest his job, then compose upward), I204 (H80 under the pull-back) | skill-over-expected's and context-retro's tables, participation's on-field lists | A night, maybe two | The AlphaGenome bet: nearer outcomes are less noisy. About 1 of 3 pays, most likely I81 |
| N9 | **Causal player value** | I77 (double machine learning for rotating players), I78 (synthetic control for each long absence), I82 (playing time as the coaches' read of skill) | participation's on-field lists, skill-over-expected's outcomes | A night, maybe two | The exploratory methods. Methods have paid less often than football claims (retro record), so about 1 of 3 pays |
| N10 | **Real but unpaid** | I141 (every real-but-unpaid measure scored on every board it wasn't built for), with the CEO's H6 inside it | `score_input` and the 19 copies; every saved measure | A night | Most measures stay unpaid; 2 to 4 of about 40 find a board where they pay |
| N11 | **After 2026** | I6 (ECR over-projects top players who play while questionable), I8 (ECR under-projects players at home), I211 (the wind bet, live, at the forecast's real lead) | ECR and the 2026 season | Quick | Runs once 2026's data is in (February 2027): these need a season no test has seen. About 1 of 2 holds |
| N12 | **Environment v2** | I212 (rain as any measurable rain, beside the close), I213 (a level that follows the league, for the play mix), I214 (two taxes: the weather's and the schedule's, both inside environment: the CEO, 2026-11-28), I215 (the tax on the player yards boards), I228 (why dropbacks' tax goes to 0 before 2016; W14's flag, the CEO's fix) | environment's package (`pcf.experts.environment`), its walks and the yardstick's `score_input` | A night | I213 fixes runs' drift (65%); I212 30%; I215 counts on passing (60%); the gains stay small (0.2-0.8%) |

## Homes in a retro

| Retro | Ideas | Why there |
|---|---|---|
| **Retro 6, step 2** (**run 2026-11-28**, both killed: `RETRO.md`, retro 6 step 3) | I147 (seasons won as a vault-risk test), I190 (our odds, recalibrated by our own record) | Both are about scoring our own record. I147 reads the per-season gain tables (W13) that aging's build and the batches save; I190 fits its map on retros 1-5 |

## Closed as not planned (2026-11-27)

- **I110** (train the calls' fields only where they exist) and **I111** (the pass rusher's side of the split): the CEO held them on 2026-11-22 ("No split idea for now"), and nothing has reopened the split since. They can be reopened when context's split comes back.
