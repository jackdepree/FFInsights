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
