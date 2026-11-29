# Line play: how well an offensive line protects and blocks, as a unit

> **Status:** kickoff, 2026-11-28 (the CEO: "I'd like to do offensive line-play as the next expert."). The usual way and two analogies are below, with what PCF already knows. The CEO's hunches came 2026-11-28, word for word below (H137 to H140), and the CEO's answers on sizes, H139's reading, H140's target and the methods (all three) came the same day. The pass rules are below, written before any test. Next: the exploration.

## Why now

- **It's the last unit of the offense without an expert.** qb-talent (the passer), skill-over-expected (receivers' and backs' traits) and context (the play's expectation) are built or briefed. The line shows up in all of them as the part to take out: the pressure in a QB's sacks, the yards before contact in a back's carries.
- **Several projects already found the line is the owner.** One lineman's pressure number is his line's (F10, F114). His sacks are his team's (F42). Yards before contact are the line's, and yards after contact are the runner's (F11). Nothing yet rates the line itself, with a range, for the experts above it to read.

## The usual way

- **Grades by hand:** PFF charts every snap and grades each lineman on each play. It's paid, so it's out (rule b).
- **Win rates from tracking:** ESPN's pass block win rate asks whether every blocker held his block for 2.5 seconds, and run block win rate does the same for runs. Tracking isn't free.
- **Team rates in public work:**
  - sack rate and pressure rate allowed, adjusted for the opponent and the situation;
  - time to throw;
  - for runs, the first yards of a carry credited to the line and the rest to the runner (Football Outsiders' adjusted line yards).
- **The common view:** line play is the unit and its continuity more than any one star.

## Two analogies

- **A rowing eight.** The boat's speed is easy to measure, and each rower's part is hidden inside it. Coaches use **seat racing**: swap one rower between two boats and time both. For us, the swaps are injuries and lineup changes: a game where one starter sits and a backup plays.
- **A levee, or a chain** (economics' O-ring theory: one failure sinks the whole product). If line play is a weakest-link job, the worst lineman decides more than the average one. The opposite is a **strongest-link** game, where one star carries the team.

## What we already have

**Findings** (`FINDINGS.md`):
- **The line owns the pressure, not one lineman:** a lineman's on-field pressure number repeats for stayers (0.28) but movers keep none of it (F10). The owner split (his own shrunk number plus the change in his line's) is the only rung that reads him (F114, +4.0% to +4.7%, not shipped).
- **His sacks are his team's** (F42): every lineman measure of the sack repeats 0.20-0.32, and movers keep 0-26%.
- **The QB owns what happens after a pressure** (H82, held): QB movers keep 101-107% of sacks per pressure, and linemen 4-11%. The pressure itself is about half the QB's (QB movers keep 47%).
- **Yards before contact are the line's** (F11): they repeat 0.23 and movers keep 54%, steadier within a season (0.49).
- **Rushing yards over expected repeat only when the expectation sees the blocking** (F12).
- **Plus-minus for linemen** (H69, voe): repeats 0.30 season to season for OL, but movers keep 0.07. It's mostly the team.
- **A QB's raw sack rate is the one trait that pays on the yards yardstick** (F116, +0.66% of passing yards' squared error).

**Data** (`docs/DATA_SOURCES.md`):
- **Participation** (2016-2025, after the season only): who was on the field, the pressure flag, time to throw. The pressure flag is empty on every sack before 2023 (count a sack as a pressure).
- **Play-by-play** (1999 on): sacks, QB hits, run gap and location, the expected pass rate. **Context-live's** `pressure_prob` gives the play's expected pressure.
- **PFR advanced stats** (2018 on, weekly): yards before contact, pressures, hurries and knockdowns for passers and rushers. No blocks allowed for each lineman.
- **FTN charting** (2022 on): blitzes and the number of pass rushers.
- **Snap counts and depth charts:** who started and who played, for lineups and continuity.
- **No per-lineman grade exists in free data.** Anything about one lineman is read from the line's results while he's on the field.

**The ideas that fit** (`NIGHT_BATCHES.md` has their homes):
- **I81** (N8): linemen's absences on pressure, not EPA.
- **I99** (N8): each player on the outcome nearest his job.
- **I171:** the owner split for movers of team-owned traits.
- **I75** (killed): roster continuity as a team feature. It failed alone, and added +2.2% beside Elo.

## The CEO's hunches (2026-11-28, word for word)

- **H137 (30%):** "I am 30% confident that we can use plus minus to discover the weakest link. We can measure this hunch by snap share between offensive linemen, mostly by comparing backups against starters, as backups should almost always have negative plus-minus."
- **H138 (70%):** "I am 70% confident that the longer an offensive line has played together the better they are, because that measure is bias towards good players as good players will be more likely to play more and longer."
- **H139 (30%):** "I am 30% confident that there is a correlation within an offensive line, not between lines."
- **H140 (40%):** "I am 40% confident that we could find a significant feature if we condition or compare the qb pressure-to-sack rate against the pressure rate, this way, we can try to estimate the skill of the qb to avoid sacks and the oline's talent of avoiding opportunities for sacks."
  - Beside it, a guess with no odds: "I would guess that the quarterback owns the sack rate and the line owns the pressure." This restates H82, which held, so it's in H140's row rather than a new one.
- **What it feeds:** "This expert should feed all of those downstream models that you mentioned": QB fantasy points, a back's yards, sacks and totals in betting.

Claude's odds beside each are in `HUNCHES.md`.

## Claude's reading of the hunches (assumptions first)

- **H137, plus-minus for the weakest link.**
  - **Assumes:** lineups change often enough to separate five players who are almost always on together. Injuries are the seat races.
  - **Limit:** backups have few snaps, so a shrunk plus-minus pulls them toward 0. "Almost always negative" may fail for that reason, not because backups are good. The cleaner outcome is pressure over expected, not EPA (less luck: I81).
  - **Simpler alternative:** the line's results in games with a backup in, against games with the starter (I81's design), without a full plus-minus.
- **H138, continuity.**
  - **Assumes:** "longer together" can be counted from snaps with the same five, or from returning starters.
  - **Limit:** the CEO names the bias already. Good linemen stay and play, so a raw link carries talent. The test that tells "together" apart from "good" holds the players fixed: the same line early and late in a season, or continuity beside the line's own past rating.
- **H139, within a line, not between lines.** The CEO's reading: the same five play better as their snaps together grow, so their pressure rate falls. That is H138 with the players held fixed, which is the test that tells "together" apart from "good".
  - **Limit:** lines that stay together are healthy ones, and pressure moves with the schedule and the week of the season. The test takes out the league's week-of-season trend and the opponent's pass rush.
- **H140, the two-part split.**
  - **Assumes:** pressure allowed and sacks per pressure are separate, real traits with different owners (H82 and F114 say yes).
  - **Open:** which target the "significant feature" is for. Next games' sacks is the nearest. Passing yards is the yardstick, where the plain sack rate already pays +0.66%.

## The methods (to pick together)

1. **The simple version:** the line's own rates. Pressure over expected and sacks over expected allowed, and yards before contact, each shrunk by its stabilization constant and adjusted for the opponent's pass rush and run defense. This is the baseline every other rung must beat (rule k).
2. **Seat racing:** every game a lineup changes is a natural experiment. A ridge plus-minus on each dropback's pressure over expected (and each carry's yards before contact), with all five linemen, the QB and the opponent's rushers. Its prior comes from the position, and backups against starters is H137's test.
3. **Exploratory: the line's production function.** Fit how five linemen add up to the line, with one bend parameter from economics' CES function. At one end the line is its average lineman. At the other end it is its weakest one (the O-ring), and the data picks the bend.
   - **Assumes:** method 2's lineman values are good enough to feed it.
   - **Costs:** a session.
   - **Tests:** H137's weakest link directly, and says how much a backup costs.

## What we expect

**The frame: a rowing eight.** The boat's speed is real and repeats, while each rower is hard to see outside the swaps. Line play should come out the same way:
- a team trait that repeats about 0.3 season to season (F10);
- faint individual values that show mostly when a starter sits;
- a QB who owns the step from pressure to sack.

**Where it sits with the other experts:**
- It **feeds** qb-talent (the pressure taken out of his sacks), skill-over-expected's backs (the yards before contact taken out), context's pressure expectation, team-efficiency and Elo, and the market's sack and total props.
- It **overlaps** with skill-over-expected's owner split (F114). It shouldn't redo F10, F42 or F114.

**Expected results, in plain units:**
- The line's pressure over expected repeats 0.25-0.35, and yards before contact 0.2-0.3.
- Continuity adds little once talent is counted: under +1% of the squared error.
- The two-part split pays on next games' sacks by a few percent, and under 1% on passing yards.

## The CEO's answers (2026-11-28)

> "1; the sizes will be small like 1-4% error. 2; looking within a line, as they earn more snaps together they also play better together. So, their pressure rate drops as the consecutive snaps together and games on the same team grow, the pressure rate also decreases within the same line. 3; c. 4; all three"

- **Sizes:** 1-4% of the error, for every hunch.
- **H139** is read as the within-line test above.
- **H140's target:** both, next games' sacks and passing yards (with QB fantasy points).
- **Methods:** all three.

## The pass rules (written 2026-11-28, before any test)

**The noise ceiling comes first:** for the line's pressure over expected per team-game and per season, measure split halves, season to season, the hindsight oracle's room on next games, and the fitting noise (seeds, row order).

**Then each hunch:**
- **H137 holds** if both parts hold:
  - backups' shrunk plus-minus on pressure over expected sits below starters' (the 90% interval of the gap is below 0);
  - the line's weakest value adds beyond its average on next games' pressure over expected (an interval clear of 0).
  - Also reported: the share of backups below zero, the CEO's "almost always".
- **H138 holds** if a line's continuity (snaps and games together of the current five) goes with lower pressure over expected, clear of 0, with nothing held fixed. The CEO's claim includes the talent bias. Its side bet holds the players fixed.
- **H139 holds** if, within the same five (a line fixed effect), pressure over expected falls as snaps together grow, beyond the league's week-of-season trend and the opponent's pass rush. The slope's 90% interval must sit below 0.
- **H140 holds** if the two parts together clearly improve next games' sacks, or passing yards, beside the QB's plain sack rate. The two parts are the line's pressure over expected allowed and the QB's sacks per pressure. Both targets are reported.
- **The method rungs:** the CES bend (method 3) is read against method 2's plain average of the five. The tie goes to the average (rule k).
