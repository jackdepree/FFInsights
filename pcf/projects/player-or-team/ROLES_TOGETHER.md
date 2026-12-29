# Do two jobs lean on each other? (the CEO, 2026-12-28)

> "Is there a complimentary expert for voe and war to make a trilogy? Should we explore the association between a player's own role's dependence on the performance of the other roles on a given play? I mean to say, does a defensive line's poor performance measured by voe and war translate into the fact that a given role among the defensive backs carries less responsibility or that we can't untangle the two roles and their respective performances?"

**Status:** a proposal. Nothing has run, and it isn't an approved project. This would be a new direction for `player-or-team`, whose question ([`KICKOFF.md`](KICKOFF.md)) is already "how much of a defender's value is his, and how much is the team around him?"

## The third question
- **VOE:** did he do his job?
- **WAR:** what would the team lose without him?
- **The third:** how much did his job depend on the men around him?

## Two different things in the CEO's question
1. **Responsibility.** If the rush is late, the secondary covers longer. That is a harder job, not a smaller one, so the same bad result should count less against a defensive back.
2. **Untangling.** Even if the rush matters, we may not be able to say how much of one result was whose.

## What we already know
| | Found |
|---|---|
| Good coverage lifts a rusher's hits and sacks | No: -0.0001 a snap (I824) |
| A rusher shows his talent only beside good coverage | Failed (H252) |
| A defender's hits, sacks, stops and passes broken up follow his team | Barely: every team part is under 0.25 (F1144) |
| A star lineman rests | Pressure -1.5 points, 0.014 seconds longer to throw (F1190): a small push on the men behind him |
| Lineups and play value alone split a player from his team | No (F752) |
| Matchup terms improve a team forecast | No (F588) |
| **A worse rush makes the same secondary's numbers worse** | **No test found in the logs** |

## The ideas
- **I1671, the first test:** the same defensive backs, in the same game, behind a better and a worse rush. Linemen rotate and defensive backs mostly stay, so the rush changes while the secondary doesn't.
- **I1672, the third expert:** a grid of who leans on whom. It earns its place only if taking out the help makes a rating carry better to a new team, the CEO's first priority.

**Traps:** coaches rest linemen in chosen spots. Good coverage also makes the quarterback hold the ball, so time to throw belongs to both groups. The pressure flag is blank or biased on sacks before 2023 (F34).
