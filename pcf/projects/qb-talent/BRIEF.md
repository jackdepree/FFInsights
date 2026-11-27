# QB talent: how good a quarterback really is

> **Status:** kickoff, 2026-11-27 (the CEO: "Let's start the qb-talent expert"). The usual way and two analogies are below, with what PCF already knows. No recommendation yet: the CEO's hunches come next, word for word, before any research or test.

## Why now

- **It's the last missing piece of the passing game.** Context-live (the play's expectation), stabilization (how much to trust a sample) and skill-over-expected (the trait table) are all done. qb-talent depends only on them.
- **The QB is the one player whose value shows up everywhere.** VOE found a QB's plus-minus repeats (0.40) when nobody else's does. A starting QB change is the one roster change that moves a team's forecast for weeks (F5), and the market prices it (F7, F50).
- **The pieces exist, scattered.** PCF has measured eight or nine QB traits across four projects, one at a time. Nothing yet puts them together into one forecast of how good he is, with a range.

## The usual way

- **Analytics sites rate a QB per dropback, after taking out the situation.**
  - EPA per dropback, often blended with completion over expected (CPOE) as "EPA + CPOE".
  - ESPN's QBR goes further: it splits each play's credit between the QB, his receivers and his line, and discounts garbage time.
  - PFF grades every throw by hand (accuracy, decision, difficulty), so a dropped pass or a lucky interception doesn't count against or for him.
- **Small samples are pulled toward an average** (a prior), more for stats that settle slowly. Sack rate and depth settle in a few hundred dropbacks; interceptions and touchdowns barely settle in a season.
- **The market values a QB in points:** how much the spread moves when the starter is out, usually 3 to 7 points for a good starter against his backup.
- **Fantasy projections use a QB's volume times his efficiency** (attempts × yards an attempt, touchdown rate), plus his rushing.

## Two analogies

- **Baseball pitching: ERA against FIP.** A pitcher's runs allowed (ERA) mix his skill with his fielders and luck. FIP keeps only what he controls (strikeouts, walks, home runs) and ignores balls in play, because those barely repeat. Each stat also settles at its own sample: strikeouts in about 70 batters, balls in play almost never.
  - **For QBs:** which parts of a dropback are his (sacks, depth, accuracy, scrambles), which are his teammates' (drops, yards after the catch, the pressure itself), and which are luck (interceptions off tips, fumbles)?
  - **The lesson:** a talent rating built only from the parts that repeat can forecast better than the full results, even though it ignores real outcomes.
- **Chess engines: accuracy, not results.** An engine rates each move by how much it gives up against the best move (centipawn loss), whatever the game's result. A player who blunders and wins still gets a low accuracy score.
  - **For QBs:** judge the throw, not the catch. A well-placed ball that's dropped is a good play; an interception off a receiver's hands is a bad result, not a bad decision.
  - **The limit:** without tracking data, we don't see the other options he had, so "the best move" is only partly visible (FTN's on-target and catchable flags, from 2022, are the nearest).

## What we already have

**Findings** (`FINDINGS.md`):
- **What's his:**
  - Sacks per dropback, and what happens after a pressure (F20, F33, F40). On the new pressure provider (2023 on), the sack trait sits in the pressure part instead, so use his whole sack rate (F45).
  - Throw depth (F21).
  - A QB's plus-minus in VOE repeats 0.40 (voe), and a starter's absence costs about 0.049 EPA a play (F48).
  - Thrown touchdowns over expected: weak, but his (F65).
- **Partly his, partly the team's:** completion over expected (repeats 0.41, movers keep 35%, F13), EPA per dropback (0.46), and time to throw (F21). His pressure rate is mostly his offense's (F119).
- **What doesn't help:**
  - CPOE doesn't forecast completion rate beyond the plain rate (F16).
  - There is no clutch trait (F3).
  - Last season's over-expected rates don't help the yards forecast (F43), except his raw sack rate on passing yards (+0.66%, F116).
- **QB changes:** after an in-season starter change, teams do worse than forecast for 4 games (F5), and the spread and total already price it (F7, F50).
- **Aging:** star QBs keep their jobs and their efficiency longer than their level says (aging's exploration).
- **Method:** pull each rate toward the position by its own constant (F110, `pcf.validation.stabilize`).

**Data:**
- **Play-by-play** (1999 on): EPA, CPOE, air yards, scrambles, sacks, interceptions, QB hits, the expected pass rate.
- **Next Gen Stats** (2016 on, weekly): time to throw, aggressiveness (tight-window throws), CPOE, air yards against the sticks.
- **PFR advanced stats** (2018 on, weekly): bad throws, on-target throws, drops, pressures.
- **FTN charting** (2022 on, play by play): on-target and catchable throws, play action, blitzes, throwaways.
- **Participation** (2016 on): pressure flags. Their provider changed in 2023 (F45).

**The ideas that fit** (`NIGHT_BATCHES.md` has their homes):
- **I51** (N1): a probable starting QB, not a yes-or-no one.
- **I54, I68, I85** (N4): forecasts miss after a QB change (the offense's rating lags; a new starter's first games run high; the margin's range).
- **I99** (N8): measure each player on the outcome nearest his job (the QB on the after-pressure part).
- **I120** (N3): a QB's season of thrown touchdowns as a mixture.
- **I158** (aging's build): stars keep their jobs beyond their play.

## What it would deliver (a sketch, for the CEO to change)

For every QB, before each game, known at kickoff:
- **his true-talent rates, each with a range:** efficiency (EPA per dropback over expected), accuracy, sack avoidance, turnover avoidance, depth and aggressiveness, and scrambling;
- **his value in points:** how much better or worse his team is with him than with an average or replacement QB, the number the market moves when he's out;
- **how sure we are:** a rookie or a backup with 80 dropbacks gets a wide range; a 10-year starter a narrow one.

It would update between games (in season) and feed:
- team-efficiency and Elo (a team's rating that knows who's playing QB);
- player projections and the yardstick's passing board;
- betting, where a backup starts.

## The CEO's direction and hunches (word for word, before any test)

*Waiting for the CEO.*
