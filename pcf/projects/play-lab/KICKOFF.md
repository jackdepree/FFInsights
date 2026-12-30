# Play lab (`play-lab`): kickoff

**Status:** exploring, started 2026-12-29 on the CEO's word ("I think we should totally do this. We can start small."). The name is Claude's working name; the CEO can change it.

## In one line
A small football world where 22 players have traits and jobs, move on a field, and win or lose each contact. We know every true cause in it, because we wrote them.

## The CEO's idea, word for word (2026-12-29)

> I think we should explore a passing play first rather than a running play. But a lot of the mechanics are still quite similar. So my question would be, how could we build a simulation, first of all? Because I have no idea the limits or the methodologies of building some sort of physical simulation where we're simulating real people and real numbers. And obviously we don't have to create visuals or anything crazy, but we do have to have traits that we assign each player and each position and each role. And then we need to assign odds of success for each trait. And then for every moment that passes, we simulate and randomly select a success, fail, or neutral, because every player has a goal and a job and an assignment. So I would want to simulate at the lowest level possible without obviously overfitting. And we could even have models that only see the higher level outcomes compared to the lower level causal effects and the physical real world. So my idea would be basically we're mapping every single player onto a field, and then we're interacting the players against the field and against other people on the field, other persons. And then when an interaction occurs, either with oneself or with another player, we randomly select between a success, fail, or neutral outcome based on the player traits. And we can arbitrarily choose these traits to see if we simulate, maybe like let's say we simulate 100 plays, do those 100 play outcomes, the high level outcomes, match what we observe. And then also, because we can't use the tracking data, I can help with my opinion. I can watch plays and I can watch the simulation and see how the outcomes and the interactions and the physical aspects of the play work, and I can give my gut check, and I can even map out some plays. I don't know how you would best want me to map out plays, but I don't know if we would need a new software for this, or I don't know if we could use Python or Rust, or how, I don't know what the best methodology is to do this, but as long as it's free and as long as I can help as much as you need me to, then I think we should totally do this. We can start small. We could start with maybe just the offensive line against the defensive line, or we could just start with the wide receivers against the defensive backs. We can do whatever you want, or whatever you think is best, whatever you think gives the best return on investment, and depending on how the first couple sessions go, we can increase our investment into this project. I don't know what you would want to call this, because we already have a game simulator, so I don't know if this would be a video game or a physical simulator, or however we should call this, but I think this would be a really cool project.

## How it differs from the game simulator
[`game-simulator`](../game-simulator/BRIEF.md) copies whole real plays from similar spots. It has no players and can't answer "what if the left tackle were worse?". The play lab builds one play from its players and doesn't play whole games.

## The usual way
- **Agent-based models** (crowds, traffic, epidemics): simple rules for each person, then see what the crowd does. They are tuned until the crowd looks right, then judged on something they weren't tuned to.
- **Sports video games:** ratings for each player, an assignment for each play, dice on contact.
- **Football research** learned movement from tracking data ([defenders, 2021](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8353517/); [ball carriers, 2026](https://arxiv.org/html/2603.17866)). We can't use that data here, so we go from rules to outcomes instead.

**Analogies.** A wind tunnel: the model plane isn't the plane, but you can change one wing and see what moves. A driving test course: we built the hazards, so we know whether the driver saw them.

## The design
The CEO's traits and version 2 are in [`TRAITS.md`](TRAITS.md).

1. **The field** is a flat grid of yards. Time moves in steps of a twentieth of a second. No visuals are needed for the numbers; a simple page with moving dots is for the CEO's eye.
2. **Bodies.** Each player has a place, a direction, a weight, a top speed and a burst. Movement is physics, not dice.
3. **Traits.** A few per role, on one scale (0 is average, 1 is a clearly good starter). Start with invented players.
4. **Jobs.** Each player has an assignment (block this man, rush this lane, drop and throw at this time) and picks a direction toward it every step.
5. **Contact is where the dice are** (the CEO's success, neutral or fail). When two players meet, the odds come from their traits, the angle and speed. **The odds are set per second, not per step,** so cutting time finer doesn't change who wins.
6. **The same dice, one change.** Replay a play with the same random numbers and one trait changed. The gap is the true effect for that very play, which real football never shows.

## Matching reality without fooling ourselves
- **Tune on some real numbers, test on others.** Tune to four-man rushes; then forecast three, five and six without touching anything. A sim that only matches what it was tuned to has shown nothing.
- **Keep every setting that fits, not the best one.** Many trait settings will give the same pressure rate. We keep them all and report what they disagree on. Those disagreements are what our free data can't tell us, and where the CEO's eye helps most.
- **100 plays are for watching, 10,000 or more for numbers.** In 100 plays a 35% pressure rate can read anywhere from about 26% to 44% by luck.
- **Few knobs.** Each new trait must fix a miss on a number that wasn't tuned. No fix, no trait.
- **Two views.** The lab keeps the truth; a "box score" view keeps only what our real data has. Models that see only the second try to recover the first.

## What real data can check (checked 2026-12-29, free, 2016-2024)
| Number | Rows | Trap |
|---|---|---|
| Time to throw | about 18,000 to 20,000 throws a season | Blank on almost every sack; the source changed in 2023 (median 2.64 s in 2022, 2.41 s in 2023) |
| Pressure, yes or no | the same plays | Blank on sacks before 2023, so tune on one source only |
| Number of rushers | about 20,000 a season | How many, not who |
| Sacks, sack yards, scrambles | every play | |
| Height, weight, 40, agility drills | the combine, by player | Many men missing |

**What free data can't check:** who blocked whom, how long each block held, where anyone stood. Those come from the CEO's eye, and stay labelled as opinion.

## Tools
Python and NumPy, already installed. Rust would run faster, but a pocket of ten men doesn't need it; if whole plays get slow, revisit. The viewer is one web page that opens in any browser: free, nothing to install.

## Steps
| Step | What | Moves on when |
|---|---|---|
| **1. The pocket** | Four rushers, five blockers, a QB who throws at a set time; then three to six rushers | It forecasts pressure for rush sizes it wasn't tuned to, and the CEO finds the plays believable |
| 2. Causal exam | Hide the truth, give our methods the box-score view, see who recovers the blocker, rusher and QB shares | We know which of our methods to trust on sacks |
| 3. Routes against coverage | Receivers, defensive backs, separation over time | Completion by depth and time, not tuned to |
| 4. The whole dropback | A QB who reads, joins 1 and 3 | |

**Why the pocket first:** fewest men and simplest jobs, the most real numbers to check against, and it is where our real-data methods just hit a wall (nobody could split a sack between the line and the play caller, F1785 to F1788 and [`voe/sack_share/RESULTS.md`](../voe/sack_share/RESULTS.md)).

## What's next (the CEO, 2026-12-29: "Then start the session to continue the play lab improvements and expansion.")
A second session, in its own branch cut from the pocket's, does two things in this order:
1. **Expansion, step 3's first piece:** one receiver against one defensive back. It doesn't need the pocket's result.
2. **Improvement, version 1.3:** the quarterback reacts to a free rusher ([`QB_UNDER_PRESSURE.md`](QB_UNDER_PRESSURE.md)), once version 1.2's final settings and scores are committed.

**Changed 2026-12-30:** version 1.3 is now the shape of the pocket, from the CEO's notes on 1.2's plays ([`POCKET_SHAPE.md`](POCKET_SHAPE.md)). The blitz path and the quarterback's decisions wait behind it.

The pocket's session keeps version 1.2: its scores and 20 plays. Step 2 (the causal exam) comes after.

## The case against
- Rules we wrote can only give back what we put in. "The lab says the tackle matters most" is about our rules until a real number we didn't tune agrees.
- It can look right and be wrong inside. That is why step 1 is judged on numbers it wasn't tuned to.
- It won't beat the market, and isn't meant to.

## How the CEO helps
1. **Watch and judge.** For each batch of plays: believable or not, and what looked wrong, in plain words.
2. **Traits and jobs.** What makes a rusher win, and what makes a blocker lose.
3. **Draw plays.** Later, by dragging dots on the same page; until then, plain words are enough.

## Hunches
None recorded yet. They are the CEO's only, with a confidence before any test.
