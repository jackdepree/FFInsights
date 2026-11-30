# Player opportunity: each player's volume and role for the coming games

> **Status:** kickoff, 2026-11-30 (the CEO: "We are going to kick off another project here right now while the build runs on its own in the other chat"). The usual way and two analogies are below, with what PCF already has. The CEO's hunches came the same day (H141-H146, below). Next: the CEO's odds and sizes for each, then the methods, the expectation frame and the exploration.

## Why now

- **It's the first composite (layer 2).** Ten experts each forecast one piece of a player's workload: whether he plays, his snap share, who takes an absent teammate's targets, his role, where his chances come from, the weather's tax, how his rates settle and age. Nothing yet puts them into one forecast of his volume.
- **The products need it.** Fantasy projections, start/sit and props all start from "how many targets, carries and snaps will he get".
- **The backlog points here.** 19 ideas and one hunch (H135) are homed in its build (`NIGHT_BATCHES.md`), more than any other project.

## The usual way

- **Top-down:** start from the team's game:
  - its expected plays, from the betting total and spread, plus pace;
  - its pass and run split, from the expected script;
  - each player's share of the targets and carries.

  Shares come from recent games, the depth chart and injuries.
- **Analysts' "opportunity":** targets plus carries, often weighted (a target worth about 1.5 to 2 carries in PPR). The better versions use expected fantasy points per chance (where on the field, how deep), as opportunity-quality does.
- **Injuries:** when a starter is out, his share is handed to the next man up, or spread by everyone's current share.
- **Bottom-up versions:** each player's rolling averages, then scaled so the team adds up. Professional projections (FantasyPros' consensus, ESPN, numberFire) mostly blend a top-down team model with analysts' hand adjustments for role news.

## Two analogies

- **A household budget, or retail's forecast hierarchy.** A family plans the month's total first, then splits it into rent, food and fun. Retailers forecast store totals and each item's sales, then make them agree (forecast reconciliation; I149's MinT rule).
  - **For us:** the team's plays and pass rate are the readable total (F54, F58). Players' targets and carries are its shares.
  - **The questions:** forecast the total and the shares apart, then reconcile them, or forecast each player and let the total fall out?
- **An ecological niche.** Species split a fixed resource. When one leaves, its niche is taken by whoever is closest, not by everyone equally (competitive release).
  - **For us:** the team's targets are the resource, and roles are the niches. Vacated-opportunity already found the "closest species": its pair-specific extra (F100).
  - **The open question:** does a player's niche (his role) predict how much of a vacated share he takes, beyond his current share?

## What we already have

**The experts it will read** (registry `depends_on`):
- **participation:** each player's snap share and chance of being active, next game, next 3 and rest of season.
- **availability:** games he'll play (the health chain).
- **vacated-opportunity and vacated-live:** teammates' share changes when a top player is likely out.
- **opportunity-quality:** expected points and yards per target and carry.
- **roles-archetypes:** the role table, six usage numbers per player.
- **stabilization:** pulls for small samples, in-season drift, trends.
- **aging:** next season's usage share.
- **environment:** the weather and schedule taxes on the play mix.
- **schemes-v2:** coaches' tendencies.

**Findings it builds on** (`FINDINGS.md`):
- Availability is most of a rest-of-season forecast's room (F53). A crude games-played forecast gets little.
- Target share and target depth travel with a receiver (F1). A back's carry share follows his new backfield (F2).
- Forecast opportunity in expected points, not raw yards (F39). Efficiency earns opportunity (F36).
- Usage rates drift within a season, and efficiency rates don't (F125). Usage momentum adds a little to rushing (F162).
- When a top player is likely out, teammates' shares rise by a league-wide rate plus a pair-specific extra (F100). Participation already holds the snap part (F102).
- The role table forecasts next season's usage better than position labels (F76).
- Participation misses off a bye: starters play more than it says, backups less (F163; the CEO's H135).
- Team totals are the more readable forecasts: the opening line adds 5% to a team's yards, and players' barely (F58).

**Homed here** (`NIGHT_BATCHES.md`):
- **Usage forecasts:**
  - I5, rookies improve in their first season;
  - I152, role drift;
  - I191, usage momentum;
  - I184, expected attempts from a forecaster;
  - I203, aging's share in the next-season ridge;
  - I250, the QB room's rotation.
- **The team total and its shares:**
  - I149, players add up to their team;
  - I145, distillation into the crude forecaster (a yardstick change, so it needs the CEO's yes first).
- **Who plays:**
  - I138, `active` recalibrated on listed rows;
  - I51, a probable starting QB;
  - I220, with H135: starters and backups off a bye.
- **N2's and N12's graduates:**
  - I183, the defense's faced rate;
  - I189, k by role;
  - I213, the runs baseline's trend;
  - I214, the tax's two parts;
  - I215, the tax on the passing and receiving boards (it ships only if 2022 on clears);
  - I252, I183 spot-checked again;
  - I253, dome, rest and prime time.

## The CEO's hunches

Given 2026-11-30, word for word:

> "I think it would be interesting to observe which types of opportunities repeat and which types are variable or inconsistent. Maybe under certain conditions an opportunity should be valued less because it was allocated randomly rather than designed. I think one confounder for opportunity would be the player's ability and efficiency. I player might be designed to get an opportunity on a given play, but on a random or undesigned play that player may obtain the target because they got open rather than they were the first read. I think it would be interesting to replication the participation expert idea but in the lens of mapping the chance that each skill player on the play was to get the opportunity. Then we can perform cumulative sums and variance on each play's chances for each player to get the opportunities to predict future real opportunities. Obviously to predict the chance that a player gets and opportunity we would need to observe roles, schemes, down, distance, and other charters as confounders. I think we should look at team first snap totals and then break down the team interactions (between the offense and defense of each team) to determine the total snaps for each offense. Then we can forecast the opportunity share for each player based on their forecasted snaps share and other covariates. When a starter is out I would expect that the closest player to his role (coordinates) will take his snap share but his efficiency will be a confounder to his opportunity (designed and random). Yes I would argue that some schemes are more likely to develop designed plays that spread the ball out between multiple players and that schemes will not affect random opportunity plays."

**Split into six rows** (`HUNCHES.md`, H141-H146), with the football claims apart from the methods:

| # | Kind | The bet | The CEO's odds | Claude, on the exact claim | Claude's side bets |
|---|---|---|---|---|---|
| H141 | Claim | **Designed opportunities repeat; undesigned ones are noise.** A player's designed targets and carries (the first read, designed throws, designed runs) repeat from game to game more than his undesigned ones (a later read, a checkdown, the scramble drill), so an undesigned opportunity should count for less in a forecast | asked | 65% that designed targets repeat more, per player, than undesigned ones | 45% that counting undesigned targets for less beats plain targets on next game's targets: +0.4% of the squared error (80% −0.2% to +1.2%) |
| H142 | Claim | **Ability confounds opportunity.** On an undesigned play the target goes to whoever got open, so a player's undesigned share follows his skill more than his designed share does | asked | 60% that undesigned share follows last season's efficiency more closely than designed share does: about 0.15 more correlation (80% 0.0 to 0.30) | 35% that efficiency then adds to next game's undesigned targets beside the role: +0.2% (80% −0.2% to +0.6%) |
| H143 | Method | **Opportunity chances, like participation's snaps.** A model gives each skill player on the field a chance of getting each play's target or carry, from his role, the scheme, down, distance and the rest. Summing the chances (and their variance) forecasts his future opportunities better than counting what he got | asked | 45% that summed chances beat the plain counts on next game's targets and carries: +0.5% (80% −0.5% to +1.5%) | 50% that the summed variance gives better-calibrated ranges than a plain count model |
| H144 | Method | **Team first.** Forecast the game's total snaps, split them between the two offenses from the offense-defense matchup, then give each player his share from his forecast snap share and other inputs | asked | 60% that the top-down chain beats each player's own recent counts on next game's targets and carries: +1% (80% −0.3% to +2.5%) | 30% that the game's total first, then the split, beats forecasting each offense's plays directly (the tie goes to the direct one, the simpler) |
| H145 | Claim | **The closest role takes a missing starter's snaps; efficiency decides the rest.** When a starter is out, the player nearest his role (roles' coordinates) takes his snap share, but that player's own efficiency confounds the opportunities he gets, designed and undesigned | asked | 35% that the closest role takes the most of his snaps beyond the same position's next man up: +0.3% of next game's snap error (80% −0.3% to +1.0%) | 45% that, once in, the stand-in's undesigned targets follow his efficiency while his designed ones follow the role |
| H146 | Claim | **Schemes design the spread; they don't touch random opportunity.** Some schemes design plays that spread the ball among several players. Undesigned opportunity is spread the same way under every scheme | asked | 35% that both halves hold | 60% that the designed spread repeats from season to season within a team (r about 0.4, 80% 0.2 to 0.6); 50% that the undesigned spread shows no difference between coaches beyond chance |

**Claude's reading (assumptions and limits, before any test):**
- **The designed / undesigned split exists in free data.** FTN charting's `read_thrown` (in `play.ftn`, 2022 on, known 14 days after a game) labels every throw: the first read, a designed throw, the second read, a checkdown, or the scramble drill.
  - On 2022-2024's targeted throws, about 65% were designed (the first read or a designed throw) and 35% undesigned (8,200 checkdowns, 6,600 second reads, 3,500 scramble drill).
  - FTN's charters infer the read from the film, so the label is a judgment, not the play call.
  - Only 2022-2024 are open (2025 is the vault), so these tests rest on three seasons. Coach moves within them are few, which makes H146's coach half thin.
- **Carries have no read label.** For runs, "undesigned" can only mean QB scrambles and broken plays. H141's run half is mostly a QB question.
- **A checkdown can be designed into a back's role.** A back's checkdowns may repeat as much as a receiver's first reads. That is H141's main way to fail.
- **Rule m for H143:** who was on the field on each play (participation) is known after the season only.
  - The play-level chance model is retrospective: it is fit on completed seasons.
  - In-season, a player's chances come from his forecast snaps and the team's forecast play mix, priced by last season's model.
  - That is a technical call, logged when the exploration runs.
- **H144 is the usual way's top-down chain,** with one extra step: the game's total first. The pace table and F58 (team totals are the more readable forecasts) already sit under it.
- **H145 sits beside two closed results:**
  - H111 failed: roles' coordinates didn't predict who took an absent player's targets.
  - F102 found that participation already holds the snap part.
  - H145 is about snaps and the stand-in's efficiency, so it is a new test, not a re-run.
