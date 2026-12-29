# Do two jobs lean on each other? (the CEO, 2026-12-28)

> "Is there a complimentary expert for voe and war to make a trilogy? Should we explore the association between a player's own role's dependence on the performance of the other roles on a given play? I mean to say, does a defensive line's poor performance measured by voe and war translate into the fact that a given role among the defensive backs carries less responsibility or that we can't untangle the two roles and their respective performances?"

**Status:** the CEO approved the first test (I1671, with H413 and H414) on 2026-12-28. The third expert (I1672) is still a proposal, not an approved project. This would be a new direction for `player-or-team`, whose question ([`KICKOFF.md`](KICKOFF.md)) is already "how much of a defender's value is his, and how much is the team around him?"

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

## Who suffers when the rush is late (the CEO, 2026-12-28)
> "The slot cornerback suffers the most when the pass rush is late, followed closely by the outside cornerback, while the deep safety suffers the least.
> A slot corner operates in the middle of the field with two-way leverage—meaning the receiver can break either inside or outside with no sideline to act as an extra defender. When a quarterback gets 3.5+ seconds in a clean pocket, no cornerback can mirror double moves and scramble-drill breaks indefinitely in open space.
>
> Over the past ten years (2016–2026), the 2021 Chicago Bears, 2021 San Francisco 49ers, 2024 New York Giants, and 2018 Arizona Cardinals are the clearest examples of secondaries whose top-10 passing yardage rankings were heavily inflated by their pass rush.
>
> When evaluating historical defenses, the statistical "tell" for a secondary being carried by its front is a top-10 ranking in net passing yards allowed paired with a high sack rate, alongside poor underlying coverage metrics (high opponent completion percentage, low interception totals, or high passing touchdowns allowed"

Logged as **H413** (the order) and **H414** (the tell). The CEO's confidence, 2026-12-28, before any test: "H413; 10%. H414; 30%." The four teams' numbers haven't been looked up.

**Closed:** H413 and H414 are both **Unclear (can't see it)**, closed as proposed 2026-12-29 (W39) after the CEO's next reply: "Yes retry half each with the average qb set back to zero. What should we work on next?". Results: [`RUSH_RESULTS.md`](RUSH_RESULTS.md).

**What the data can pick out:**
- **Slot corner: only partly.** Depth charts name a nickel corner for 0 teams in 2016, 7 in 2021 and 17 in 2024. The stand-in is the corner who comes on when a third one does. Who covered whom on a play isn't in free data; the side, depth and middle of the field of each throw are.
- **3.5+ seconds in a clean pocket:** time to throw is there for passes, 99% filled in 2022-2024. It is blank on nearly all sacks, so this reads throws only.
- **The tell:** every part is in the play-by-play.

**Readings fixed before any number, for H414:** top 10 in net passing yards allowed a game; sack rate in the top 10; and at least two of these three worse than the league average: completion percentage, interceptions and passing touchdowns allowed. The four named teams are reported apart, because they were picked with their results known.

**The rival explanation (I1673):** a team that often trails faces fewer throws, so its yards look low with no help from the rush.
