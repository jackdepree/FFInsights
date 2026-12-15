# Results: Known truths (`known-truths`)

> An experiment, not a model: no champion, no vault, no interface. Parked by the CEO on 2026-12-15: "I think we can close the known truths project for now. I think we did a lot." Detail in [EXPLORATION.md](EXPLORATION.md); this page is what a later project should know without reading it.

**Date:** 2026-12-15 · **Brief:** [BRIEF.md](BRIEF.md) · **Scripts:** [`explore/`](explore/)

## In short

Our methods find known truths when the cause leaves a trace in the data: the 2015 extra-point move from the kicks alone, wind on kicks from a weather source that doesn't name it, the down and score from the calls. They fail where the data can't separate two causes. The biggest case is lineup data: it can't say how much of a player's credit is his and how much is his team's. Players who change teams are the only clean read, and they carry about +0.10 to +0.13 season to season. Three looks, 5 hunches and 39 ideas.

**Against the frame** (EXPLORATION.md, "What we expect": a lab running its calibration standards): most of it matched. What went against it:
- The planted-skill league showed EPA is learnable, but only in sums of hundreds of plays (I853). A cleaner target helps a lot there and not at all on real plays (I847).
- The two-way model (players plus team-seasons) was expected to split player from team, using movers. It finds planted team effects only at rank r +0.57 (I854). On real plays it leaves almost no carry for anyone (I856, I857).

**What matched, in one line each:**
- The extra-point move and wind came back.
- The opponent averages out over a season.
- The line is the most team-shaped group.

| Check | Result |
|---|---|
| Planted effects (W37) | Found at size: I834, I838, I846's role effect (82%), I852's garbage-time bias. Not found: I860's sorting (planted +0.30 read as +0.07), I854's team effects (+0.57) |
| Zero controls | Punter and alphabet zero; jersey number isn't a zero (r +0.185, I843) |
| Leakage | Every fitted transform fit on earlier seasons (W27); I861 redone point-in-time from week-1 rosters (I872) |
| Re-runs that changed a verdict | I864 (the solver's tolerance); I850 and I851's apparent gains were shrinkage, not information |

## Hunch verdicts

All closed in [`HUNCHES.md`](../HUNCHES.md): H255 and H257 held; H256, H258 and H259 failed.

## Findings

F748-F756 in [`FINDINGS.md`](../FINDINGS.md) (with F747 from I847), indexed in [`KNOWLEDGE.md`](../KNOWLEDGE.md).

## The case against

- **The fake leagues are friendly.** Skill is planted in yards only, at one size, the same everywhere on the field. Completion, pressure and context-dependent skill weren't planted, and the two-way model's failure could partly be the plant's shape.
- **The penalty choice matters.** One alpha a season for the per-season reads, 10,000 pooled. Carry moves with alpha (0.20 to 0.50 on one season pair). The verdicts held at the alphas checked, but not at every alpha.
- **Many tests.** 39 ideas at 90% intervals: one or two passes could be luck, most likely among the "flagged small" graduates (I861, I866).

## Pitfalls

- **Duplicated rows look like gains.** They halve a ridge's penalty and fool early stopping. Report rank r beside the slope (I850, I851).
- **Shrinkage makes nulls loud.** A ridge's snaps-to-effect link exists by construction (I868). Gap tests on ridge credit need a fake league with the same snaps.
- **Solver tolerance changes near-unpenalized fits** (I864). Use 1e-6 or tighter.
- **A "zero" control must be checked.** Jersey numbers carry position.
- **Next season's participation is look-ahead for rosters.** Use week-1 weekly rosters (I872).

## Not looked at

- Coordinators and coaching trees (not in free data; a data addition for the CEO).
- Completion and pressure as planted skill.
- I848 (the market against our backup-QB cost), homed to night batch N21.

## Could be improved

1. **Feed I861's roster net into our team ratings** as a preseason input beside Elo (season level +0.147; nothing beside the closing line).
2. **Use the completeness map (I841) before any new test,** to know whether a null can be seen at the size bet.
3. **For player value, read movers' carry, not stayers'.**

## Don't redo

- Augmentation, bagging, multi-task nets or a cleaner target to learn skill from EPA (I847, I849-I851).
- The two-way model on lineup data as a player-from-team splitter, or as a sorting measure (I854-I860).
- Behaviours as the team effect's makeup (I871: 7.5%), the QB's distortion of other players (I863), the opponent as an omitted factor (I867).

## Open questions for the CEO

- Should the roster net (I861/I872) go to whichever build next owns preseason team ratings?
- Do we look for a free source of coordinators and coaching trees? It's a data addition, so it needs your sign-off.
