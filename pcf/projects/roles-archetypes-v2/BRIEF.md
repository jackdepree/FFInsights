# Brief: Roles and archetypes v2 (`roles-archetypes-v2`)

> Kickoff opened 2026-12-09, on the CEO's go ("Okay, yeah, we can kick off the roles archetypes v2 revision now"). This is a revision of the finished [`roles-archetypes`](../roles-archetypes/RESULTS.md) (done 2026-11-25, history run `696a3f0b`). It is where player-style's findings land: the CEO made player-style an exploratory project whose knowledge goes into this expert, not its outputs ([player-style REOPEN.md §9](../player-style/REOPEN.md), I709).

**Status:** kickoff (step 1 written; waiting for the CEO's hunches) · **Layer:** expert · **Cadence:** retrospective (as v1)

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
| | *(waiting for the CEO)* | | | | |

## Ideas carried in

- **I709** (Claude, 35%): fold player-style's leftovers into the role space, on its own walk-forward. Its odds were written 2026-12-09 in [`IDEAS.md`](../IDEAS.md). The cells it lists stay in `IDEAS.md` until the hunches are in, so they don't anchor them.

## Methods · What we expect · The noise ceiling · The question · Tests

*Written after the hunches (the charter's order).*
