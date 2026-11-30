# D-line play: how well a defense's front rushes the passer and stops the run

> **Status:** kickoff, 2026-11-30 (the CEO: "Let's build the counter part to the o line expert, the d-line play expert."). The usual way and two analogies are below, with what PCF already has. Next: the CEO's hunches, with odds and sizes, before any recommendation.

## Why now

- **It's line-play's other half.**
  - Line-play rates the offense's line: pressure allowed over expected, and yards before contact. Its build runs tonight.
  - To isolate the line, it took out the defense's side with a crude stand-in: the defense's season mean over expected, with the game left out.
  - A real rating of the defensive front replaces that stand-in. The two experts then meet in every game: the line against the front.
- **The front is rated only player by player.** Skill-over-expected found that pass rushers' pressures are the player's skill (F9: defensive linemen repeat 0.63 season to season, outside linebackers 0.72; movers keep 81% and 97%). Nothing yet rates the unit, or the run defense at all.
- **Experts above it need it:**
  - qb-talent already leans on the opponent (it pools a QB with the opponent's allowed rate);
  - team-strength combines the team experts;
  - game-script, the rushing board and the market's sack props all read the matchup.

## The usual way

- **Pass rush:**
  - **The team's pressure rate and sack rate,** adjusted for the situation and the opponent. Football Outsiders' adjusted sack rate is sacks per pass play, adjusted for down, distance and opponent.
  - **Win rates:** ESPN's pass-rush win rate, from tracking data, counts a rusher beating his block within 2.5 seconds.
  - **PFF's hand grades** per player, and pressures per pass-rush snap.
  - **Pressure with four rushers or fewer** is read as the front's own quality, since a blitz buys pressure with numbers.
- **Run defense:**
  - **Adjusted line yards** credit the line with the first yards of a run: losses count 120%, 0-4 yards 100%, 5-10 yards 50%, and nothing past that.
  - **Also:** stuff rate (runs stopped at or behind the line), power success, yards before contact allowed, and ESPN's run-stop win rate.
- **The player level:** PFF grades, pressures per rush, double-team rates for interior linemen, and run stops.
- **Professionals rate the front as a unit for team strength,** and the players apart for fantasy IDP and contracts.

## Two analogies

- **Strong-link and weak-link sports** (from *The Numbers Game*, Anderson and Sally).
  - Basketball is a strong-link game: the best player decides it. Soccer is weak-link: a team is as good as its worst player, because the mistake concedes.
  - **For us:** line-play found the offensive line adds up as its average, neither weakest nor strongest link. A pass rush may be strong-link: the first rusher to win makes the pressure, so the front could be its best man, or the max of its rushers. Run defense may be weak-link: a run finds the one gap a defender loses.
  - **The open questions:** which way does each half lean? Is the front's pressure its best rusher, its average, or something between?
- **Gravity** (basketball's word for a shooter who pulls two defenders).
  - A great shooter makes his teammates better without touching the ball, because the defense has to send help.
  - **For us:** an elite rusher draws double teams and chips. Do his line-mates' pressure rates rise when he's on the field, and fall when he's out?
  - **The open question:** is part of a star's value in his teammates' numbers? Vacated-opportunity's pair-specific extra (F100) is the offensive cousin.

## What we already have

**Data** (`docs/DATA_SOURCES.md` for the known-at rules):
- **Participation (2016-2024; known after the season only, rule m):**
  - the pressure flag on each dropback (empty on sacks before 2023, F34);
  - pass rushers, defenders in the box, the defense's personnel and coverage;
  - every defender on the field.
- **FTN charting (2022 on; 14 days after a game):** blitzers, pass rushers, and sacks that are the QB's fault.
- **PFR's weekly defense, per player (the Tuesday after the next week):** hurries, QB hits, sacks, pressures and times blitzed.
- **Play-by-play (at once):** sacks, QB hits, tackles for loss, run yards and the run's direction and gap.

**Experts and findings:**
- **skill-over-expected:** the trait table for DL, OLB and ILB, with shrink constants (F110).
  - Pass rushers' pressures are the player's (F9).
  - An outside linebacker's role, rusher or dropper, travels; within rushers, his pressure rate is mostly his new team's (F18, F49).
  - A defensive lineman's pressures forecast next season's sacks beyond his past sacks (F112).
  - An inside linebacker's pressures are his team's (F119).
- **roles-archetypes:** the defensive role table: rush per pass, tackles per snap, tackle depth.
- **line-play** (exploration; its build runs tonight):
  - the offensive line's pressure over expected is a team trait (0.38 season to season), and its previous 8 games take 86% of a game's room;
  - run blocking is a separate trait (0.44; r −0.03 with pressure);
  - linemen are their line;
  - the line adds up as its average.
- **qb-talent and context:**
  - what happens after a pressure is the QB's (F33, F40);
  - before the snap, a pressure is hard to call (F25: 4.2% of its squared error);
  - coverage helps the throw, not the rush (F26).
- **schemes-v2:** the defense's tendencies (how often it blitzes, how many it rushes).

**Rule m, as for line-play:** participation's pressure flag is known after the season only. An in-season rating would use sacks, QB hits and PFR's weekly pressures, with the participation rating as a prior from completed seasons.

## The CEO's hunches

*(to come, word for word, each with its odds and a size)*

Some prompts, if they help (no view from Claude yet):
- **The pass rush:** is a front's pressure its best rusher, its average, or does a star lift the others (gravity)?
- **Run defense:** is it the weakest gap? Is it the same trait as the pass rush, or a second one, as on offense?
- **Blitz or talent:** how much of a front's pressure is the four-man rush, and how much is the scheme sending more?
- **Edge or interior:** who owns the pressure, and who owns the sack?
- **Continuity:** does a front that has played together rush better? (On offense, lines with more games together allowed less pressure, between lines and not within one.)
- **What it should feed:** the QB's forecast, sack props, game script, team strength, the rushing board, or line-play's matchup?
- **Anything the usual way gets wrong,** from watching football.
