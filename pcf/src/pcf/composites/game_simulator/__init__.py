"""The game simulator (project `game-simulator`, brief projects/game-simulator/BRIEF.md).

It plays whole games by copying real plays from the same spot (score, clock, down, distance, field,
timeouts) out of the six seasons before, tilted by the two teams. In the order data flows:

| Module | What |
|---|---|
| `records` | one play table for real and simulated games, Elo's expected margin and the points-value table, all through the `as_of` gateway |
| `engine` | the simulator itself, many games at once as arrays |
| `ratings` | each side's offense-against-defense surplus from earlier weeks |
| `measures` | the 41 numbers that say how real the games look |
| `harness` | configurations, calibration, runs over seasons and seeds, scoring |
| `fromhere` | "from here" answers: who wins and how the game ends from any spot |
| `tell` | a fake game told play by play |
| `store` | the only module that reads or writes files (the inputs it built through the gateway) |
"""

# ruff: noqa: E501
