# Brief: Roles and archetypes v2 (`roles-archetypes-v2`)

> Kickoff opened 2026-12-09, on the CEO's go ("Okay, yeah, we can kick off the roles archetypes v2 revision now"). This is a revision of the finished [`roles-archetypes`](../roles-archetypes/RESULTS.md) (done 2026-11-25, history run `696a3f0b`). It is where player-style's findings land: the CEO made player-style an exploratory project whose knowledge goes into this expert, not its outputs ([player-style REOPEN.md §9](../player-style/REOPEN.md), I709).

**Status:** exploration run 2026-12-10 ([EXPLORATION.md](EXPLORATION.md), go); the CEO set the vision (a position-less embedding with whose-is-it inside); the fourth look tested the four directions; the brief is agreed (the CEO's calls answered); ready for the build, which the CEO schedules · **Layer:** expert · **Cadence:** retrospective (as v1)

## Where this starts from

Facts only. Nothing here is a recommendation.

- **v1 ships two things.**
  - **The role table:** six shrunk usage rates per side.
    - Offense: snap share, targets per pass snap, carries per run snap, target depth, run tilt and 11-personnel tilt.
    - Defense: the mirror of those.
  - **The pooled PCA map:** six axes per side. It also carries 12 named roles (as leans, with "how sure") and 5 coarse roles.
- **What v1 covers:**
  - WR, TE and RB on offense; DL, OLB, ILB, CB and S on defense.
  - **No QBs and no OL** (the CEO, 2026-11-24: QBs later, as their own space; no OL).
- **How v1 scores:**
  - The role table beats position labels by 34–63% on next season's per-snap rates.
  - On the yardstick it counts: receiving +0.34%, rushing +0.74% of the squared error.
  - The map counts on receiving only.
- **Open from v1:** the CEO wants a pass rusher and a run defender kept distinct for DL and OLB, "to be investigated later" (2026-11-25).
- **What player-style found** (2026-12-08 to 12-09):
  - Style is real and belongs to the player: it follows movers, and a new QB or play-caller barely moves it.
  - The new team's habits predict nothing.
  - Most of what carries over is already in v1's table (depth, target rate).
  - Its cells and table (run `a4b17b67`) stay readable.

## The usual way

*Claude, before any research. No recommendation.*

Charting services (PFF, Sports Info Solutions, Next Gen Stats) describe a player's role by where he lines up and what he's asked to do on each snap: slot or wide, inline or flexed, routes run, blitz and coverage alignment. Fantasy analysts use usage rates (route participation, target share, average depth, a back's share of routes and targets). Archetypes are usually clusters of those usage profiles, refit each year. Quarterbacks get their own archetypes, such as pocket passer, scrambler or designed runner, read from designed runs, scramble rate, depth of throw and time to throw. Revising a taxonomy usually means adding columns to the profile, then checking two things: that labels don't churn, and that the new version predicts more than the old.

## Analogies

- **A diagnostic manual's revision.** Research studies don't treat patients; their findings get written into the next edition of the manual. A revision has to keep the old diagnoses comparable, so earlier records still mean something. It earns its place only if it sorts patients in a way that predicts their course better than the old edition did.
- **Adding a trait to a field guide.** A bird guide first sorted by shape and colour, then added song. Most species stayed where they were, a few split, and a few merged. The new trait was worth adding where it separated birds that look alike but behave differently.

## The data menu

*Plain facts: what we have, its years, its detail, and when it's known. No ideas. The 2025 vault stays sealed: seasons through 2024 only.*

| Source | Detail | Years | Known | Main columns |
|---|---|---|---|---|
| **Play-by-play** | play | 1999→ | the day after the game | play type, down, distance, field position, shotgun, no huddle, QB dropback, **scramble**, designed run, passer, receiver and rusher ids, air yards, yards after catch, pass location (left, middle, right) and length, run location and gap, tackles (solo, assisted), sacks, QB hits, passes defended, EPA, win probability |
| **Participation** | play | 2016–2024 usable (2025 is the vault) | **after the season only** | who was on the field (both sides, with positions), offense formation and personnel, defense personnel, defenders in the box, number of pass rushers, time to throw, pressure, **the targeted receiver's route**, man or zone and coverage shell |
| **FTN charting** | play | 2022→ | about 2 weeks after the game | QB location (under center, shotgun, pistol), backfield count, box count, motion, play action, **screen**, RPO, trick play, QB out of pocket, catchable, contested, drop, created reception, number of blitzers and pass rushers, throwaways, interception-worthy throws, read thrown, starting hash |
| **Next Gen Stats** | player-week | 2016→ | the day after the week | passing: time to throw, intended air yards, aggressiveness, completion over expected; receiving: cushion, separation, share of the team's intended air yards, YAC over expected; rushing: time to the line, share of runs against 8+ in the box, rush yards over expected |
| **PFR advanced** | player-week and season | 2018→ | about a week behind | receiving: depth of target, yards before and after the catch, broken tackles, drops; rushing: yards before and after contact; defense: targets and yards allowed in coverage, depth of target allowed, blitzes, hurries, pressures, sacks, missed tackles |
| **Snap counts** | player-game | 2013→ | the day after the game | offensive, defensive and special-teams snaps and shares |
| **Depth charts** | player-week (weekly through 2024) | 2001→ | the start of the week | position, slot on the chart (e.g. LWR, RWR, SLOT on some teams), rank on the depth chart |
| **Rosters and players** | player | — | snapshot | position, height, weight, age, draft round and pick, experience |
| **Combine** | player | 2000→ | after the combine | 40, vertical, broad jump, shuttle, cone, bench |
| **Coaching staff** (Wikipedia) | team-season | 2006–2024 | after the season (opening staff known by week 1) | head coach, offensive and defensive coordinators, mid-season changes |
| **Our own outputs** | player-season | see each | saved histories | v1's role table, map and named roles (`696a3f0b`); player-style's cells and shrunk table (`a4b17b67`); skill-over-expected, VOE, participation, aging histories (registry) |

**What free data can't see:**
- Where each player lines up on every snap: participation lists who is on the field, not where.
- The routes of receivers who weren't targeted: only the targeted receiver's route is named.
- A defender's coverage assignment on a given play: only the team's man or zone call and its shell.
- Blocking assignments, and anything about the offensive line beyond who was on the field.
- The play's design and the read (FTN's "read thrown" from 2022 is the closest).

## CEO hunches

*The CEO's words, recorded as said, before Claude's research. Odds first: the CEO gives a confidence; Claude writes its own confidence and size beside each, and names whether free data can see it (the data-wall check).*

| # | Hunch | CEO's confidence | Claude expects | Data wall | How the exploration will test it |
|---|---|---|---|---|---|
| H203 | "I am 40% confident that if we fit a cluster analysis on the coordinates for quarterbacks then we will find at least three archetypes as the following: a pocket passer that throws short and quick and avoids sacks, a deep passer that takes risks for big gains and big sacks, and a scrambler that runs a quarter of the times they throw." | 40% | 40% as worded. Scrambler alone 75% (about 10% of QB-seasons, 80% 5–18%; runs about 0.22 a pass attempt, 0.15–0.32). Short-quick against deep-sacked may be one slope, not two groups (50%) | observable | a new QB side: depth, time to throw, sack rate, scrambles and designed runs a dropback |
| H204 | "I am 60% confident that we will find at least two archetypes of running backs where one specializes in catching and pass blocking and the other focuses on short yards to go for small but important gains." | 60% | 60%. Catching side about 25% of RB-seasons (near v1's passing-down back); short-yardage side about 10% (4–18%), may blur into the early-down back | blocking not observable; stand-in: on the field for dropbacks without a target | RB profile plus carries at 2 or less to go and at the goal line |
| H205 | "I am 90% confident that we can find at least two roles for safeties where one plays deep and searches for interceptions and the other plays in the box and around the field and searches for short yardage stops." | 90% | 85%. Deep group about 40% of S-seasons; interceptions barely repeat, so they're reported beside the role, not used to define it | alignment not observable; stand-ins: tackle depth, run or pass tackles, PFR depth of target allowed (2018 on), interceptions and passes defended | S profile |
| H206 | "I am 90% confident that we will find at least two roles for tight ends where one is a run blocker and the other is a pass catcher." | 90% | 92% (v1 already finds the blocking tight end). Blocking group about 35% of TE-seasons (25–45%) | blocking not observable; stand-in: run tilt and few targets a pass snap | TE profile |
| H207 | "I am 55% confident that we can find interior defensive lineman that specialize in run stopping rather than being utilized as a swiss knife." | 55% | 65%. Base-down nose tackles: about 20% of interior DL-seasons (10–30%). Also answers the CEO's open v1 note | alignment and gap not observable; stand-ins: run tilt, run tackles at or behind the line, pressures, hits, sacks | interior DL profile (DT and NT on the field) |
| H208 | "I am 25% confident that we will be able to find roles for cornerbacks that describe which ones play for big plays and also give up big gains compared to those that play for safety and give up consistent but small gains, I think this will align with flags and fouls too." | 25% | 20% as worded (corners' coverage numbers barely repeat). If found, 40% the boom-or-bust group draws more interference and holding flags a coverage snap; about 15% of CB-seasons | who covered whom: PFR's charting only, 2018 on (six fit seasons); flags from play-by-play | CB profile plus penalties |

No hunch is conditional, so none gets a plain twin. H208's flags part is scored on its own beside the main claim.

**The pass rule, for every hunch (Claude's draft, for the CEO):** a hunch **holds** when all three hold:
1. **Found:** a clustering of its group's season profiles (shrunk rates, fit on earlier seasons) gives the clusters it names.
2. **Matches:** each named cluster differs from the others by at least half a standard deviation on the columns the hunch names, in the direction it says, and holds at least 5% of the group's player-seasons.
3. **Repeats:** a player's cluster in the first half of a season matches the second half more often than in all 19 shuffled copies.

**Pays** is reported beside it: does the label add to next season's forecast for its group (see the questions to the CEO), beyond the player's own rates?

### The CEO's answers (2026-12-10), and the pass rule they set

The CEO, 2026-12-10: "Please try all three methods. I mean by find is that the roles are consistent and resistant to changing teams or coaching changes, I think some roles are directly dictated by coaches through their schemes and substitution decisions and some archetypes are independent of situation because that is how the player plays football and they focus on doing what they are good at. I think all types should be tested on future rates like sacks and scrambles and interception rates. Please proceed with the exploration"

- **Methods:** all three, side by side. A hunch holds if at least one method passes every step. The report names the simplest method that passes; with three tries, the simplest passing one is what ships (rule k).
- **The pass rule (replaces the draft).** For each named type, all of:
  1. **Found and matches:** the type shows up as a group in the clustering, fit on earlier seasons. Its members differ from the rest of the position by at least half a standard deviation on the hunch's named columns, in the stated direction, and make up at least 5% of player-seasons.
  2. **Consistent:** a player's membership in the first half of a season agrees with the second half (chance-corrected agreement, kappa) more than in all 19 copies with the second halves shuffled among players. Test seasons only.
  3. **Resists a team change:** season to season, players who changed teams keep the membership. Three conditions: stayers' agreement is at least 0.2; movers keep at least half of it; and the movers' 90% interval (resampling players) sits above zero. These are the same bars as player-style's movers design.
  4. **Resists a coaching change:** the same three conditions, for players who stayed on a team whose head coach or coordinator for their side changed, against those whose staff stayed the same. Coaches come from the Wikipedia staff table; a team-season with no name for the coach is left out.
- **Pays (reported beside it, not part of held):** next season's rates for the group, beyond the player's own current rates. Each group is tested on rates like the CEO's examples:
  - QB: sack rate, scramble rate, interception rate.
  - RB: targets a pass snap, carries a run snap, short-yardage share.
  - TE: targets a pass snap, run-snap share.
  - S: interceptions and passes defended a pass snap, run tackles a run snap, interceptions a pass snap.
  - Interior DL: sacks and hits a pass snap, run tackles a run snap.
  - CB: interceptions and passes defended a target, yards a completion allowed, coverage penalties a pass snap.
- **New hunch, H209:** some roles are set by coaches and some belong to the player. The CEO gave it with the pass rule; its odds are to come and will be scored apart, since the exploration's movers and coaching tables show its answer.

## Methods

*Claude, after the hunches. The CEO takes part in the choice.*

1. **Rules on a few columns** (v1's way): explicit cuts, frozen on early seasons, such as "carries at 2 or less to go above X". It is the simplest, so it wins a tie. It assumes we already know which columns matter.
2. **A mixture model** (the usual way): Gaussian clusters on each group's standardized profile, with the number of clusters picked by BIC. It costs minutes. It assumes roles are blobs; a smooth slope gets chopped into pieces anyway, which is why the repeat test matters.
3. **Archetypal analysis** (exploratory): it finds a few "pure types" at the corners of the data and describes every player as a mix of them. It fits the CEO's language directly: a specialist sits near a corner, a swiss knife in the middle (H207). It costs minutes. It assumes the corners are real players, so outliers must be shrunk first, or they become the corners.

## What we expect

*Claude, after the hunches (W16).*

**The analogy:** the field guide that adds song. Most players stay where v1 put them. The new value is where usage looked alike but play differs: the QB side (all new), interior linemen, and corners. v2 feeds the same consumers as v1 (skill-over-expected, vacated-offseason, crude-forecaster, availability). It overlaps v1's table and shouldn't redo it: TE (H206) and the passing-down back (H204) are checks that v2 keeps what v1 found.

**Expected results:**
- **Found easily:** TE and safety splits.
- **Likely:** a run-stopping interior lineman and a scrambling QB.
- **Doubtful:** a short-yardage back as its own group, and QBs splitting into short-quick against deep-sacked rather than one slope.
- **Least likely:** a boom-or-bust corner that holds between halves.
- **On the yardstick:** a tie on yards is most likely (I709: 80%).

## Second round of hunches (2026-12-10, after the exploration)

*The CEO's words, as said; odds written before any test. Full rows are in [`HUNCHES.md`](../HUNCHES.md).*

| # | Hunch | CEO | Claude | Data wall | Pass rule (Claude's draft, for the CEO) |
|---|---|---|---|---|---|
| H210 | "I am 10% confident that when we combine roles between offense and defense that we will find significant results in the difference between outcomes. I mean that we can look at interaction effects between offense and defense to show some combinations observe heightened or lowered performance outcomes. An example would be that a slot wide receiver (based on roles coordinates of high yards after the catch and short time to throw) plays well against a safe cornerback." | 10% | 8%; about +0.2% of EPA a target's squared error (80% −0.3% to +0.8%) | who covered whom isn't seen; stand-in: the targeted receiver's role against the share of the defense's on-field corners in each H208 type (2018 on) | On targeted plays, an interaction block (receiver role × corner-type share) is added beside the main effects: the receiver's own rates, the defense's season pass rating, and the situation. Its held-out gain needs an interval above zero, and it must beat 19 copies with roles shuffled within season. Second outcome below the margin (W32): receivers' game yards on the yardstick |
| H211 | "I am 25% confident that interaction effects within an offense or within a defense with observe significant performance outcomes for rushing or passing splits. An example would be two defensive linemen that are specialized in run defense will perform better against the run but will perform worse against the pass by pressuring less." | 25% | 15% | observable (participation lists the players on the field; H207 labels them) | A pair term (two or more of a type on the field together) is added beyond the linear count of that type, with the situation, the chance of a pass and both teams' season ratings held fixed. It holds on either the run split (EPA a run) or the pass split (pressure rate, EPA a dropback) with a held-out interval above zero, and beats 19 copies. The CEO's example comes first; the offense twin (two blocking TEs) is reported beside it |
| H212 | "Another hunch I have is that if we include the chance of pass for each play then the roles and archetypes become stronger and clearer, I am 30% confident." | 30% | 35%; median halves kappa about +0.03 (80% −0.04 to +0.10) | observable; the chance of a pass is refit on earlier seasons (W27), not nflverse's `xpass` | The usage columns (run-snap share, pass-snap share, third-down share, sub-package share) are replaced by situation-adjusted ones: his share minus what the chance of a pass on his team's plays predicts. Rerun the first look. **Stronger:** the types that use those columns (RB catching, TE, interior DL, box safety) raise their median halves kappa and median team-change kept. **Clearer:** the mixture's average membership certainty rises. And no held type is lost |

**Plain twins** (the charter: an interaction or conditional claim gets one, as Claude's idea, with the same home):
- **I714** (H211's twin, 50%): run stoppers on the field, counted, with no pair term.
- **I715** (H210's twin, 20%): the defense's corner mix, on its own.

**Methods for H210 and H211** (Claude, for the CEO to pick from; one is exploratory):
1. **Plain interaction terms.** A play-level regression: main effects plus the named role-pair terms, walk-forward, with a shuffled-role null. It is the cheapest and wins a tie. It assumes we already know which pairs matter: the CEO's examples.
2. **Every pair, shrunk.** All role-by-role cells at once, each pulled hard toward zero (ridge). A few real pairs can then show without picking them in advance. It costs little more, and it needs the shuffled copies to read honestly, since many cells mean many chances.
3. **A matchup matrix (exploratory).** It comes from recommender systems: each offensive role and each defensive role gets a short learned vector, and their product predicts the play's result beyond the main effects, the way a film recommender learns which viewers like which films. It finds pairings nobody named. It assumes matchups are low-rank (a few hidden traits) and costs minutes. It's the easiest to fool, so it gets the same 19 copies.

## The CEO's vision for v2 (2026-12-10), and the fourth look

> The CEO, 2026-12-10: "I like all of those options for the direction of v2, my vision is the embedding because I want the data to be indiscriminate between positions and therefore position-less; the way it carries position-full information is with the whose-it-is idea within the embedding that shows each individual player's role and archetype on a continuous scale where 0 means that it either does not apply to them or that they are truly neutral. I know that my vision is expensive but I think this roles and archetypes project can be very powerful for downstream models and investigation. What do you think of my vision? If you approve of my vision can you then do some exploratory tests to verify those four directions and then we will be done with the brief and exploration and the build will be ready for later"

- **The four directions** (offered 2026-12-10):
  1. a position-less embedding (an autoencoder);
  2. a rates card, the simple baseline;
  3. a whose-is-it split of each coordinate into the player's part and the team's part;
  4. a matchup model on the embedding.
- **The fourth look tests all four** before the brief is agreed. Ideas I723-I726 and H213 carry the odds and pass rules ([`IDEAS.md`](../IDEAS.md), [`HUNCHES.md`](../HUNCHES.md)), written before the run.
- **Claude's technical calls for the fourth look** (veto list):
  - **Inputs:** every player with 200+ snaps in a season, at any position, gets the same 24 columns of per-snap rates (zero where an event can't happen to him).
  - **Scaling:** columns are divided by their spread but **not centred**, so zero stays zero.
  - **The "0 means doesn't apply" property** comes from non-negative codes: the autoencoder's middle layer is a ReLU with a sparsity penalty, and NMF is the simpler twin. PCA is the classic baseline; its signed codes can't hold that meaning.
  - **Eight codes.**
  - **Fit seasons:** fit on 2016-2020, placed on 2016-2024.
  - **Positions are never inputs.** The depth chart's position is used only to read the codes and to centre the within-position checks.
  - **Whose-is-it** uses the labour economists' worker-and-firm decomposition (AKM): each code = player + team-season + noise, identified by movers. The variance shares are bias-corrected by fitting on odd and even weeks and taking their covariance. The team-season holds the coach-season too; coaches aren't split out here.
  - **Matchups** use the previous season's codes summed on the field on each side.

## Ideas carried in

- **I709** (Claude, 35%): fold player-style's leftovers into the role space, on its own walk-forward. Its odds were written 2026-12-09 in [`IDEAS.md`](../IDEAS.md). The cells it lists stay in `IDEAS.md` until the hunches are in, so they don't anchor them.

## The build: question, design and tests (agreed 2026-12-10)

*From the CEO's vision and the four looks ([EXPLORATION.md](EXPLORATION.md)). The CEO's two calls are answered below; the rest are Claude's technical calls (veto list).*

**The question.** Can one position-less embedding place every player (all nine positions) on a few continuous codes, where:
- zero means the code doesn't apply or the player is neutral;
- each code is split into the player's own part, the team's part and the player-on-this-team (match) part;
- the player's part repeats and travels with him?

**Noise ceiling** (from the looks):
- Season-level codes repeat between halves at r 0.35–0.78.
- The AKM noise term holds 0.36–0.60 of each code's variance. That is the room left for any owner.
- Autoencoder seed noise: codes match across seeds at r 0.35–0.91.

**Design** (Claude's calls):
1. **Inputs:** the 25 per-snap rates of the fourth look, plus the chance-of-a-pass adjusted usage for backs and the defensive line (I716). Each player-season and each odd/even half is shrunk toward zero by its exposure.
2. **The gate:** for each code, an **applies** share (exposure to the events that code reads, zero when none) and a **value** where it applies. The value is a signed code, centred on the players it applies to.
3. **The ladder:** PCA → NMF → autoencoder (ReLU gate with a sparsity penalty, several seeds, best of 3 on the fit seasons only). A tie goes to the simpler rung (rule k). The autoencoder ships only if it beats both on:
   - held-out halves repeat;
   - movers follow;
   - recovering position, which is reported, not a bar.
4. **Whose-is-it in three parts:** player + team-season + match (player x team), fit by movers and stayers.
   - The match share is stayers' repeat minus movers' repeat.
   - Bias is corrected by odd and even weeks.
   - Each player gets their own part with an interval: the portable number.
5. **Walk-forward and point-in-time:** fit on seasons before each target season. Retrospective cadence, as v1.

**Tests (the build passes if all hold):**
- At least 2/3 of the active codes repeat (halves r >= 0.5).
- At least half follow movers.
- The chosen rung beats 19 shuffled copies.
- The player's part predicts movers' next-season codes better than the raw codes do.
- Downstream: the yardstick (crude forecaster) gain over v1's role table, with the tie to v1.

**Not in v2's core:** matchup interactions. They failed 6 of 6 (H210, H211, I721, I726, H213, the named pair) and stay a downstream test.

**The CEO's calls** (answered 2026-12-10):
- (a) **A tie with PCA ships the simpler model.** The CEO: "If autoencoder ties pca then choose the simpler model."
- (b) **The gate is the reading of zero.** The CEO: "Your gate for the zero means it doesn't apply is good with me."
