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

## CEO hunches

*To come: the CEO's words, recorded as said, each with a confidence. Claude's odds go beside each before any test.*

## Still to decide (taste calls, the CEO's instinct first)

- **What it predicts:** next game's margin, the rest of the season, next season (win totals), or more than one.
- **One number or several:** one rating a team, or an offense and a defense rating (or the units' parts) that add up.
- **What it's measured against:** Elo alone, Elo and efficiency together, or the market's closing spread.

## Methods, What we expect, the noise ceiling, the success tests

*After the hunches.*
