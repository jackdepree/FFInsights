# draft-slot: build bets (written 2026-12-13, before any build run)

Claude's odds, a middle and an 80% range, in the target's units. "Squared error" gains are the percent of the
comparison's held-out squared error of relative rookie usage removed (1.0 is a typical starter's usage), career
year 1, classes 2021-2024, unless said.

| # | Bet | Odds it holds | Middle | 80% range |
|---|---|---|---|---|
| B1 | **Gate I744** (odds and rule as written in `IDEAS.md`): contract vacancy beside log pick and position; 90% interval above zero **and** beats 19 copies | 30% | +0.5% | -0.2% to +2% |
| B2 | Rung 1 (linear) beats rung 0 (position x career-year mean) | 99% | +37% | +31% to +43% |
| B3 | Rung 2 (flexible curve, position slopes and growth, shrunk) beats rung 1 | 75% | +3% | +0.5% to +6% |
| B4 | Rung 3 (trees) beats rung 2 | 12% | -1% | -4% to +1.5% |
| B5 | The shipped rung beats all 19 shuffled-pick copies | 99% | +40% over the copies | +33% to +46% |
| B6 | 80% ranges cover 75-85% of held-out rows, judged part by part (rows with usage above 0, decision 0014) | 60% | 79% | 74% to 84% |
| B7 | The earlier-seasons check (classes 2017-2020) doesn't reverse | 95% | +35% over the baseline | +27% to +43% |
| B8 | H217's takeaway carries: position slopes add to the structured rung (drop them and the gain falls, interval above zero) | 65% | +1.5% | 0% to +3.5% |
| B9 | Downstream: the prior beside draft round lowers the rookie board's squared error (opportunities per team game, RB, WR, TE, classes 2019-2024) | 75% | +6% | +1% to +12% |
| I531 | **The drafting team's vacated opportunities beside draft capital** (the row's own odds, written 2026-12-06): it counts | 40% | +4% | -2% to +10% |

**What the other backlog ideas need, so they aren't run here:**

- **I205** (draft round in aging's life table; home `career-snaps`): needs aging's life-table pipeline, a different
  model and target.
- **I738** (guaranteed money, veterans; home D11): a veteran question on a different population; D11 keeps it for
  a build-chat night with its design calls.
- I264 and the rest of the open list don't use the draft, rookie usage or contract vacancy.

If the gate holds, the trees and the structured rung also read contract vacancy, and B3 and B4 are read with it.
