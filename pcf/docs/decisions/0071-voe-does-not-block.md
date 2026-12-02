# 0071: in-season VOE no longer blocks the game simulator

**Date:** 2026-12-02 · **Decided by:** the CEO · **Project:** team-strength (kickoff), game-simulator, voe-live

## The decision

> The CEO, 2026-12-02: "I think VOE shouldn't hold up anything unless we like do a brief and exploration that finds that maybe we should hold up because maybe VOE has some information that we're going to want. Like maybe the VOE output is something we're going to really want, but maybe it isn't. So I think a brief and exploration can always happen, but it might not. But a brief and exploration might not be done until we figure out that we actually are have missing pieces."

- **`voe-live` leaves `game-simulator`'s `depends_on`** in `projects/registry.yaml`. Nothing else in the registry depends on VOE.
- **VOE stays parked** (since 2026-11-20). No VOE brief or exploration is planned.
- **How VOE comes back:** an exploration or a build finds a missing piece that player value over expected might fill, for example a team or player forecast that misses where a player's own on-field value would say why. The finding goes to the CEO, who decides whether to open a VOE brief and exploration.

## Why

- VOE has had five looks. Most on-field value is the team's, QBs are the exception, and H90-H92 failed (findings F36-F38).
- qb-talent now covers the QB's value in points.
- Holding the simulator for an expert that may never ship would block the path to the April checkpoint: weekly fantasy projections, with ranges, working on past seasons.

## Update (2026-12-02, after team-strength's exploration)

Team-strength's bottom-up view lost to top-down by 6.5% on next game's margin. The parts we have (the QB, the line, the front) leave out receivers, backs, coverage and special teams. That is the missing piece this decision names. The CEO, the same day: "2 yes we will eventually re-open the voe expert." VOE stays parked for now and reopens later, by the CEO's call.

## Update (2026-12-02, after team-strength's limits look and park)

The limits look found that dline-play's run rating hurts bottom-up, and passing is the one unit where the parts add. The CEO, the same day, on VOE's shape when it reopens:

> "for VOE, I think we can definitely start with the passing, but I still want VOE to be a very cohesive and broad model. It's really like my golden star, my golden vision of like what we can do with the data, kind of like map everything out, almost like using a transformer, or all we need is attention. Just give all of this mapping data into the VOE model, and maybe we find that we don't make it predict EPA per play. Maybe we have it predict something that's more stable, and maybe we just make a bunch of different smaller VOE models or experts that predict different things, like maybe pressures over expected as a model, because maybe pressures are more explainable by mappings and alignment and schemes and roles and conditions and game state and all that kind of stuff. So, and skill. And so we can explore that further."

- **When VOE reopens:** passing first; the target may be something steadier than EPA a play; VOE may become a family of smaller experts, each over expected on its own outcome (pressures over expected is the CEO's example).
- **Not decided yet:** when it reopens, and whether the next step is dline-play's run rating, untested ideas, past hunches, or the unused charting data. The CEO: "I don't know what I necessarily want to do right now."
