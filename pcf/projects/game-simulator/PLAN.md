# The first simulator: exploration plan (2026-12-23)

**The CEO:** "Can we start the simulation? Do we have everything? I feel like we have enough to go off of here." The goal is **realistic games** ([`KICKOFF.md`](KICKOFF.md)). This is an exploration: it ends in a note and a go or no-go, not a shipped expert.

## What we expect
**A stunt double.** From the stands it passes for the star; up close, something gives it away. We're building the double to find out *what* gives it away. The parts that give it away are what we don't yet understand about games.

## The two versions
| | How it works |
|---|---|
| **A: no teams** | From kickoff to the final whistle, each play is a real play drawn from the league's earlier seasons in a like situation: down, distance, field spot, score, time left, half. It brings its own yards, clock and turnover. No memory from play to play |
| **B: two teams** | The same, tilted so the two sides differ by the gap expected before kickoff (Elo) |

Kickoffs, punts, field goals, extra points, two-point tries, penalties, return and defensive scores, timeouts, the two-minute warning and overtime are all in, under the rules of the season being simulated. When few like plays exist, widen the situation by a fixed order written down first.

**How it differs from `game-replay`:** that one replayed a team's own last eight games to forecast a score, and lost to Elo. This one is judged on whether its games look real, not on forecasts.

## Seasons
Each simulated season draws only from earlier seasons (the last six). **Build on 2012-2018. Then look once at 2019-2024**, after the code is committed. 2025 stays closed.

## The five checks
Each compares simulated and real games over the season's own matchups. **The yardstick:** how far real seasons sit from each other. A check passes if the simulator is no further from the real 2019-2024 than nearly all (95%) of the real gaps between seasons are. Write each measure's exact form before the first run.

| Check | Measures | Claude's odds that B passes |
|---|---|---|
| Scores | total, margin, share of finals by 3 and by 7, share of blowouts (17+) | 40% |
| Comebacks | how often a side wins from behind by 3, 7, 10, 14 and 17 at the half and entering the fourth | 45% |
| Drives | endings, plays, minutes, number per game | 60% |
| Big plays and turnovers | how often, and how they bunch in a game | 50% |
| Late game | run share, no-huddle and clock used between snaps, leading and trailing, last ten minutes | 45% |

I1132 (idea): **B passes at least three of the five**, 40%; middle 2 of 5 (80% 1 to 4).

**Planted check:** plant a known mistake (every side gets a good or bad day worth 0.05 EPA a play; separately, turnovers 20% too common) and show the checks catch it. A check that can't see its planted mistake can't pass anyone.

## The CEO's hunch: H324 (the CEO 40%, Claude 50%)
"Much better team ... better that day": blowouts are mostly one side winning snap after snap, not a few plays that snowballed. Real games, margins of 17+.

- **Real?** Split each game's drives into odd and even. After the expected gap and the score, does a side's edge in one half of its drives show up in the other? Version B has no good or bad days, so its games are the null: what's left above it is a real "day". Claude: 60% that something is there. A planted day must be recovered.
- **Whose doing is the blowout?** Split the average blowout margin into the gap expected before kickoff, the steady edge that day, and the five biggest plays (turnovers included). Taking away a winner's best five always shrinks the margin, so do the same in B's blowouts, and to the loser's best five. **Held** if the steady edge is more than half of the real margin and larger than in B's blowouts.
- **Does it pay?** Whether adding a "day" to B brings the blowout and bunching measures closer to real.

## The ideas (I1124-I1131)
Run a pasted idea **only if it could fix a check that failed**. First measure whether it is true in real games on 2012-2018, then add it to B and see if the failed check gets closer. The rest stay open, each with a one-line reason. Their odds are already in `IDEAS.md`.

## The noise, first
Before any check: how much one real season differs from the next on every measure, how much the simulator's answers move with its random seed, and how many games per matchup make that wobble small.

## What it can't show
A draw of real plays can't explain *why* a play worked, and it can't try a play nobody has run. It has no players in it, so it says nothing about anyone's stats.

## Done looks like
`EXPLORATION.md` with: the noise, the five checks in a table (real, A, B, yardstick, pass or fail), the planted checks, H324's two answers with intervals, the ideas run and not run, five simulated games told play by play for the CEO to read, and a go or no-go. Every number comes from a saved script and output in `explore/`.
