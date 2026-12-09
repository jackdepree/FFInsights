# Brief: Player style (`player-style`)

> Retro 10's pitch A, picked by the CEO on 2026-12-08 ("I think we should go with all three, A, B, and C ... let's start with the player style brief and exploration"). Kicked off the same day. W34: the pitch gave the gap and a method; the hunches come from the CEO, here, before any research.

**Status:** agreed in direction, 2026-12-08 (the CEO, after the second look: "Yes, feature table"). No-noise target approved by the CEO, 2026-12-08 ("Approve the target"); ready for the build chat · **Layer:** expert · **Cadence:** retrospective (the play-by-play measures could also run in season; see Plan)

## The usual way

Teams and charting services (PFF, Sports Info Solutions, Reception Perception) describe a player by how he's used and how he wins: alignment, route tree, depth, separation, yards after the catch, contested catches. They judge how much of his production is his own mostly by watching film, and by "with and without" comparisons. Fantasy analysts project a player who changes teams by carrying his target share and depth to the new team, then adjusting for its vacated targets, its QB and its pass rate. Analytics groups in other sports use player-and-team models (adjusted plus-minus, mixed models with player and team effects) and stability studies of which numbers repeat.

## Analogies

- **Labor economics: the worker and the firm.** Wages are split into a worker's part and a firm's part using people who change jobs (the AKM design). Whatever moves with the person is his; whatever stays with the firm is the firm's. It suggests looking at movers first, and at what the new team does to every arrival.
- **Wine: the grape and the vineyard.** The same grape planted in different soil keeps its character (its style), but how good a given vintage is depends on the vineyard and the year. It suggests that "what kind of player" and "how good this season" are two different questions, with different owners.

## The data menu (W30)

Plain facts: what we have, its years and level of detail, and when it's known. No ideas.

**Movers.** Players who changed teams between consecutive regular seasons, 2009-2024, with both seasons over a volume bar (QB 150 attempts; RB 50 carries and targets; WR, TE 30 targets):

| Position | Season pairs | Movers | Movers a season |
|---|---|---|---|
| QB | 417 | 62 | 4.1 |
| RB | 822 | 167 | 11.1 |
| WR | 1,218 | 238 | 15.9 |
| TE | 463 | 80 | 5.3 |

**Sources** (all free, all in `DATA_SOURCES.md`):

| Source | Level | Years | Main columns for style | Known |
|---|---|---|---|---|
| Play-by-play (`load_pbp`) | play | 2006 on (receiver on incompletions from 2009) | passer, receiver and rusher ids; air yards; yards after the catch; expected YAC (`xyac`); completion probability and CPOE; pass length and location (location is largely the stadium scorer's, F621); run location and gap; scrambles; QB hits and sacks; EPA; touchdowns | Kickoff + 1 day |
| Participation (`load_participation`) | play | 2016-2024 (2025 is the vault) | every player on the field (ids); formation and personnel; defenders in the box; pass rushers; time to throw; pressure; **the targeted receiver's route only** (one vocabulary for 2016-2022, a different one from 2023); man or zone and coverage type (2018 on) | After the season (retrospective) |
| Next Gen Stats (`load_nextgen_stats`) | player-week, players over NGS's volume bar | 2016 on | Receiving: cushion, separation, intended air yards, share of the team's air yards, YAC over expected. Passing: time to throw, aggressiveness, air yards to the sticks, completion over expected. Rushing: efficiency, share of carries against 8+ in the box, time to the line, rushing yards over expected | The day after the week |
| PFR advanced (`load_pfr_advstats`) | player-week and season | 2018 on | Receiving: yards before and after the catch, broken tackles, drops, depth of target. Rushing: yards before and after contact, broken tackles. Passing: bad throws, on-target rate, pocket time, pressure, play action and RPO attempts, scrambles. Defense: targets and completions allowed, depth of target against, missed tackles, pressures, hurries, blitzes | About a week behind |
| FTN charting (`load_ftn_charting`) | play | 2022 on | play action, screen, RPO, motion, QB out of the pocket, catchable ball, contested ball, created reception, drop, throw-away, number of blitzers | Kickoff + 14 days (history) |
| Snap counts (`load_snap_counts`) | player-game | 2013 on | offense, defense and special teams snaps and shares | Kickoff + 1 day |
| Players and weekly rosters | player; player-week | rosters 2002 on | height, weight, birth date, draft year, round and pick, position; which team each week | Daily |
| Combine (`load_combine`) | player | 2000 on | 40-yard dash, bench, vertical, broad jump, 3-cone, shuttle, height, weight (many players skip drills) | The day after the combine |
| Draft picks, trades, contracts | player; transaction | draft 1980 on; trades 2002 to April 2026 (with dates); contracts by year signed only (OverTheCap) | draft capital; trade dates; contract value and APY | After each event |

**Our own outputs that describe a player** (walk-forward histories, readable through the registry):
- roles-archetypes: usage rates per role (the role table);
- VOE: job values per player-season (F440-F442);
- skill-over-expected: 12 traits, shrunk;
- stabilization: how many chances until each rate is real;
- qb-talent: QB ratings;
- context: expected air yards, pass rate and the like per play;
- schemes-v2: the team's scheme;
- aging: rate curves by age;
- player-opportunity: opportunity forecasts.

**What free data can't see:**
- every receiver's route on every play (only the targeted one's);
- where a receiver lined up (slot or wide) as a column;
- separation by route;
- a receiver's blocking;
- the player-tracking data itself;
- why a coach uses a player the way he does;
- a player playing hurt.

Free agency signings have no exact date (the weekly roster shows the move); trades do.

## CEO hunches

The CEO, 2026-12-08 (word for word in [`HUNCHES.md`](../HUNCHES.md)):

| # | Hunch | CEO's confidence | Claude expects | What the usual way says | How the exploration will test it |
|---|---|---|---|---|---|
| H194 | A defender's **assisted tackle rate** follows him, not his team | 55% | 40% (team, coaching and the home scorer may own it; P35) | Tackle numbers are read as the player's | Movers against stayers; a split into player, team-season and stadium parts |
| H195 | A measure that follows a player **and** goes with being effective is **talent**; one that follows him and doesn't is **style**; read within position | 65% | 55% that the talent group predicts a mover's new-team efficiency better, and the style group his usage at least as well | Every repeating measure is a "trait" | Each portable measure placed on two axes (kept across a move; effectiveness within position), then each group's forecasts for movers |
| H196 | **Separation** follows a receiver (60%) and goes with being effective, so it's talent | 60% (the CEO, 2026-12-08: "I already gave my odds"; read as the hunch as worded) | 50% follows; 45% effective with depth held fixed | Separation is skill | NGS separation, movers against stayers; its correlation with yards a pass snap within WR, raw and depth-adjusted |

## How it sits beside roles-archetypes (the CEO's question; **option 1 chosen**, 2026-12-08: "Yeah, let's go with option 1")

> The CEO: "I don't know if these should be two different experts or if they should be one and the same or if they should feed off of each other like a hierarchy ... we could use the styles expert to find the data, like find the features, find the metrics that follow players, and then say, okay, now that we have these patterns, let's feed them into the roles and archetypes as, you know, more coordinates and more like a better autoencoder or a better latent space."

**What roles-archetypes already is:**
- **Usage only:** what a player is asked to do (snap share, targets a pass snap, carries a run snap, target depth, run and 11-personnel tilts). That is largely the coach's choice.
- **Its coordinates travel** with movers (73-98% kept, F77).
- **Its six-number role table beat the coordinates** as a forecasting input (F76).
- **An autoencoder reconstructed more and forecast worse** than PCA (F80).

**The three layers the CEO's H195 implies.** For every measure, two questions: does it follow the player (kept across a move), and does it go with being effective (within position)?

| | Goes with being effective | Doesn't |
|---|---|---|
| **Follows the player** | **Talent** (separation? H196) | **Style** (depth of target, yards-after-catch share: F640, F641) |
| **Stays with the team** | **The system's efficiency** (a receiver's EPA a target: F626) | **Usage and the scorer** (the team's choices, the stadium's logging: F621) |

**The options** (the CEO's instinct is already given above; Claude's view follows):
1. **A hierarchy, as the CEO proposes:** player-style is the sorter. It measures every candidate measure on the two axes and ships per-player style and talent scores. A later revision of roles-archetypes reads the style columns as more coordinates, and **keeps them only if they beat today's role table** on its own tests (F80: a richer space isn't automatically a better input).
2. **One expert:** fold style and talent into roles-archetypes v2. One map, but it mixes the coach's choice (usage) with the player's own (style, talent), which are different owners. That's the split this project exists to make.
3. **Tempting but bad: one big autoencoder over every measure now.** Its appeal is one latent space for everything. F80 already showed more reconstruction forecast worse, and it would blur the very split (player against team, style against talent) we want to read.

**Claude's view, which the CEO chose: option 1,** with one change of order. roles-archetypes keeps its usage map as it is. player-style ships the sorting table and the scores. The revision of roles-archetypes comes after, as its own test. This also keeps the dependency pointing one way: roles-archetypes v2 would read player-style, and player-style reads roles-archetypes v1 only to read measures within a role.

## The measures (the CEO, 2026-12-08)

> "i would like for you to explore all of these for all position groups: air yards, yards after the catch and expected yards after the catch, completion over expected, run gap, scrambles; formation and personnel; time to throw and pressure; man or zone; the targeted receiver's route only."

Each measure is read for every position group it can describe. **Groups:** QB, RB, WR, TE and OL on offense; DL, LB and DB on defense, by roster position. **Seasons:** 2016-2024, the seasons participation covers; 2025 is the vault, sealed. The 2023 change in participation's labels (formation, personnel, routes) is mapped to one scheme, and every measure has each season's average taken out.

| Measure | Read for | As a rate over | Floor a season |
|---|---|---|---|
| Air yards (depth of target or of throw) | WR, TE, RB (targeted); QB (thrown) | targets; attempts | 30 targets; 150 dropbacks |
| Yards after the catch, and over expected (nflverse's `xyac_mean_yardage`) | WR, TE, RB; QB (his completions) | catches | as above |
| Completion over expected (`cp`) | WR, TE, RB (catch over expected); QB | targets; attempts | as above |
| Run gap: outside (end) share, and middle share | RB, QB (designed runs); DL, LB, DB (runs he tackled) | carries; run tackles | 50 carries; 20 run tackles |
| Scrambles | QB | dropbacks | 150 dropbacks |
| Formation: shotgun share (shotgun or empty) | every offensive player | his offensive snaps | 200 snaps |
| Personnel: 11 share, heavy share (3+ backs and tight ends); defense: nickel (5 DBs) and dime (6+) shares | every offensive player; every defender | his snaps | 200 snaps |
| Time to throw, and pressure rate | every player on the field for dropbacks (offense and defense) | dropbacks on the field | 100 dropbacks |
| Man coverage share | every player on the field for dropbacks (2018 on) | dropbacks with a coverage label | 100 |
| The targeted route: screen share, deep share (go, post, corner, wheel) | WR, TE, RB (his targets); QB (his throws) | targets with a route | 30 |
| Assisted tackle share (H194) | DL, LB, DB | his tackles | 20 tackles |
| Separation (NGS, H196) | WR, TE | targets (NGS weeks) | 30 targets |

**Effective, within position** (Claude's technical call; the CEO didn't pick one):
- WR and TE: receiving yards a pass snap on the field.
- RB: scrimmage yards an offensive snap.
- QB: EPA a dropback.
- DL and LB: sacks, QB hits and tackles for loss a snap.
- DB: interceptions and passes defensed a snap.
- OL: no individual credit in free data, so OL measures get only the "follows" axis.

## The first look's pass rules and odds (written before any run, 2026-12-08)

**The noise ceiling first:** each measure's split-half repeat within a season (odd weeks against even weeks). A measure under 0.2 there can't follow anyone, and is marked noise.

**"Follows the player"** uses `pcf.validation.owners`' bars, as N18 did:
- the stayers repeat 0.2 or more;
- movers keep half or more of that repeat;
- movers' repeat has its 90% interval above zero.

The horse race, movers only: next season's rate fit on his own last-season rate and on his new team's last-season rate for his position group, both standardized. **Owned by the player** means his own coefficient is larger, with the difference's 90% interval above zero.

**"Goes with being effective":** within position, with each season's average out, the measure's correlation with that season's effectiveness is 0.3 or more in size, with its 90% interval (resampling players) clear of zero. The correlation with next season's effectiveness is reported beside it, since yards after the catch is part of yards.

**The sort (H195's two-by-two):**
- follows and effective: **talent**;
- follows, not effective: **style**;
- doesn't follow, effective: **the system's**;
- doesn't follow, not effective: **usage or the scorer**.

**H195's forecast test** (65% the CEO, 55% Claude) is the second look. The sort is made on season pairs ending 2020, and movers' 2021-2024 seasons are forecast. The talent group should beat the style group on next-season effectiveness, and the style group should forecast usage (depth, target share) at least as well.

**Claude's odds** (each a measure in one position group, a "cell"):
- **Share of cells that follow the player:** about 40% (80% 25% to 55%). **Share of the following cells that are effective (talent):** about 30% (80% 15% to 50%).
- **Follows, high:**
  - pass-catchers' depth, screen share and deep share: 85%;
  - QB scramble rate: 85%;
  - QB time to throw: 75%;
  - QB pressure rate: 60%;
  - QB completion over expected: 50%.
- **Follows, low:**
  - skill players' shotgun and personnel shares: 35% (the coach's);
  - man share faced: 15% (the opponents');
  - DBs' nickel and dime shares: 60% (a slot corner lives in nickel);
  - RBs' outside-run share: 40% (zone or gap is the scheme's).
- **H194, assisted tackle share follows a defender, all three groups pooled with position out:** Claude 40%, the CEO 55%. It also needs the horse race won by the player. Against it: gang tackling is coached, and the home scorer logs tackles (P35).
- **H196 as worded** (separation follows a WR **and** goes with being effective): the CEO 60%, Claude 25% (50% follows, times about 45% effective once depth is held, plus some dependence).

## What we expect (W16)

**The grape and the vineyard.** How a player plays (his depth, his routes, scrambling, how fast the ball comes out) is the grape, and comes with him. Most efficiency and nearly everything the coach chooses (formation, personnel, man or zone faced) is the vineyard's, and stays.

The few results we expect:
- most pass-catcher and QB style measures follow the player;
- most on-field context measures (formation, personnel, coverage faced, pressure on the field) belong to the team;
- few measures land in "talent", and separation is the likeliest one;
- player-style **overlaps roles-archetypes** on depth of target and snap shares. Those should come out as it already found (its axes keep 73-98% across a move, F77). They are a check on this look, not a finding.

## The second look's pass rules and odds (written before any run, 2026-12-08; the CEO: "Run the second look")

**1. Effectiveness within role.** The first look's case against showed that "effective" rewarded role: a receiving tight end in shotgun scored as talent. Here effectiveness is read with each season, position group **and** roles-archetypes' fine role averaged out (its walk-forward history, run `696a3f0b`; QB has no role there, so QB stays within position). Every cell is sorted again.
- **Claude:** 60% that 5 or more cells change their sort; 75% that TE shotgun share leaves talent.

**2. H195's forecast test** (the CEO 65%, Claude 55%).
- **The sort uses only seasons through 2020:** season pairs starting 2016-2019, effectiveness within role.
- **Fitting:** in each position group that has both talent and style cells, two ridge fits on every player pair starting 2016-2019. One uses the group's talent measures (last season), the other its style measures. Each predicts next season's effectiveness (within role) and next season's usage.
- **Usage:**
  - pass-catchers: targets a pass snap on the field;
  - RB: touches an offensive snap;
  - QB: none (no usage target here);
  - defenders: tackles a snap.
- **Scoring:** movers whose next season is 2021-2024, as the share of squared error removed against zero (each season's average out), with a 90% interval from resampling players.
- **H195 holds** when both are true, pooled over the groups:
  - on effectiveness, the talent fit beats the style fit, with the difference's interval above zero;
  - on usage, the style fit's gain is at least the talent fit's (point estimate).
- **Size:** talent minus style on effectiveness, about +3 points of squared error removed (80% −1 to +8). **Claude 70%** that style forecasts usage at least as well.

**3. The obvious-input check** (reported, not a verdict): beside his own last-season effectiveness and the role table (`t0`-`t5`), does the talent group still add to movers' next-season effectiveness? **Claude 30%** it clearly adds; about +1% (80% −1% to +4%).

**4. Play-by-play measures from 2009.** Depth, yards after the catch and over expected, catch and completion over expected, scrambles, run gap and the tackle measures, with movers counted from 2009. Participation's measures stay 2016 on.
- **Claude 65%** that QB completion over expected still doesn't follow the QB, with about twice the movers.

**5. Tackle measures on road games only** (run gap of his tackles, and assisted share by group), so the home scorer drops out.

## The agreed brief (2026-12-08, after the exploration)

The CEO's direction, from the exploration: **player-style ships a feature table, not a talent-or-style label** ("Yes, feature table"). The label didn't forecast movers differently (H195). The measures that follow a player do add beside the obvious inputs (+2.1 points), and the CEO's own idea at kickoff was to feed roles-archetypes more coordinates.

### The question
For each player and season, which measures of how he plays come with him to a new team, and what is his value on each one, read as fairly as the data allows (shrunk for small samples, and road games only where the scorer owns the column)?

### Why it matters
- **Movers and rookies are where forecasts are weakest.** A player's portable measures say what he brings to a new team before he plays a snap there.
- **The table feeds roles-archetypes as more coordinates,** and feeds player-opportunity and the offseason fantasy board.
- **It names what not to carry across a move:** efficiency that belongs to the system, and the scorer's columns.

### Terms (new)
- **Follows:** a measure follows the player when stayers repeat ≥0.2, movers keep ≥50% of that repeat, and movers' 90% interval sits above 0 (the movers design, `pcf.validation.owners`).
- **Portable measure:** one that follows, on the seasons the build trains on. Only portable measures enter the table.
- **Road-read:** a tackle-based measure computed on road games only, so the home scorer drops out (H194).

### Builds on
| Project | What we use | Why |
|---|---|---|
| `roles-archetypes` | role, coarse role, t0-t5, z0-z5 (run 696a3f0b) | the obvious input; the latent space the table feeds |
| `participation` | on-field players, formation, personnel, route, coverage | the 2016+ measures |
| `voe` | yards and catches over expected, refit on earlier seasons (W27) | replaces nflverse's xyac and cp, which are fit on all seasons |
| this exploration | the sort, the second look | which cells go in |

**Already tried:** the talent-or-style label (H195, failed as worded); QB CPOE, YAC and YACOE as a QB's own (they don't follow, 2009-2024); run direction and run-direction tackles (the scheme's and the scorer's); formation and personnel for WR (the team's); the RB personnel cells (usage, until a finer role table exists).

### Assumptions
1. **A measure that followed movers in 2016-2020 will keep following later.** This is tested by re-running the movers design on later seasons.
2. **Shrinking toward the position-and-role mean** by the player's sample is enough to handle thin seasons.
3. **The road-read removes most of the scorer.** The stadium repeat (+0.76) against the road repeat (+0.13) says it does for assisted share.
4. **The over-expected measures refit on earlier seasons keep their portability.** If they don't, they drop out.

### Inputs and outputs
- **Inputs:** play-by-play (2009 on), participation (2016 on), rosters, and roles-archetypes' history. All are known after the season (retrospective).
- **Outputs:** one row per player and season. Each portable measure has:
  - its raw rate and denominator;
  - a shrunk rate with its 80% interval;
  - its share kept across moves, by position group.

  The table also carries the list of measures and which ones are portable (the cell table), versioned in the standard schema. The walk-forward history is fit on seasons before each row (rule e).
- **The starting table** (from the exploration; the build re-runs the sort on its own training seasons):
  - WR: depth of target, screen share, deep share, yards after the catch and over expected;
  - TE: yards after the catch;
  - RB: depth of target;
  - QB: scramble rate, air yards;
  - DB and DL: assisted share, road-read.

### Tests
- **No-noise target (approved by the CEO, 2026-12-08: "Approve the target"):** movers' next-season yards in the crude yardstick (receiving yards a dropback for pass-catchers, scrimmage yards a snap for RBs, EPA a dropback for QBs), with the baseline being the player's own last season plus roles-archetypes' role table and coordinates. The table must beat a shuffled version of itself (rows permuted within position and season) and add without adding noise. Stayers are reported beside movers.
- **Success looks like:**
  - on movers in held-out seasons, the table adds to the baseline with the 90% interval above zero (the second look's +2.1 points, 90% +0.2 to +4.4, is the guide);
  - each portable measure still follows on the held-out seasons.
- **Failure looks like:** no gain beside the baseline on held-out movers, or a gain carried only by the flagged RB cells. Then the table ships as a descriptive table for roles-archetypes only.
- **Seasons:** play-by-play measures from 2009, participation measures from 2016. Walk-forward, with movers 2021-2024 held out. The 2025 vault stays sealed. The earlier-seasons check (W14) is applied where the walk reaches before 2021.

### Plan (the ladder)
1. **Baseline:** last season's raw rate.
2. **Shrunk rate:** multi-season, weighted by sample, shrunk toward the position-and-role mean (empirical Bayes).
3. **Linear (ridge):** the shrunk table beside the baseline, on the no-noise target.
4. **Structured:** the table as extra coordinates in a refit of roles-archetypes' latent space, scored on the same target against roles-archetypes as it is. This is a test only. Replacing roles-archetypes' output is that expert's own call, and needs the CEO's sign-off.

Time box: one build. Every open idea that fits (dreams I670-I673, I676 and I678 run in D10 first) is run or listed with its reason.

### Odds (Claude, before the build)
- 70% the table beats its shuffled null on held-out movers.
- Size: about +2 points of error removed beside the baseline (80% between −0.5 and +5).
- 40% the structured rung beats the ridge rung (a method on the same data, so it can lose).
