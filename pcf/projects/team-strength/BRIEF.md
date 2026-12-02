# Brief: Team strength (`team-strength`)

> **Status:** kickoff, 2026-12-02 (the CEO: "Okay, let's start the team strength expert."). The usual way, two analogies and what PCF already has are below. No recommendation yet: the CEO's hunches come next, then the methods, the frame and the pass rules. · **Layer:** composite · **Cadence:** in_season (and the preseason, if the CEO's hunches point there)

## Why now

- **Everything it reads is built:** Elo, team-efficiency, qb-talent, line-play, dline-play, pace, environment, availability and game-replay are all done.
- **The game simulator waits on it.** The CEO decided on 2026-12-02 that in-season VOE no longer blocks the simulator (decision 0071), so team-strength is now first in line for the simulator.
- **Ten open ideas are homed here:**
  - I41 (a new head coach's defense shift), I54 (the offense's flat shift after an in-season QB change), I247 (the backup-start offset by dropbacks seen): all three graduated from N4.
  - I380 (that offset as a smooth prior), I381 (the scheme shift after a QB change), I382 (the new starter's time on the team and with the coach), I384 (a backup start lowers the team's pass rate).
  - Retro 7's dreams: I411 (one shift table for every kind of change), I419 (a head coach's efficiency arrives in his second season) and I420 (a roster's aging as a team shift).
- **The next build starts retro 8.** game-replay was the first build since retro 7.

## The usual way

- **A power rating** is a team's worth in points against an average team on a neutral field. The well-known ones:
  - FiveThirtyEight's Elo, adjusted for the starting QB;
  - ESPN's FPI;
  - Sagarin's and Massey's ratings;
  - the bettors' own ratings.
- **They're built from three things:**
  - results (margins, and Elo's updates after each game);
  - efficiency adjusted for the opponent (EPA a play, success rate, DVOA);
  - a preseason prior: last season's rating pulled about a third of the way back to average, plus roster changes and the market's win totals.
- **On top of the rating, each game gets adjustments:**
  - home field;
  - rest and travel;
  - the starting QB, which is the biggest single adjustment;
  - injuries and weather.
- **The yardstick is the closing spread.** A good rating lands within a point or so of the market on most games. The market is the benchmark nobody beats by much.

## Two analogies

- **A conglomerate's sum of the parts** (equity analysis).
  - An analyst values a conglomerate two ways:
    - **Top-down:** what the whole company is worth from its earnings and its stock price.
    - **Bottom-up:** valuing each division on its own and adding them up.
  - The two rarely agree, and the gap (the "conglomerate discount") is itself information.
  - **For us:**
    - **Top-down** is Elo and team-efficiency, which read the team's results.
    - **Bottom-up** is the units: the QB (qb-talent's points to his team), the line (line-play), the front (dline-play), with pace and the coaches on top.
  - **The open questions:**
    - Do the units add up to the whole, or overlap? Elo and efficiency already agree at r 0.90.
    - When top-down and bottom-up disagree, which one is right next week?
    - Is the gap a signal of its own, like a team whose units are better than its results?
- **Sensor fusion in navigation** (a Kalman filter).
  - A ship's navigator keeps a running position from speed and heading ("dead reckoning"). Each new fix (a GPS reading, a star sight) corrects it, weighted by how noisy that fix is.
  - **When the captain changes course, the navigator moves the estimate at once.** He doesn't wait for the next fixes to show the turn.
  - **For us:**
    - The rating is the dead reckoning.
    - Each game's result and efficiency is a noisy fix.
    - A known change (a new starting QB, a new head coach, a backup start, a star out) is a course change, known before the next game shows it.
  - **The open questions:**
    - How much should one game move the rating, and does that differ by team or by season?
    - Which changes should move it before any game is played? Our change rows say flat shifts (F380-F382), and I411 asks for one table for all of them.

## What we already have

**Ratings and forecasts:**
- **Elo** (`elo`): each team's rating and pre-game win chance, and the margin and total it implies. It misses next game's margin by 10.18 points a game.
- **team-efficiency:** offense and defense EPA ratings, adjusted for the opponent.
  - Its margins correlate with Elo's at r 0.90.
  - Alone it misses by 10.26 points; with Elo, 10.15 (−0.26%, a tie; team-efficiency R18).
- **qb-talent:** the QB's next-game and next-season EPA a dropback, his designed runs, and his value in points against the average backup. The market moves about two-thirds of that value (F184, F185).
- **line-play and dline-play:** the line's pass and run ratings, the front's pressure and run defense, and the matchup.
- **pace and environment:** the play mix and the conditions' tax.
- **game-replay:** the shipped cone around Elo's centre, with 80% bands holding 80-83%. **The market's own cone beats every rung we have by 2-4%** (F406).
- **availability:** who plays, and games lost.

**What the findings say about team strength** (`FINDINGS.md`, Teams and Coaches and play-callers):
- **After a change, the forecasts miss by a flat shift:**
  - a new starting QB in season: the offense does worse for 4 games whoever comes in (F381);
  - a new head coach: his defense allows more in his first 4 games (F380, flagged small);
  - a backup start: a narrower game plan (F390).
- **How a team plays follows its play-callers; how well it plays doesn't follow the head coach** (F385). A defense's faced tendencies follow its defensive coordinator (F391).
- **Roster continuity on its own adds nothing** (F56). The snap-weighted games-lost forecast beside Elo gained in only one season (F75).
- **Betting against the line on change games alone doesn't pay** (F7, F50).

**VOE:** parked since 2026-11-20. It isn't needed for team-strength, and it no longer blocks the simulator (decision 0071). If this exploration finds a missing piece that VOE might hold, it says so, and the CEO decides whether to reopen it.

## What it predicts and how it's split (the CEO, 2026-12-02)

> "I think it should definitely predict, I would say, all three. So it should predict the next game margin, it should predict the rest of season, and it should predict the next season win total. I think it should definitely be an offensive rating and a defensive rating. I think it would be interesting to split it by both offensive passing, offensive rushing, defensive passing, defensive rushing. I think that would be smart."

- **Three horizons:** next game's margin, the rest of the season, and next season's win total.
- **Four unit ratings:** offensive passing, offensive rushing, defensive passing and defensive rushing. Together they make an offense rating and a defense rating, and those make the team's.

## CEO hunches (2026-12-02)

The full rows, with the usual way and Claude's side bets, are in `HUNCHES.md`. The CEO's words are recorded there in full.

| # | Hunch | The CEO's confidence | Claude, for the claim as worded |
|---|---|---|---|
| H166 | **Top-down and bottom-up together forecast next game's margin better than either alone** | 75% | 50%; about +0.5% of the margin's squared error (80% −0.1% to +1.5%) |
| H167 | **The parts add up to the whole** (Claude's reading: the four bottom-up unit ratings add up to the top-down rating, slope 0.8-1.2, with nothing left over that predicts) | 30% | 25% |
| H168 | **When the two views disagree, top-down is closer,** because we don't have VOE yet (with VOE, the CEO would lean bottom-up, for its player-by-player detail and matchups like receiver against cornerback) | 40% | 60% |
| H169 | **A game's noisiness can weight how much it moves the estimate** | 10% | 20% |
| H170 | **Known changes move the unit ratings:** a new QB or head coach, a backup starting, a good left tackle out (rushing worse), a safety out (pass defense worse, more big plays) | 90% | 70%; a non-QB starter beyond his unit's average, 25% |
| H171 | **One game moves the rating little, unless it was a convincing result:** its expected margin (replayed, shuffled, EPA, first downs) was large too | "Pretty confident" (number to come) | 30% (conditional, so P2 is against it); plain twin I432 |

**A method push from the CEO** (in H168's words): "a lot of previous expert outcomes should be fed into this to create interaction effects, especially when we're going from the bottom up perspective". That covers tendencies (pressure rate and run rate on first down), schemes and roles. It's in method 2 below.

## Methods (draft, the CEO takes part in the choice)

1. **Top-down (the usual way).**
   - Four unit ratings from opponent-adjusted EPA (team-efficiency already makes most of them), next to Elo.
   - A preseason starting point pulled toward average, converted to points.
   - **Assumes** results already hold most of what the parts know.
   - **Cost:** small. Most of it exists.
2. **Bottom-up, with the CEO's interactions.**
   - **Each unit from the experts that rate its parts:**
     - offensive passing from qb-talent, line-play's pass protection and the receivers' roles;
     - offensive rushing from line-play's run rating;
     - defensive passing from dline-play's pressure;
     - defensive rushing from dline-play's run defense.
   - **On top of the parts:** pace's tendencies, the schemes, the change shifts (I411; H170) and availability.
   - **Combined by a lasso inside the folds,** then a rung with chosen matchup interactions:
     - the offense's pass protection against the defense's pressure;
     - offensive passing against defensive passing.
   - **Then trees.**
   - **Assumes** the parts' outputs are walk-forward histories (rule e).
   - **Cost:** a session or two. P2 says interactions have usually tied, so the lasso without them is the simple side.
3. **Exploratory: a state-space model (the navigator, made literal).**
   - **Each unit rating is a hidden level that drifts.**
   - **Each game is a reading of it, with its own noise.** That noise is measured from the game itself (H169, H171), from game-replay's replayed games or from the play order shuffled.
   - **Known changes enter as course changes** (H170). Before any game is played, they move the level at once.
   - **It gives all three horizons from one model:**
     - next game is the level;
     - the rest of the season is the level carried forward with its drift;
     - next season is the level after an offseason pull.
   - **Assumes** normal noise and a smooth drift.
   - **Cost:** a session. A Kalman filter is standard in tracking, rare in football ratings.

## Methods, What we expect, the noise ceiling, the success tests

*What we expect, the noise ceiling and the pass rules follow once the CEO has picked the methods.*
