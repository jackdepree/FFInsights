# D-line play: how well a defense's front rushes the passer and stops the run

> **Status:** kickoff, 2026-11-30 (the CEO: "Let's build the counter part to the o line expert, the d-line play expert."). The usual way and two analogies are below, with what PCF already has. The CEO gave nine hunches the same day (H149-H157, below), with odds; sizes and three readings are asked.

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

## The CEO's hunches (2026-11-30, word for word)

> I am 70% confident that the dline's overall pressure rate is based on its top two players rather than its top player. This is because the offensive line can double block the best player. I am 60% confident that the rushing performance is based on the weakest link. I am 70% confident that pressure rate on plays that are not a blitz (5 or more rushers) are more consistent than pressure rate on blitz plays. I am 30% confident that there are interaction effects on blitzing plays. What I mean is that when accounting for the weakest link, the strongest link, and the role of the 5th blitzer predict sack rate and future pressure rate better than just pressure rate. I am 40% confident that sacks are just as dependent upon the opposing qb and offensive line than just the defensive line. I am 40% confident that pressure to sack ratio is not consistent past the 0.20 threshold. I am 30% confident that we can exclude sacks and pressures that occur below the 10th percentile of time to throw because those plays are blown coverages by the offensive line. This will increase consistency of pressure rate if we count those plays as non-pressures. Along the same lines, I am 60% confident that if we bin pressure rate by time to throw then those features are more consistent and predictively powerful than plain pressure rate. I am 40% confident that we can bin sack rate by time to throw bins.

Numbered H149-H157 in `HUNCHES.md`. Line-play's branch holds H137-H140 and player-opportunity's holds H142-H148, and neither is merged yet. Claude's odds are each for the claim as worded; the full rows hold the side bets.

| # | The claim | The CEO | Claude | Claude's size (middle, 80% range) |
|---|---|---|---|---|
| H149 | Pressure is the top two rushers, not the top one (the line doubles the best) | 70% | 60% | Next season's team pressure rate: +4 points of variance explained (−2 to +10). Side, gravity (the second rusher does better when the star plays): 45% |
| H150 | Run defense is the weakest link | 60% | 25% | −2 points against the front's average (−8 to +4) |
| H151 | Non-blitz pressure (under 5 rushers) is more consistent than blitz pressure | 70% | 80% | Season-to-season r higher by 0.15 (+0.03 to +0.30). On equal samples: 50% |
| H152 | On blitzes, the weakest link, the strongest link and the fifth rusher's role interact, and beat pressure rate on sack rate and future pressure | 30% | 15% | +0.5% of next season's pressure-rate error (−1% to +2%) |
| H153 | A sack is as much the opposing QB's and line's as the front's | 40% | 75% | The offense's share of explained variance: 60% (45% to 75%) |
| H154 | Sacks per pressure don't repeat past 0.20 | 40% | 70% | Fronts over 0.20 keep a quarter of their excess (none to 55%) |
| H155 | Pressures faster than the 10th percentile of time to throw are the line's blown assignments; dropping them makes pressure rate more consistent | 30% | 20% | Season-to-season r: −0.02 (−0.06 to +0.03) |
| H156 | Pressure rate binned by time to throw is more consistent and more predictive | 60% | 35% | +1.5% of next season's pressure-rate error (−2% to +5%). More consistent alone: 45% |
| H157 | Sack rate can be binned by time to throw | 40% | 15% | Stand-in (sacks against the long dropbacks): 35%; r up 0.05 (−0.05 to +0.15) |

### Claude's reading: assumptions, limits, and what the data allows

**The data, checked 2026-11-30 (dropbacks, 2016-2024):**
- **Time to throw** (participation) is on about 95% of dropbacks that aren't sacks. It's **blank on sacks**: on every sack before 2023, and on 97-98% of them in 2023-24.
  - Its median is 2.55 seconds; the 10th percentile is 1.67 and the 90th is 3.91.
  - It's known after the season only (rule m), so every time-to-throw rating is retrospective: a prior from completed seasons.
- **The number of rushers** (participation) is on 96-99% of dropbacks from 2016, sacks included, so a blitz (5 or more) can be told on every season. FTN's count of blitzers starts in 2022.
- **The pressure flag** is on every dropback that isn't a sack; on sacks it's blank before 2023 (F34), and a sack counts as a pressure.
- **Each player's pressures** come from PFR's weekly defense from 2018 (pressures, hurries, QB hits, sacks, times blitzed).
  - What isn't there: who rushed on a play, each player's pass-rush snaps (his defensive snaps stand in), and double teams.
  - So "top two" and "weakest link" are built from the players' earlier rates. Who rushed on a play isn't recorded.

**By hunch:**
- **H149:** fair and testable from 2018. The claim is about the forecast; the reason given (the double team) is gravity, tested as a side bet.
- **H150:** the hard part is a player's run-defense skill. Free data has tackles, missed tackles, tackle depth and run stops, but not who held his gap. Line-play found the offensive line adds up as its average, which is why Claude's odds are low.
- **H151:** a blitz is the smaller share of dropbacks, so non-blitz pressure would look more consistent from sample size alone. The fair test also cuts both to the same number of dropbacks; both are reported.
- **H152:** the fifth rusher isn't named. His role comes from who was on the field (an inside linebacker or a defensive back with a high rush rate in roles-archetypes).
- **H153:** this is read as the offense, QB and line together, carrying at least as much of a game's sack rate as the defense. It's a split of the variance between the two sides (a crossed random-effects model).
- **H154:** this is read as sacks per pressure, per team-season. To be confirmed.
- **H155 and H157:** a sack has no time to throw, so fast sacks can't be dropped, and sack rate can't be binned directly. H155 is tested on the fast pressures on throws only. H157 needs a stand-in or a rewording (the CEO's call).
- **H156:** time to throw is partly caused by the pressure (a pressured QB throws early, or holds and scrambles), and the QB's style sets much of it. The bins are also a form of pressure over expected, which is what line-play rates.

**Open for the CEO:** a size for each hunch; the readings of H153 and H154; and what to do with H157.
