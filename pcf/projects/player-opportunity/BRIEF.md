# Player opportunity: each player's volume and role for the coming games

> **Status:** kickoff, 2026-11-30 (the CEO: "We are going to kick off another project here right now while the build runs on its own in the other chat"). The usual way and two analogies are below, with what PCF already has. Next: the CEO's hunches, with odds and sizes, before any recommendation.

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

*(to come, word for word, each with its odds and a size)*

Some prompts, if they help (no view from Claude yet):
- **What should it forecast?** Snaps, routes, targets, carries, red-zone chances, expected points, or all of them? And over what horizon: next game, next 3, rest of season, next season?
- **Top-down or bottom-up:** team totals first, or players first?
- **When a starter is out,** who takes his work: the next man up, everyone by share, or whoever has the closest role?
- **Coaches:** do some coaches spread the ball and others feed one player, and does that carry to a new team?
- **Game script:** does a team that's expected to trail throw more to its slot receivers and pass-catching backs, beyond the pass rate?
- **Anything the usual way gets wrong,** from watching football.
