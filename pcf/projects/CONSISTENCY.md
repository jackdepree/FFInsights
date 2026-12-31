# Consistency register: which measures are signal, which are noise

> Every measure we build gets two tests (CLAUDE.md, "Two tests for every new measure"): does it help its project's target, and is it consistent? This page keeps the second answer, so a measure that's real but useless to one project isn't lost, and noise isn't built on. Started 2026-11-07 at the CEO's request.

**How to read it:**
- **Week r:** each team-season's average in odd weeks against even weeks, correlated across team-seasons. 1 means it's entirely about the team; 0 means it's luck, or the same for everyone. The margin itself is 0.51.
- **Season r:** a team's season average against its next season's.
- **Verdict:**
  - **trait:** repeats within and across seasons; something a team *is*.
  - **state:** repeats within a season but not across; something a team is *in* for a while, like an injured quarterback.
  - **noise:** doesn't repeat week to week.
  - Each r has a 90% interval; a verdict is given only when its interval clears zero ([`pcf.validation.consistency`](../src/pcf/validation/consistency.py)).
- **Helps its target:** the project's first test, with the size. "Not tested" means it was only measured.
- **Per team per regular-season game,** net of nothing unless the name says so (a team's own value, or the value it allowed).

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Same-team share | elo (H1) | Share of a team's usual snaps available this week | 0.83 (0.81–) | 0.40 | trait | Yes: −0.02 points on next margin, more with the QB (F15) | Some teams are reliably healthier from season to season, not just this season. Worth asking why (age, medical staff, depth) |
| Usual QB missing | elo (H1) | Starter out or off the roster | 0.66 (0.61–) | 0.03 | state | Yes: −0.04 points (F14) | Injuries last for weeks but don't carry over to next season, as expected |
| Points scored | elo | | 0.55 (0.50–) | 0.44 | trait | In the rating (F4) | Offense repeats more than defense |
| Pass EPA, offense | elo (H7) | Expected points per pass play | 0.53 (0.49–) | 0.45 | trait | No, on top of the points rating (F18) | The most consistent efficiency measure. Use it where points aren't the target: game script, play mix, fantasy |
| Margin | elo | | 0.51 (0.46–) | 0.41 | trait | The rating's input | The reference |
| Average win probability | elo (H3) | Mean home-team win probability across a game's plays | 0.41 (0.36–) | 0.39 | trait | Barely: −0.02 at best as a blend (F11) | Less consistent than the margin it summarises |
| Rush EPA, offense | elo (H7) | Expected points per run | 0.40 (0.35–) | 0.34 | trait | No (F18) | |
| Points allowed | elo | | 0.36 (0.31–) | 0.31 | trait | In the rating (F4) | |
| Rush EPA allowed | elo (H7) | | 0.31 (0.25–) | 0.27 | trait | No (F18) | Run defense repeats more than pass defense |
| **Finishing** | elo (H3) | Result (win 1, tie 0.5, loss 0) minus average win probability: high when a team wins games it "shouldn't have" | 0.28 (0.22–) | 0.22 | **trait** | No on margins: +0.00 in rung 3 (F23). Win chances not tested | **The CEO's late-underdog-win idea, measured directly: it repeats.** Some teams reliably finish better or worse than their game control says, and it carries into next season. A candidate for H5/H6 (game-state strength) and win forecasts |
| Pass EPA allowed | elo (H7) | | 0.25 (0.20–) | 0.28 | trait | No (F18) | |
| Kicking luck, own | elo (H4) | Field goals and extra points against the league's make rate at that distance | 0.24 (0.18–) | 0.30 | trait | Removing it: +0.00 (F8) | Kickers differ: it's skill, not luck |
| Return TDs allowed | elo (H4) | Defensive and special-teams TDs given up | 0.17 (0.12–) | 0.17 | trait | Removing it: +0.02 (F8) | Ball security and coverage units are partly a team trait |
| Kicking luck, opponent | elo (H4) | The other team's kicking against the league's rate | 0.16 (0.11–) | 0.28 | trait | Not tested | Probably the home stadium (domes, wind, altitude), not the opponents. A candidate for the environment expert |
| Long TDs scored | elo (H4) | Offensive TDs of 40+ yards (expected points) | 0.15 (0.09–) | 0.13 | trait | Removing it: +0.01 (F8) | Weak |
| Interceptions caught | elo (H4) | Expected points gained by the defense on interceptions | 0.12 (0.06–) | 0.11 | trait | Not tested on its own | Weak |
| Interceptions thrown | elo (H4) | | 0.11 (0.05–) | 0.17 | trait | Removing both: +0.09 (F8) | Weak within a season, a bit stronger across (quarterbacks persist) |
| Return TDs scored | elo (H4) | | 0.07 (0.01–) | 0.21 | trait, barely | Removing it: +0.02 (F8) | Hardly repeats within a season, but does across: return units and opportunistic defenses persist |
| Long TDs allowed | elo (H4) | | 0.03 (−0.03–) | 0.09 | noise | — | Big plays given up are luck |
| Fumble-recovery luck | elo (H4) | Who recovers a fumble, against the average fumble | −0.05 (−0.11–) | 0.05 | noise | Removing it: +0.02 (F8) | Pure luck, as the CEO said. It still didn't help the rating, because over a dozen games it averages out |
| Shotgun over expected | schemes-v2 | Neutral shotgun rate against the league's for that season, down and distance | 0.92 (0.91–) | 0.62 | trait | Beyond strength, +0.008 EPA a play per sd (schemes-v2#F6) | The head coach's: carries to a new team (r 0.67, 27 moves) |
| No-huddle over expected | schemes-v2 | Same, for no-huddle | 0.88 (0.87–) | 0.52 | trait | No (F6) | The head coach's (0.78 with the coach's old team) |
| Personnel 11 / heavy | schemes-v2 | Share of neutral snaps in 1 RB 1 TE / RB + TE ≥ 3 (2016+, after the season) | 0.90 / 0.91 | 0.50 / 0.48 | trait | No (F6) | The head coach's |
| Tempo | schemes-v2 | Game seconds from an in-bounds run to the next snap | 0.77 (0.74–) | 0.53 | trait | No (F6) | Mostly the coach's |
| Pass rate over expected | schemes-v2 | Neutral pass rate less `xpass` | 0.63 (0.59–) | 0.40 | trait | Barely: +0.005 beyond strength (F6) | Needs both the coach and the QB to repeat |
| QB scramble rate | schemes-v2 | Scrambles per neutral dropback | 0.62 (0.58–) | 0.46 | trait | No (F6) | The QB's (0.16 with a new QB, 0.54 with a new coach) |
| Outside-run share | schemes-v2 | Runs charted to the end gap | 0.59 (0.55–) | 0.59 | trait | No (F6) | Stays with the team whatever changes: possibly stadium-crew charting |
| Middle / deep / aDOT | schemes-v2 | Pass location and depth | 0.41 / 0.27 / 0.34 | 0.39 / 0.23 / 0.30 | trait | No (F6) | aDOT follows neither the coach nor the old team: likely the QB |
| 4th-and-short go rate | schemes-v2 | Went for it on 4th and ≤2 between the 30s, per game | 0.01 (−0.06–) | 0.06 | noise | — | Too few plays a game; may be a coach trait over a season. Looked like a trait (0.31) before taking out the league trend |
| Man / two-high / blitz / box | schemes-v2 | Defensive choices (participation; man and shells 2018+, after the season) | 0.73 / 0.71 / 0.64 / 0.72 | 0.49 / 0.48 / 0.45 / 0.48 | trait | No alone (F6); pairs with offense only as a whisper (F7) | Man and two-high follow the head coach |
| Pass rate / aDOT faced, pressure | schemes-v2 | What offenses do against a defense | 0.24 / 0.17 / 0.10 | 0.24 / 0.24 / 0.24 | trait | Pass rate faced −0.006 beyond strength (F6) | Defenses mostly react; their choices repeat far more than what they allow |
| QB man-less-zone EPA split | schemes-v2 (I22) | A QB's EPA per dropback against man less against zone (2018–2024, after the season) | −0.07 (odd against even weeks, per QB-season) | 0.04 | noise | No (schemes-v2#F15) | A QB isn't a man beater or a zone beater in EPA terms; per QB, not per team |
| Use over expected, per option (anti-traits) | schemes-v2 (H15) | A regime's use of an option (pass, shotgun, no-huddle, heavy personnel, man, two-high, blitz, 8+ box) against the league's usual choice for the play's situation, look and opponent | 0.42–0.80 (odd against even games in a regime) | shotgun +0.57 with a new QB, +0.16 with a new coach | signal (deep throws noise: 0.05) | Yes, in part: avoidance predicts being worse at the option (schemes-v2#F17) | Low use is the anti-trait |
| Option gap (comparative advantage) | schemes-v2 (H15) | A team's EPA per play beyond the league when using an option, less when not (defenses: EPA prevented) | −0.10 to +0.12 (odd against even games in a regime) | passing +0.33 (+0.23 with a new QB, +0.31 with a new coach); others −0.24 to +0.15 | passing signal; the rest noise | — (it's (a)'s outcome) | Too noisy alone; read it through avoidance |
| Gain per game, offense (pass, shotgun) | schemes-v2 (anti-traits) | `team_game.tendencies`: EPA per play with the option less without in a game, neutral situations; shotgun within passes and within runs (decision 0024) | pass 0.11 (0.05–0.18); shotgun 0.02 (−0.05–) | pass 0.25; shotgun 0.04 | pass trait (faint); shotgun noise | It's the target. Use predicts it on held-out seasons (schemes-v2#R6) | Single games are mostly noise (a spread of 0.57 and 0.70 EPA a play) |
| Use over expected per game, defense (man, two-high, blitz) | schemes-v2 (anti-traits) | `team_game.charted`: the share with the option less the league's usual choice that season for the down, distance, formation and personnel (after the season) | 0.76 / 0.72 / 0.67 | 0.50 / 0.48 / 0.47 | trait | No: last season's use doesn't predict the gain (schemes-v2#R6) | The defensive anti-trait is real as a style, not as a limit |
| Gain per game, defense (man, two-high, blitz) | schemes-v2 (anti-traits) | `team_game.charted`: EPA prevented with the option less without | 0.13 (0.02–) / −0.05 / −0.04 | 0.03 / 0.04 / −0.02 | man state; two-high and blitz noise | — (it's the target) | Too noisy to forecast from a season's charting |
| Offense personnel and formation over expected (11 / 12 / 21 / heavy / pistol) | schemes-v2 (`team_season`) | Share of neutral snaps against the league's that season for the down and distance (participation, after the season; backs include fullbacks) | 0.90 / 0.84 / 0.95 / 0.91 / 0.94 | 0.56 / 0.38 / 0.68 / 0.51 / 0.71 | trait | Not tested (a measured table, decision 0026) | 21 personnel and the pistol are the most lasting choices PCF has measured |
| Time to throw over expected | schemes-v2 (`team_season`) | Seconds from snap to throw on neutral dropbacks, against the league's for the down and distance | 0.56 (0.49–) | 0.44 | trait | Not tested | Likely the QB's (the quickest: 2020–21 Steelers, 2023 Dolphins) |
| What an offense faced (box / man / two-high / blitz over expected) | schemes-v2 (`team_season`) | Defenses' choices against this offense, beyond what they usually do against the look | 0.44 / 0.18 / 0.36 / 0.24 | 0.37 / 0.33 / 0.33 / 0.36 | trait | Not tested | How defenses respect an offense; repeats less within a season than defenses' own choices, as much across seasons |
| Defense choices per season (box / man / two-high / blitz / rushers / nickel / dime over expected) | schemes-v2 (`team_season`) | Against the league's usual choice for the down, distance, shotgun and personnel group (man and shells 2018+) | 0.73 / 0.75 / 0.69 / 0.67 / 0.67 / 0.87 / 0.93 | 0.49 / 0.50 / 0.50 / 0.48 / 0.44 / 0.49 / 0.54 | trait | Not tested | Matches the per-game `charted` rows (man 0.76, two-high 0.72, blitz 0.67). Nickel and dime are the defense's most lasting choices |
| Defense's 5+ defensive back rate against two-tight-end sets (12 personnel), less the league's | context-live (N24 group 2, I908) | Share of 12-personnel snaps answered with five or more defensive backs, 2016-2024 (participation, after the season) | not measured | 0.55 (256 pairs; no interval saved) | repeats across seasons; weeks not tested | No: a tight end's next-game share -0.13%, yards -0.10% (F896) | A real habit of the defense that doesn't move the tight end's work |
| Matchup residual (offense against a defense, beyond both units' strength) | schemes-v2 (scheme against scheme, F20) | An offense's EPA per play in a game less what both units' season strength expects; its repeat in the same pair's rematch, less what each unit carries into other games | rematch r +0.088, of which the pairing's own part is +0.1% of the residual (90% −4.2% to +4.6%; corrected at the CEO's spot-check, first misread as 9%) | — | noise (no pairing part beyond each unit's form) | Not as a raw first-meeting residual: r +0.008 against the close (912 games) | The repeat is each unit's form, not the pairing. Measured with `explore/spot_f20b.py`, not `pcf.validation.consistency` (it's a pair, not a team) |
| Learned matchup types (hidden offense and defense numbers, k 2) | schemes-v2 (F24, F26, F27) | Two hidden numbers per unit, learned within a season from results, whose product is the matchup part | — | not carried: last season's types predict nothing in weeks 2–5 (r +0.012, 25% by chance), and pulling this season's toward them removes the signal (F27) | noise across seasons (within-season only) | No: r +0.031 against what strength misses from week 6 (F26), but neutral in Elo's margin forecast and fails signal there (F28) | A pair measure, judged by carrying the types forward, not with `pcf.validation.consistency` |
| Pace over expected, clock-aware | pace (H22) | Seconds between snaps, every snap, against an expected pace that knows win chance, expected points and when the clock stopped (Claude's addition) | 0.85 (0.83–) | 0.54 | trait | Next plays: +0.007 R² beyond the line and plays so far (F5) | The steadiest pace measure; one game to the next 0.46 |
| Pace over expected, win chance and expected points | pace (H22) | The same, with the CEO's two inputs only | 0.62 (0.58–) | 0.50 | trait | +0.005 (F5) | Partly pass rate: incompletions stop the clock (r −0.28, F4) |
| Neutral seconds per snap | pace (usual way) | Seconds between snaps in neutral situations | 0.66 (0.63–) | 0.49 | trait | +0.004 (F5) | Also partly pass rate (−0.23) |
| No-huddle rate, every snap | pace | Share of snaps in no-huddle | 0.89 (0.88–) | 0.56 | trait | +0.003 (F5) | Neutral only: 0.89 and 0.54 |
| PROE, every play | pace (H19, H22) | Pass minus `xpass` on every play with one | 0.77 (0.74–) | 0.46 | trait | Next PROE (F3) | Steadier than the neutral version (0.64, 0.40; F6) |
| Pass success, opponent-adjusted | pace (H21) | EPA per dropback less the opponents' season-to-date average allowed (success rate: 0.51, 0.43) | 0.50 (0.45–) | 0.42 | trait | +0.3–0.5 pts of next PROE per sd (F3) | |
| Plays per game | pace | A team's scrimmage snaps | 0.35 (0.29–) | 0.38 | trait | (the target) | One game to the next 0.07: mostly what happened in the game |
| Dropbacks / runs per game | pace | Passes (with sacks and scrambles) and runs | 0.56 / 0.51 | 0.41 / 0.41 | trait | (targets) | Pass rate: 0.58, 0.42 |
| A back's WAR value with his catches | war (version 7) | Forward value a play, backs with 200+ plays both seasons | not computed (a season value) | 0.24 (rate a play 0.28; no range) | not given | Not shown to forecast better (F1520) | Version 6, runs only: 0.24 (rate 0.26) |

| Pace over expected, built (`team_game.pace`) | pace (R2) | Clock-aware, every snap, against PCF's expected gap fit on the 10 seasons before | 0.84 (0.82–) | 0.57 | trait | Next plays: the full-sample volume model beats the neutral one (R1) | Centred by season (B2); raw it reads 0.92 |
| PROE, built (PCF's expected pass chance) | pace (R2) | Pass minus PCF's walk-forward expected pass chance, every scrimmage play | 0.77 (0.74–) | 0.49 | trait | Next dropbacks and runs (R1, R3) | By down: 1st 0.67, 2nd 0.68, 3rd 0.59 week to week; 3rd down repeats most across seasons (0.52) |
| Drives / plays per drive per game | pace (B1) | Drives with a scrimmage play; scrimmage plays over drives | 0.30 / 0.37 | 0.34 / 0.40 | trait | Plays per drive weighs little once efficiency is in (R3) | |
| What a defense allows: plays / PROE / pace over expected | pace (B1) | The opposing offenses' values against this defense | 0.15 / 0.23 / 0.08 | 0.23 / 0.31 / 0.26 | trait (pace barely) | Plays allowed helps next plays (+0.44 per sd, R3) | Pace is the offense's choice |

**Player measures** (player-pace exploration, 2026-11-11): per **player** per regular-season game, not per team. Week r is the split-half across player-seasons, each half weighted by the plays that measure it (n_on × n_off / n_team for a plus-minus). Groups pooled as shown.

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| On-field PROE, offense | player-pace (H26) | The team's PROE on the plays he was on the field | 0.42–0.58 by group (0.38–) | 0.19–0.46; new team −0.06 to 0.13, TE 0.44 | trait | Not tested | His team's rate: it doesn't follow him to a new team (F1) |
| On-field pace over expected, offense | player-pace (H26) | The same for pace | 0.42–0.53 (0.38–) | 0.18–0.29; new team 0.02–0.12 | trait | Not tested | Under 30% of snaps: 0.27–0.32; linemen 0.10, noise (F2) |
| Leverage share | snap-leverage (H45) | His share of his side's snaps, each weighted by its leverage before the snap | 0.88 (0.875–) | 0.69 | trait | Next 3 games' snap share: +0.14% beside plain snap share (F6) | Nearly snap share itself (F3) |
| Trust gap (raw) | snap-leverage (H45, H47) | High-stakes share minus snap share | 0.61 (0.60–); part-timers 0.56 | 0.47 | trait | Playing time no (−0.08%); next contract +1.7% (F10) | **The passing-down role**, not trust: WR, CB, S plus; TE, DL, RB minus (F4) |
| Trust over expected | snap-leverage (H45) | High-stakes snaps beyond his rate in the same kind of situation (expected pass chance), share of the side's | 0.12 (0.11–); DL 0.22, LB 0.17, RB 0.14 | 0.10; DL 0.22, LB 0.15, RB 0.14; WR, TE, CB, S about 0 | trait (weak); OL, QB noise | No: playing time −0.23% (trees), contracts −0.7%; plus-minus offense at the edge (F6, F10, F11) | Leaders are rotating stars, and veterans over rookies (F5) |
| Role gap and trust over expected, from the map | snap-leverage (R9) | The same two measures from participation-live's on-field chances instead of true participation | odd-even halves 0.83 and 0.33 (truth: 0.77 and 0.25), player-seasons at 10–90% snap share | — | partly the map's prior, not the player | Playing time: adds noise (R1) | 0.53 and 0.40 alike with the truth per player-game: read as the map's guess, not his steadiness |
| PROE plus-minus, TE / WR / RB | player-pace (H28, H29) | On-field minus off-field PROE, same team-game | 0.62 / 0.42 / 0.49 (0.39–) | 0.56 / 0.41 / 0.38; moved 0.54 / 0.31 / 0.23 | trait | **Yes:** next season's, 15% better than the group (player-pace#R1) | A role tell; within personnel groupings TE 0.46, WR 0.29 hold, RB 0.30 doesn't follow him (F3, F4) |
| PROE plus-minus, QB / OL | player-pace (H28, H29) | The same | 0.13 (0.06–) / 0.09 (0.05–) | 0.08 / 0.06 | trait, weak | QB no (+0.7%, tie); OL not reported | Starters rarely sit, so few plays measure it |
| Pace plus-minus, offense | player-pace (H28, H29) | On-field minus off-field pace over expected | 0.06–0.20 (QB 0.20, 0.12–) | 0.02–0.08 | state (most groups) | Barely: 0.2% (player-pace#R7) | Pace stays with the team (F3) |
| With-or-without by game, QB | player-pace (H28, in season) | Team's rate in games he played half the snaps minus games he didn't | inflated (F5) | PROE 0.14 (0.03–0.25), pace 0.26 (0.15–0.36) | trait | As the QB's start history: team PROE 0.3%, 4% in expected changes; not volume (player-pace#R2, R3) | Known in season from snap counts; other groups about 0 (TE pace 0.16) |
| PROE plus-minus, defense DB / LB / DL | player-pace (H31) | The opponent's PROE on-field minus off-field | 0.15 / 0.12 / 0.09 (0.06–) | 0.12 / 0.03 / 0.02 | DB trait; LB, DL state | Barely: 0.8% (player-pace#R8) | Substitution following the offense's (F8) |
| Pace, defense (on-field and plus-minus) | player-pace (H31) | The opponent's pace with him on | 0.00–0.09 | about 0 | noise or state | Not tested | Nothing a defender carries |

Player rows measured 2026-11-11 with [`projects/player-pace/explore/h26_h28_h29_h31.py`](player-pace/explore/h26_h28_h29_h31.py) and [`personnel.py`](player-pace/explore/personnel.py), 2016–2024.

**Yards spread measures** (crude-forecaster build, 2026-11-17, H55): per **player** per regular-season game, players expected to play with 6+ such games in the season and a positive average. Spread is the game's distance from his season average of yards, in yards; relative spread divides it by that average. Measured with `pcf.validation.consistency` in [`projects/crude-forecaster/build/yardstick_run.py`](crude-forecaster/build/yardstick_run.py), 2016–2024.

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Yards spread, QB passing | crude-forecaster (H55) | \|yards − his season average\| | 0.24 (0.13–0.34) | −0.05 (−0.19 to 0.09) | state | No: −0.23% of next game's error; range score −0.19% with participation in (crude-forecaster#R11) | A QB's boom-or-bust doesn't last into next season |
| Yards spread, RB rushing | crude-forecaster (H55) | The same | 0.73 (0.70–0.76) | 0.60 (0.54–0.65) | trait | No: −0.13%; range +0.11% (not clear) with participation in | Mostly the average again: spread grows with it |
| Yards spread, receiving (WR, TE, RB) | crude-forecaster (H55) | The same | 0.72 (0.70–0.74) | 0.68 (0.65–0.70) | trait | No: −0.14%; range +0.04% (not clear) with participation in | The same |
| Relative yards spread, QB / RB / receiving | crude-forecaster (H55) | Spread over his season average | 0.70 / 0.47 / 0.32 | 0.58 / 0.72 / 0.63 | trait | Not tested apart | Partly the average again, inverted: low-average players have large relative spreads. Not a clean "boom-or-bust" measure |

**Yardstick batch measures** (crude-forecaster's yardstick batch, 2026-11-23, I48, I60, I75): per **player** per regular-season game (garbage time), per **player-season** (games played) and per **team-season** (continuity), 2016-2024, with `pcf.validation.consistency` ([`crude-forecaster/explore/yardstick_batch/consistency.txt`](crude-forecaster/explore/yardstick_batch/consistency.txt), [`I75.txt`](crude-forecaster/explore/yardstick_batch/I75.txt)). A season-level measure has one value a season, so only its season-to-season r is read.

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Garbage-time yards, QB passing / RB rushing / receiving | crude-forecaster (I48) | A player-game's yards in garbage time (the tag table's rule) | 0.16 (0.09–0.23) / 0.17 (0.14–0.21) / 0.08 (0.05–0.11) | 0.14 / 0.21 / 0.06 | trait (weak) | No: +0.29%, +0.01%, +0.03% of next game's error, none counts (FINDINGS F51) | Mostly who trails late: the team's script more than the player |
| Garbage-time share of his yards, QB / RB / receiving | crude-forecaster (I48) | The same over all his yards that game | 0.49 (0.43–0.54) / 0.22 (0.19–0.25) / 0.09 (0.06–0.12) | 0.20 / 0.18 / 0.08 | trait (weak) | Not tested apart | |
| Share of his team's games played, QB, RB, WR, TE | crude-forecaster (I60) | Games with an offensive snap over the team's regular-season games | — | 0.46 (0.44–0.49), 3,669 pairs | trait | A little: the games-played forecast adds +1.3% to receivers' rest of season, nothing for QBs and backs (F53) | The room is far bigger: the hindsight share removes 24-70% |
| New starters, offense / defense (pre-season) | crude-forecaster (I75) | Share of week-1 depth-chart starters with no NFL snap the season before | — | −0.07 (−0.16 to 0.02) / 0.12 (0.03–0.21) | offense noise; defense trait (weak) | No: −1.44% (offense, it hurts) and −0.03% of team yards over the rest of the season (F56) | Beside Elo the offense's +2.2%: an Elo repair (IDEAS I115) |
| New players' snap share, offense / defense (hindsight) | crude-forecaster (I75) | Share of the season's snaps to players with no snap the season before | — | −0.06 (−0.15 to 0.03) / 0.17 (0.08–0.26) | offense noise; defense trait (weak) | No: −0.20%, +0.14% (a ceiling) | |

**Participation measures** (participation-live exploration, 2026-11-11): substitution per **team** per game, and on-and-off rhythm per **player** per game, from the true participation 2016–2024. Team measures are each team-game's players changed per snap above the league's in the same situation and season.

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Substitution, offense: all snaps / third down / fourth quarter | participation-live (H33) | Players changed between consecutive snaps of a drive, above the league | 0.85 (0.82–) / 0.85 (0.82–) / 0.73 (0.68–) | 0.62 / 0.53 / 0.61 | trait | As team history in the reconstruction: with the player's, 1.9% better log loss than the league's habits (F7) | Follows the coach: 0.74 season to season with the same head coach, 0.23 with a new one (F3) |
| Substitution, offense: red zone / two-minute / blowout / no-huddle / after a 20+ play | participation-live (H33) | The same | 0.65 / 0.42 / 0.31 / 0.73 / 0.54 | 0.57 / 0.47 / 0.40 / 0.32 / 0.48 | trait | As above | |
| Substitution, defense: all snaps / third down / fourth quarter | participation-live (H33) | The same, the defense's 11 | 0.79 (0.75–) / 0.81 (0.77–) / 0.59 (0.53–) | 0.44 / 0.47 / 0.37 | trait | As above | Same coach 0.49, new coach 0.37 |
| Substitution, defense: red zone / two-minute / blowout / no-huddle / after a 20+ play | participation-live (H33) | The same | 0.52 / 0.21 / 0.27 / 0.12 (0.02–) / 0.38 | 0.33 / 0.26 / 0.15 / 0.22 / 0.25 | trait (no-huddle barely) | As above | |
| Stay rate beyond snap share, RB / TE / WR / DL / LB / DB | participation-live (H35) | On next snap given on now (same drive), minus his group's average at the same snap share | 0.65 / 0.45 / 0.43 / 0.56 / 0.57 / 0.54 | 0.55 / 0.31 / 0.19 / 0.34 / 0.21 / 0.21 | trait | Barely: the sequence rung (with the memory and the drive) is 3.8% / 3.3% better than history, but removing the stay and return rates costs only 0.02% / 0.02% (the CEO's spot-check, 2026-11-12): the memory already holds them (participation-live#R9) | Player-games with 5+ snaps on and 5+ off |
| Return rate beyond snap share, RB / TE / WR / DL / LB / DB | participation-live (H35) | On next snap given off now (same drive), the same way | 0.68 / 0.67 / 0.50 / 0.65 / 0.61 / 0.69 | 0.46 / 0.43 / 0.32 / 0.38 / 0.42 / 0.44 | trait | Barely, as above: it carries weight on defense and for backs, receivers and quarterbacks, but adds 0.02% on held-out seasons (participation-live#R9) | |
| Staying on after a reception, RB / TE / WR | participation-live (H35) | Still on two snaps later after a catch, minus his other snaps that game | 0.02 / 0.12 (0.06–) / 0.01 | 0.01 / 0.02 / 0.14 | noise / state / noise | Not tested | On average −4.0 / −2.4 / −6.3 points: players come off after a catch (F5) |
| Staying on after a 20+ yard play allowed, DL / LB | participation-live (H35) | The same, the defense's front | 0.17 / 0.21 | 0.16 / 0.17 | trait, weak | Not tested | +3.9 / +3.6 points: likely the offense hurrying |
| Pair habit (tandem or swap), offense / defense | participation-live (H36) | Per pair of part-time teammates in a game, the correlation of their changes between snaps | 0.83 / 0.81 (odd weeks against even) | 0.69 / 0.56 (same pair, same team) | trait | Yes: as `pn` (his pair habit with each teammate named on the snap), 0.47% / 0.12% better log loss (participation-live#R10) | 9.9% of pair-games move together strongly against 0.3% by chance. The model's misses on a pair repeat too (r 0.82 / 0.80), partly because it places players one at a time |
| A coach's role-pair habit (e.g. TE2 for WR3), offense / defense | participation-live (H37) | Per team-season and role pair (group + rank by snaps), the change correlation beyond the league's | 0.62 / 0.65 (odd weeks against even) | same coach 0.45 / 0.50; new coach 0.13 / 0.20 | trait (the coach's) | Inside `pn` (player pairs, not roles); roles not tested on their own | The league's swaps: RB1–RB2 −0.43, TE1–TE2 −0.19, TE2–WR3 −0.18; teams spread 0.11–0.14 |
| Players changed per snap, team-season, offense / defense | participation-live (H38) | Within drives | — | 0.59 / 0.47 (offense same coach 0.72, new 0.22) | trait | Not as an input; goes with the scheme (heavy sets 0.33, 11 personnel −0.38, dime 0.36, nickel −0.28) | Season-level measure on 192 team-seasons |

Participation rows measured 2026-11-11 (pair rows 2026-11-12, [`h36_38.py`](participation-live/explore/h36_38.py)) with [`projects/participation-live/explore/h33.py`](participation-live/explore/h33.py), [`h34_35.py`](participation-live/explore/h34_35.py) and [`h34b.py`](participation-live/explore/h34b.py), 2016–2024.

Built pace rows measured 2026-11-11 with [`projects/pace/build/consistency_built.py`](pace/build/consistency_built.py), each measure centred on its season's league level (pace B2).

Pace rows measured 2026-11-10 with [`projects/pace/explore/h22_h23_pace.py`](pace/explore/h22_h23_pace.py): 608 team-seasons, regular seasons 2006–2024 (2020–2024 the same shape).

Measured 2026-11-07 with [`projects/elo/explore/consistency_so_far.py`](elo/explore/consistency_so_far.py): 829 team-seasons, 1999–2024 regular season (384 from 2013 for the snap and injury measures). The vault (2025) isn't read.

`team_season` rows measured 2026-11-10 with [`projects/schemes-v2/explore/team_season_check.py`](schemes-v2/explore/team_season_check.py): per team-game, regular season 2016–2025, every measure over expected.

Anti-trait rows (gains and defensive use per game) measured 2026-11-09 with [`projects/schemes-v2/explore/anti_sign.py`](schemes-v2/explore/anti_sign.py): regular season 2006–2024 (charting 2016+; coverage 2018+).

Schemes rows measured 2026-11-08 with [`projects/schemes-v2/explore/tendencies.py`](schemes-v2/explore/tendencies.py): 9,853 team-games 2006–2024, neutral situations, every tendency against its league mean that season.

**Caveat for state-like measures:** odd and even weeks sit next to each other, so a measure that lasts for weeks (an injury) looks consistent week to week. The season r tells a trait from a state.

**Efficiency measures** (team-efficiency exploration, 2026-11-12): per **team** per regular-season game, 2006–2024, offense (what it gained) and defense (what its opponents gained against it). "Adjusted" is less the opponent's mean in its other games that season. Measured with [`projects/team-efficiency/explore/checks.py`](team-efficiency/explore/checks.py).

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| EPA per play, all plays, adjusted | team-efficiency | Every pass and run | off 0.63 (0.59–), def 0.38 (0.32–) | 0.44 / 0.29 | trait | The reference: removes 20% / 13.5% of the league average's error over the next 3 games (F2) | Raw: 0.61 / 0.33 |
| EPA per play, the usual rule's plays only | team-efficiency | Win chance 10–90%, not the last two minutes of a half | off 0.54, def 0.26 (adjusted) | 0.41 / 0.26 | trait | Worse than all plays: −4.6% / −7.1% (F1) | The garbage-time rule throws away signal |
| EPA per play, representativeness-weighted | team-efficiency (H41, H44) | Plays counted by kind (win chance, pass or run, the EPA–WPA gap's extremes), weights learned across teams | off 0.65 (0.60–), def 0.42 (0.36–) | 0.46 / 0.31 | trait | +0.3% / +0.6% over equal (F5) | The most consistent EPA measure |
| EPA per play, luck-stripped, adjusted | team-efficiency (round two, I34) | Fumble plays at the average over who recovers, interceptions 75% their EPA and 25% an incompletion's, capped at ±6 | off 0.66 (0.62–), def 0.39 (0.33–) | 0.45 / 0.30 | trait | No: ±0.0% on the main test, also through F8's combination (F14) | Slightly more consistent than plain EPA (0.63 / 0.38); kept as a trait, not as the forecast input |
| Series success rate, adjusted | team-efficiency (H40) | Share of series with a first down or a touchdown | off 0.69 (0.65–), def 0.47 (0.41–) | 0.52 / 0.42 | trait | Not for EPA (−2.4% / −4.3%); +0.8% on its own future, +1.4% beside EPA (F9) | **The most consistent team measure so far.** Steadiness at moving the chains: a feature candidate for game script, pace and drives |
| Success rate (per play), adjusted | team-efficiency | Share of plays with positive EPA | off 0.64, def 0.45 | 0.44 / 0.36 | trait | Not tested | |
| Points per drive, adjusted | team-efficiency (H43) | Touchdown 7, field goal 3 | off 0.64, def 0.37 | 0.48 / 0.38 | trait | Not for EPA (−2.5% / −3.2%) | Defense's repeats more across seasons than week to week |
| WPA per play / per series, adjusted | team-efficiency (H40, H44) | Win probability added | off 0.51, def 0.35 / 0.34 | 0.41 / 0.28 | trait | No: −4.7% / −6.7% against EPA, +0.0% beside it (F6) | Late close plays carry most of it |
| EPA per pass / per run, adjusted | team-efficiency | | off 0.57 / 0.39, def 0.26 / 0.30 | 0.45 / 0.28, 0.28 / 0.26 | trait | Not tested apart | Run defense repeats more than pass defense, as in elo (H7) |

**Context measures** (context-live build, 2026-11-17): a play's context is its walk-forward expected success (run or dropback, the shipped model) minus the league's success rate on the training seasons. Per **player** per regular-season game (weighted by participation-late's chance he was on the field; player-seasons with 200+ expected plays, 2023-2024) and per **team** per game (offense: its own plays; defense: its opponents'). In points of success rate. Measured with `pcf.experts.context_live.context.build` (`projects/context-live/build/context_backtest.txt`).

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| A player's context, `ctx_success` | context-live (H66) | The average expected success of the plays he was on, minus the league's | off 0.32 (0.28–0.36), def 0.28 (0.24–0.32) | 0.17 / 0.21 | trait | Not a forecast; spread 0.71 / 0.67 points across player-seasons, 3% / 5% of the spread in players' actual on-field success (context-live#R9) | 80% / 77% of it is the situation alone (down and distance: who plays third downs) |
| A player's situation-only context, `ctx_success_sit` | context-live | The same from the situation-only model | off 0.40 (0.36–0.44), def 0.18 (0.14–0.23) | 0.14 / 0.22 | trait | Not tested | An offensive player's role (third-down back, short-yardage) repeats more than his calls |
| A player's call-added context, `ctx_calls` | context-live | `ctx_success` minus `ctx_success_sit`: what the calls added | off 0.09 (0.05–0.14), def 0.18 (0.14–0.22) | 0.08 / 0.13 | trait, faint | Not tested | Spread 0.32 points; the calls a player sees are close to the same for everyone |
| A team's context, `ctx_success` | context-live | Its plays' average expected success, minus the league's | off 0.44 (0.25–0.59), def 0.33 (0.14–0.51) | 0.27 / 0.26 | state | Not tested | Typical size 1.4 points; only 32 season pairs (2023 to 2024), so the season r has a wide interval |
| A team's situation-only context | context-live | The same from the situation alone | off 0.41 (0.22–0.57), def 0.17 (−0.04–0.36) | 0.31 / 0.09 | off trait, def noise | Not tested | The offense's situations repeat (it sets its own down and distance); the defense's don't |
| A team's call-added context, `ctx_calls` | context-live (I65) | What its calls add to expected success beyond the situation | off 0.18 (−0.03–0.37), def 0.40 (0.22–0.56) | 0.09 / 0.27 | off noise, def state | Not tested | **A defense's calls are steadier than an offense's** (I65 failed as stated: neither repeats at 0.3 season to season). Typical size 0.6 points |

**Value measures** (voe exploration, 2026-11-19): per **player-season**, from true participation, 2016–2024. The leftover is a play's EPA less what the situation alone expects, signed for the side (a defender's is minus the offense's). Week r here is the split-half of odd against even weeks across player-seasons with 150+ plays in each half (spot plus-minus: 100+); season r needs 300+ plays in both seasons (spot: 200+). **Moved** is the season r for players who changed teams, the part that can't be the team. Measured in [`projects/voe/explore/first_look.py`](voe/explore/first_look.py) and [`checks.py`](voe/explore/checks.py).

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Raw on-field leftover | voe | His team's leftover a play while he was on | 0.35 (0.34–0.37); QB 0.51, OL 0.49, DL/LB/DB 0.22 | 0.23; **moved 0.03** | trait of the **team**, not the player | Roster sum adds −0.6% to a team's next season (none) | Everyone on a good team looks good |
| Plus-minus on the leftover (ridge, a season at a time) | voe (H69) | Each player's share of the leftover with all 22 in one regression, heavily shrunk (the shrinkage chosen on held-out plays) | 0.35 (0.33–0.36); QB 0.51, OL 0.51, DL 0.20 | 0.25; **moved 0.07 (0.03–0.12)**; OL 0.11, WR 0.12 | trait, mostly the team's | With last season's value as a prior: +6.9% on a team's next offense (QBs alone +13.9%, the rest +2.2%, interval spans 0); defense −4.7% | 0.92 alike with the raw on-field leftover: the shrinkage the data picks leaves it close to an on/off sum |
| Spot plus-minus | voe (H70) | On minus off inside the team-game, against plays where someone else of his group was on, shrunk | 0.05 (0.03–0.07); RB 0.13 | 0.07; RB 0.15, LB 0.12 | noise for most groups; RB, LB a faint trait | No on the roster-change test | QBs and linemen are almost never off while their group plays (a weight of about 20 plays a season) |
| Expected VOE (the old design, fixed) | voe | His slot's weight × his rating less the slot's average; the play's result unused | 0.92 (0.91–0.92), **by construction** (overlapping rating windows) | 0.36; moved 0.28, carried by the career part of the rating | built, not measured | Roster sum +1.1% on next offense (−1.2 to +3.1) | The slot model explains 0.0–0.2% of a held-out play |
| Realized VOE (the old design, fixed) | voe | The play's leftover less the prediction with his slot at average | 0.33 (0.31–0.35) | 0.10 | trait, faint | Not tested beyond agreement | Every player on a play gets most of its leftover |
| Own-stats rating (b) | voe (second look) | His season's own numbers (EPA a dropback, carry and target; NGS over-expected stats; PFR pressures, drops, coverage; tackles, sacks, passes defended), mapped to next season's plus-minus by a lasso per group; no team outcome in it | — | 0.42 (0.40–0.45) from separate seasons' stats; **moved 0.14 (0.08–0.20)** | trait of the **player** (steady, partly travels) | Predicts his next plain plus-minus 0.15 if he stays, 0.03 if he moves (TE 0.22, DB 0.12). In sums with plus-minus: +8.7% on a team's next offense, +4.6% (spans 0) once the new-player share is in the baseline | Marks new players below known ones, so in hindsight it partly counts who had to play (voe#F14, F16) |
| Plus-minus starting from his own stats (a) | voe (second look, I74) | Plus-minus pulled toward his own-stats forecast instead of 0 | — | (predicting next plain plus-minus) 0.30 stayed, **0.08 moved** | trait, mostly the team's, as plain plus-minus | +3.0% as a refit sum on a team's next offense (spans 0) | At the first look's shrinkage the prior barely moves values (voe#F17) |
| Share of plays by new players | voe (second look, I75) | A team-season's share of its player-plays by players who didn't play the season before (mostly rookies; movers don't count) | — | — | team-season; not tested for repeat | Alone: +4.6% on a team's next offense, +6.6% on its next defense (both span 0), in hindsight (who actually played) | A pre-season version from the depth chart is I75 |
| Absence cost by position (whole games missed by main starters) | voe (third look, I73) | A team-game's EPA over expected a play for the side, against its same season's other games, per full game a main starter missed; opponent-adjusted; all absences at once | — | (held-out seasons) the 2016–2021 averages predict 2022–2024 team-games +0.76% (0.11 to 1.43) | trait of the **position** (QB −0.049; WR, OL, DL, LB, DB −0.011 to −0.021; RB, TE unclear) | Team-games: +0.76% of within-season error (about a sixth of the room) | One game is 96% dice (voe#F19); counting partial games or midseason replacements biases it (F21) |
| In-game injury change | voe (H72) | His team's leftover a play after he left injured, less before, less its other games at the same point | (events, not seasons) | — | not a repeating measure | Not credited to him (r 0.00 with his value less his backup's) | Placebo (hurt but came back) −0.002; QBs leaving +0.03 (−0.04 to +0.11), while whole games without the main QB cost −0.070 (−0.085 to −0.053) |

**Skill measures over expected** (skill-over-expected's first look, 2026-11-20): per **player-season**, 2016-2024 (PFR's from 2018), regular season, with a volume floor in both seasons. Week r here is odd against even weeks stepped up to a season (reliability); season r the next season, with the share movers keep. Detail in `skill-over-expected/EXPLORATION.md`.

| Measure | Project | What it is | Week r | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Pressures per dropback, defensive linemen | skill-over-expected (H77) | PFR's pressures over the dropbacks he was on the field for | 0.65 | 0.63 (0.57-0.67); movers keep 81% | **trait of the player** | **Yes:** +9.4% on next season's sacks beyond past sacks; +1.2% next game | Sacks 0.40: ignore sacks as a skill |
| Pressures per dropback, outside linebackers | skill-over-expected | As above | 0.76 | 0.72 (0.65-0.77); kept 97% (mostly the role: within rushers 14%, third look) | **trait of the player** | **Yes:** +15.1% on next season's sacks; +1.4% next game | The most portable skill found in PCF |
| Pressures per dropback, inside linebackers | skill-over-expected | As above | 0.68 | 0.57; kept 36% | trait, more the role than the player | Not tested | How often a defense sends him |
| Team pressure over expected on a lineman's dropbacks | skill-over-expected | Pressure less a situation expectation and the defense's habit, on plays he blocked | 0.72 | 0.28; **kept 0%** | trait of the **line**, not the lineman | Not tested | I81 for linemen one by one |
| Completion over expected per pass, QBs | skill-over-expected | nflfastR's `cpoe` | 0.57 | 0.41 (0.30-0.51); kept 35% | trait, partly the team's | No: -1.3% on next season's completion rate beyond the rate itself | EPA per dropback repeats 0.46 |
| Catches over expected per target, WRs | skill-over-expected | Caught minus nflfastR's `cp` | 0.32 | 0.26; kept 78% | trait of the player, modest | Not tested | EPA per target 0.19 |
| Catches over expected per target, TEs | skill-over-expected | As above | 0.36 | 0.28; kept 3% (30 movers) | trait, owner unclear | Not tested | |
| Rushing yards over expected per carry, RBs | skill-over-expected | Next Gen Stats (expectation from tracking at the handoff) | 0.34 | 0.28 (0.13-0.40); kept 73% | trait of the player, partly | No: -1.3% on next season's yards per carry | Over context-live's situation-only expectation 0.11 (2023-2024) |
| Yards after contact per carry, RBs | skill-over-expected | PFR | 0.39 | 0.37; kept 78% | **trait of the runner** | Unclear: +3.2% on next season's yards per carry (-0.9 to +7.4); nothing next game | The CEO's reading of I53 |
| Yards before contact per carry, RBs | skill-over-expected | PFR | 0.49 | 0.23; kept 54% | steady within a season, less across: the **line's** that season | Not tested | |
| Catches over expected per target, RBs | skill-over-expected | As for receivers | 0.06 | -0.02 | **noise** | | |
| Plain catch rate, WRs | skill-over-expected (H79) | Catches over targets, 40+ targets | | 0.45 (0.38-0.51); kept 71% | **trait of the player** | Not tested | Repeats more than catches over expected (0.27); keeps where he gets open |
| Rush share, OLBs | skill-over-expected (H80) | Pressures over pressures plus coverage targets | | 0.86 (0.80-0.90); kept 106% | **trait of the player** (his role) | Not tested | Two groups: rushers and droppers |
| Rush share, ILBs | skill-over-expected (H80) | As above | | 0.76 (0.37-0.88); kept 27% | trait of the **scheme** | Not tested | 98% coverage-first |
| Pressures per dropback, OLB rushers only | skill-over-expected (H80) | As the OLB row, within rush share over 2/3 | | 0.34 (0.21-0.44); kept 14% (51) | trait, mostly the **team's** | Not tested | The 97% kept was the role |
| Catch rate allowed, DBs | skill-over-expected (H81) | PFR's coverage charting, 30+ targets | | 0.21 (0.14-0.27); kept 59% | trait, weak | Not tested | 0.199 before demeaning |
| Yards per target allowed, DBs | skill-over-expected (H81) | As above | | 0.15 (0.07-0.21); kept -22% | mostly noise | | |
| Passes defensed per target, DBs | skill-over-expected (H81) | Play-by-play | | 0.19 (0.13-0.24); kept 199% | trait, weak | Not tested | |
| Interceptions per target, DBs | skill-over-expected (H81) | Play-by-play | | 0.29 (0.22-0.36); kept 137% | trait of the player, weak | Not tested | |
| Throw depth against, DBs | skill-over-expected (H81) | PFR | | 0.37 (0.30-0.44); kept 64% | trait (likely his assignment) | Not tested | |
| Sacks per pressure, QBs | skill-over-expected (H82) | Participation's pressure flag | | 0.20 (0.00-0.38); kept -46% (41) | unclear | Not tested | Raw 0.61: the flag changed source in 2023 (I90) |
| Sacks per dropback, QBs | skill-over-expected (H82) | | | 0.36 (0.22-0.59); kept 149% (41) | **trait of the QB** | Not tested | A lineman's: kept 42% |
| Pressures per dropback on his dropbacks, QBs | skill-over-expected (H82) | | | 0.47 (0.35-0.56); kept 33% | trait, partly the QB's | Not tested | A lineman's: 0.28, kept 8% |
| Time to throw, QBs | skill-over-expected (I89) | Participation | | 0.61 (0.51-0.68); kept 36% | trait, more the offense's | Not tested | A lineman's: 0.38, kept -10% |
| Throw depth (air yards per attempt), QBs | skill-over-expected (I89) | | | 0.42 (0.27-0.54); kept 79% | **trait of the QB** | Not tested | Receivers keep 85% of theirs; a lineman's kept 16% |
| Broken tackles per carry, RBs | skill-over-expected (H83) | PFR, 80+ carries | | 0.22 (0.11-0.33); kept 168% (46) | **trait of the runner**, weak | Not tested | |
| Share of tackles after the line needing 2+ tacklers, RBs | skill-over-expected (H83) | Play-by-play's tackler fields | | 0.46 (0.37-0.54); kept 65% (59) | **trait of the runner** | Not tested | Raw 0.66 |
| Share of tackles at or behind the line needing 2+ tacklers, RBs | skill-over-expected (H83) | As above | | 0.21 (0.10-0.31); kept 107% | trait, weak | | |

**The build's traits** (skill-over-expected's build, 2026-11-25; decision 0051): `pcf.validation.consistency` on each player's per-game rates, player-seasons over each trait's floor, 2016-2024 (PFR's and participation's from 2018). Week r is odd against even weeks; season r next season. The share kept is movers' (`pcf.validation.owners.kept`). "Helps its target" is the champion against the position's average on next season's centred rate (RESULTS.md). Every verdict is "trait" by the module's rule, except OLB sacks. **Rerun 2026-11-26 (run 6ecfce2a, decision 0051 call 31):** off-ball OLBs (the role table's box linebacker or base defensive back) count as ILB, so the OLB rows are edge players and the ILB rows include 4-3 off-ball linebackers; the other rows are unchanged.

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Pressures per on-field dropback, DL | skill-over-expected (build) | | 0.42 (0.38-0.46) | 0.60 (0.56-0.64) | **trait of the player** (kept 82%) | **Yes:** shrunk, +41% of next season's error against the position's average; +11% to next season's sacks beyond shrunk sacks | One k per trait (178 dropbacks) |
| Pressures per on-field dropback, OLB | skill-over-expected (build) | | 0.28 (0.20-0.36) | 0.43 (0.32-0.52) | trait of the player, at the line (kept 53%, 2-108%) | **Yes, through the owner split:** +21% against the average (the shrink alone +14%, spans 0); adds nothing to next season's sacks (+4%, spans 0) | Edge players only since the regroup (was 0.71, kept 95%, +55%: the two roles). His new team's rate adds a little (decision 0051 call 34) |
| Pressures per on-field dropback, ILB | skill-over-expected (build) | | 0.47 (0.41-0.51) | 0.53 (0.47-0.59) | trait of the **team** (kept 47%, 18-85%) | **Yes:** +35% against the average (+4 to +53) | How often a defense sends him. For a mover, a harder pull, not his new team's rate (the spot-check) |
| Rush share, OLB | skill-over-expected (build) | | 0.50 (0.43-0.57) | 0.40 (0.29-0.50) | **trait of the player** (kept 106%) | Ties the average (+13%, spans 0) within edge players | Was 0.85 and +79% with off-ball OLBs in the group: the role. Ranges hold 69% |
| Rush share, ILB | skill-over-expected (build) | | 0.73 (0.69-0.75) | 0.70 (0.65-0.74) | trait of the **team** (kept 45%) | Ties the average (the raw rate, +43%, spans 0; shrinking ties raw). For movers, a harder pull gives +12%; the new team adds nothing beyond it (the spot-check) | The scheme's |
| Plain catch rate, WR | skill-over-expected (build) | | 0.34 (0.29-0.38) | 0.35 (0.28-0.41) | **trait of the player** (kept 71%) | **Yes** on next season's rate (+19% against the average); no on the yardstick (receiving yards, a tie) |  |
| Sacks per dropback, QB | skill-over-expected (build) | | 0.43 (0.36-0.50) | 0.36 (0.26-0.45) | **trait of the QB** (kept 60%) | **Yes:** +25% against the average; the raw rate counts on the passing yardstick (+0.66%) |  |
| Throw depth, QB | skill-over-expected (build) | | 0.42 (0.34-0.49) | 0.43 (0.33-0.51) | **trait of the QB** (kept 75%) | **Yes:** the second pull, +20% against the average; no on the yardstick |  |
| Time to throw, QB | skill-over-expected (build) | | 0.70 (0.65-0.74) | 0.55 (0.47-0.62) | trait of the **offense** (kept 32%) | **Yes:** +38% against the average; ranges hold only 72% |  |
| Yards after contact per carry, RB | skill-over-expected (build) | | 0.21 (0.13-0.29) | 0.32 (0.22-0.42) | trait of the runner (kept 137%), weak | Ties the average (+6%, spans 0) | Shrink it hard: k 281 carries |
| Broken tackles per carry, RB | skill-over-expected (build) | | 0.16 (0.07-0.24) | 0.17 (0.05-0.28) | trait, weak (kept 168%) | Ties the average (+2%) | k 360 carries: a season is a third signal |
| Tackles after the line needing 2+ tacklers, RB | skill-over-expected (build) | | 0.46 (0.40-0.52) | 0.61 (0.54-0.66) | **trait of the runner** (kept 65%) | **Yes:** +17% against the average | The RB measure to use |
| Catch rate allowed, DB | skill-over-expected (build) | | 0.17 (0.12-0.21) | 0.15 (0.09-0.21) | trait, weak (kept 59%, 4-125%) | Ties the average (+3%) | Shrink 69% of the way to the mean |
| Interceptions per target, DB | skill-over-expected (build) | | 0.19 (0.15-0.24) | 0.25 (0.20-0.31) | trait of the player, weak (kept 131%) | **Yes**, small: +6% against the average | k 209 targets |
| Throw depth against, DB | skill-over-expected (build) | | 0.38 (0.34-0.42) | 0.29 (0.24-0.35) | **trait** (kept 64%), likely his assignment | **Yes:** the second pull, +16% against the average | Slot and deep safeties apart |
| Sacks per on-field dropback, DL / OLB / ILB | skill-over-expected (build) | | 0.25 / 0.18 / 0.25 | 0.35 / **0.03** / 0.36 | trait for DL and ILB; **noise for OLB** ("state", -0.09 to 0.15) | Shrunk sacks beat raw sacks by 31% to 37%; pressures add 11% for DL, nothing for all OLBs | Not shipped: the target. OLB was 0.32 with off-ball OLBs in the group |
| Pressures per dropback (a sack counted), QB | skill-over-expected (build) | | 0.58 (0.52-0.64) | 0.39 (0.29-0.48) | trait of the **offense** (kept 13%) | +25% against the average | Not shipped |
| Sacks per pressure (a sack counted), QB | skill-over-expected (build) | | 0.36 (0.28-0.43) | 0.39 (0.29-0.48) | **trait of the QB** (kept 104%) | +15% against the average | Not shipped; I90's halves |
| His team's pressure and sacks on a lineman's dropbacks, OL | skill-over-expected (build) | | 0.58 / 0.35 | 0.26 / 0.25 | trait of the **line** (kept 25% and 20%) | Only the owner split pays (+4% to +5%; +19% to +21% for movers) | Not shipped |

**Over context-live's expectation** (skill-over-expected's fourth look, H84, 2026-11-20; decision 0038's back-history, 2017-2024): every measure above that has an expectation (pass rushers' pressures, WR catch rate, QB completion, QB and line sacks, pressures, time to throw and depth, RB yards per carry) repeats and travels within 0.05 of its plain rate when taken over the situation, or over the situation plus shotgun, no-huddle, pass rushers and the box. Verdicts don't change. The one gain: time to throw over expected repeats 0.70 for QBs (plain 0.64) and 0.41 for a line (0.36), with QB movers still keeping 37%. Detail in `skill-over-expected/EXPLORATION.md`, fourth look.

**Offense traits from the context** (context-v2's first look, 2026-11-20):

| Measure | Project | What it is | Week r | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Quick-pass rate over expected, offenses | context-v2 (H87) | Attempts within 2.5 s and under 5 yards, minus the calls' and situation's expected chance (coverage included) | 0.70 (odd against even weeks, 2024; 0.57 in 2023) | 0.68 (2023 to 2024) | **trait of the offense** (its plan) | No: it doesn't forecast next game's sacks or pressure (I95 failed, context-v2's third look) | 32 offenses; spread 3.7 points |

**The blame split** (context-retro's build, 2026-11-22; walk-forward chances, 2017-2024 regular seasons; season r with each season's league average out, 90% from resampling players; kept: movers' r over stayers'; `context-retro/build/split.txt`):

| Measure | Project | What it is | Week r | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| After-pressure part per dropback, QBs | context-retro (H86) | Each sack minus its chance given the real pressure (E1), summed per dropback | | 0.42 (0.30-0.52); kept 99% (0.30-1.75; 36 movers) | **trait of the QB** on the old provider (2017-2022: 0.48, kept 96%); **noise** on the new (2023 on: 0.08) | Not tested (I112) | 2024 to 2025: −0.04; by provider in `spot_check.txt` (context-retro#R13) |
| Pressure part per dropback, QBs | context-retro (H86) | E1 minus E0 on the sack chance, summed per dropback | | 0.46 (0.34-0.54); kept 39% (−0.08 to 0.97) | trait, partly the team's on the old provider (kept 42%); **the QB's** on the new (0.47, kept 177%, 96-352%) | Not tested | context-retro#R13 |
| Sacks per pressure over E1, QBs | context-retro | Sacks minus E1 per pressured dropback (a sack counts as a pressure) | | 0.40 (0.28-0.50); kept 108% | **trait of the QB** | Not tested | Plain sacks per pressure 0.41, kept 104% |
| After-pressure part per dropback, linemen | context-retro | As the QB's, per on-field lineman | | 0.29 (0.23-0.35); kept 2% | **the team's** (noise as his own) | | Every lineman sack measure keeps 0-26% |
| Pressure part per dropback, linemen | context-retro | As the QB's, per on-field lineman | | 0.20 (0.13-0.27); kept −2% | **the team's** | | |

**Player values on a yes-or-no outcome** (voe's fourth look, 2026-11-21):

| Measure | Project | What it is | Week r | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Plain plus-minus on success (EPA above 0) | voe (H89) | Ridge plus-minus of each play's success less its situation chance, one season at a time | | 0.28 (stayers 0.33, movers 0.05; EPA's: 0.25, 0.29, 0.08) | **mostly the team's** | No: worse than EPA's values on the roster-change test (-3.4 to -3.7 points) | 5,307 player-season pairs, 300+ plays in both |
| Plain plus-minus, weighted or on predictable plays | voe (H90) | Ridge plus-minus with each play weighted by 1 / its expected variance (before the snap), or fit on the predictable half only, or on the half that landed nearest its expectation (after the fact, a leak) | | Weighted 0.22 (stayers 0.25, movers 0.08); predictable half 0.15 (0.17, 0.05); nearest half 0.14 (0.18, -0.01); every play the same 0.24 (0.27, 0.08) | **mostly the team's**, as plain plus-minus; the halves are noisier | No: the VOE lasso trained the same ways loses 0.5, 41.9 and 4.1 points on the roster-change test | 4,005 player-season pairs, 2018-2024, 300+ plays in both |

**Opportunity measures** (opportunity-quality build, 2026-11-21, decision 0041): per **player-game** with a chance, RB, WR and TE, regular season 2012-2024 (5,488 player-seasons, 4,178 season pairs), from `player_game.opportunity` (the 2009-start expected models). Per chance means averaged over his chances.

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Expected points (xfp) | opportunity-quality (H59) | The fantasy points (PPR) an average player scores on his chances from their situations | 0.84 (0.84-0.85) | 0.75 | trait | Past expected points beside counts and playing time: +0.12% (R11); the forecast built on them adds 4% to the yardstick (R14) | RB 0.85/0.70, WR 0.83/0.75, TE 0.82/0.76. Use it where volume matters |
| Points (on targets and carries) | opportunity-quality | Actual PPR points on those chances | 0.76 (0.75-0.77) | 0.72 | trait | The no-noise target (R13) | Less consistent than its expected part |
| Points over expected, per game | opportunity-quality (H59) | Points minus expected points | 0.13 (0.11-0.15) | 0.17 | trait (weak) | Yes: earns next game's work, +1.11% (R10) | Volume carries most of it; per chance it is noise (next row) |
| Points over expected, per chance | opportunity-quality (H59, H62) | The same per target or carry | 0.02 (−0.00-0.04) | 0.03 | **noise** | Its lasting part, over a season or more, is the regression measure (R5) | RB 0.01, TE −0.02 week to week: noise; WR 0.04 week, −0.00 season: a state. A true level exists (spread 0.06-0.15 a chance) but shows only over hundreds of chances |
| Expected points per chance | opportunity-quality | His chances' average worth (where they happen) | 0.75 (0.74-0.76) | 0.78 | trait | Not alone; its counts carry it (R11) | The "quality" of a role is close to a label (exploration F9) |
| Yards after the catch over expected, per target | opportunity-quality (H58) | Yards after the catch less nflverse's expectation, per target | 0.04 (0.02-0.06) | 0.05 | trait (weak) | Tight ends only: +0.60% on the regression measure (R6) | WR 0.09/0.07 trait; RB and TE noise week to week (TE 0.05 season) |
| Goal-line share | opportunity-quality (H56) | Share of his chances inside the 5 (carries) or 10 (targets) | 0.17 (0.13-0.20) | 0.20 | trait | No: beyond counts +0.08% on next game's points (R4) | |
| Deep-target share | opportunity-quality | Share of his targets 20+ yards downfield | 0.42 (0.40-0.44) | 0.45 | trait | No, as above (R4) | A role trait; the schemes-v2 R3 owner is the passer as much as the receiver |
| Starters' games lost (a first adjusted games lost) | availability (exploration) | Per team-season, games the 22 most-used starters of weeks 1-4 missed (Out, Doubtful or off every active roster), plus half a game played while Questionable; a season tally, per season not per game | not measured | 0.20 (0.12–0.29); offense 0.14, defense 0.13 | trait, weak | Describes: the same season tracks the change in net EPA per play (r −0.22); doesn't forecast next season's change (+0.06) | Football Outsiders' finding repeats: teams' health repeats a little. The build gives it real weights |
| Player injury proneness | availability (exploration) | A player's in-game injuries per scrimmage snap over his position's rate (per player, not per team) | not measured (rare events: about 1 per 1,000 snaps) | the next season: 1.37x expected after an above-expected season, 0.70x otherwise (gap +0.67, 0.60–0.74) | trait | Yes, small: his career-long risk and injury count add +1.37% of the per-game injury log loss | True spread about 0.7 SD of the rate multiplier (τ² 0.49); his own record is half signal after about 2 expected injuries. Includes role (deep targets, touches per snap) |
| A defender's tackles made per snap | availability (H96 follow-up) | Per player-game with 10+ snaps (DL, LB, DB): solo, assisted and with-assist tackles, sacks and QB hits made, per scrimmage snap, less his position's average that season | 0.29 (0.27–0.31) | 0.34 (0.31–0.36) | trait | Yes, small: beside snaps and touches, his last-4 and season tackles made forecast his next in-game injury, +0.076% of defenders' log loss (+0.042 to +0.114) | The weight that follows the player, unlike H97's play risk (shared by all 22) |
| Snap-weighted adjusted games lost (AGL) | availability (build, decision 0047) | Per team-game and side, the sum of its players' health absences, each weighted by his snap share on his side in his earlier games that season (else last season's, else his position's); offense and defense apart, specialists out (`measures.agl`) | 0.97 (0.97-0.98) | 0.22 (0.13-0.32); offense 0.23, defense 0.12 | trait (weak between seasons) | Describes: the same season's tally tracks the change in net EPA per play, r −0.21 (−0.31 to −0.11); offense −0.22 on offense EPA. As a forecast, see availability RESULTS (team board) | The week-to-week r is inflated: a stint on injured reserve counts in both halves of a season, so odd and even weeks share it. Last season's tally goes with a rebound this season (+0.19): teams hit hard get back to their level |
| Player injury proneness (per 1,000 snaps, a season) | availability (build) | Named in-game injuries per 1,000 scrimmage snaps, player-seasons with 300+ snaps | 0.03 per game (rare events) | 0.27 (0.25-0.29) all positions; RB 0.26, WR 0.20, QB 0.17, TE 0.01 | trait (not for tight ends) | On the yardstick: see availability RESULTS (I121) | The all-position r is lifted by positions' own rates differing; within position RB and WR repeat, TE doesn't |

**Touchdown measures** (td-expert build, 2026-11-24, decision 0043): per **player-game** with a chance (QB, RB, WR, TE; 6,157 player-seasons), per QB-game with 10+ throws (660), and per **team-game** (416 team-seasons), regular season 2012-2024, from `player_game.touchdowns` and `team_game.touchdowns` (`build/facts.txt`, section 5).

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Expected touchdowns (xtd), a game | td-expert | The touchdown chances of his targets and carries, summed | 0.55 (0.54-0.57) | 0.57 | trait | It is method A's stage 1; A ties B, which reads volume instead (R4) | QB 0.29/0.36, RB 0.60/0.54, WR 0.57/0.61, TE 0.42/0.51 |
| Touchdowns (rushing and receiving), a game | td-expert | What he scored | 0.38 (0.36-0.40) | 0.45 | trait | The target | Less consistent than its expected part, as for points (opportunity-quality) |
| Touchdowns over expected, a game | td-expert (Q3) | Touchdowns minus expected | 0.03 (0.00-0.05) | 0.05 | trait (barely) | The regression measure: kept shares 0.1 to 0.16 don't beat keeping none clearly (R12) | RB 0.06/0.07 (a weak trait); QB, WR, TE **noise** week to week (TE 0.11 season to season) |
| Luck measure (dice spreads) | td-expert | Touchdowns over expected / √Σp(1−p) | 0.01 (−0.01-0.03) | 0.07 | **noise** | Never an input (the brief) | As it should be: luck doesn't repeat |
| Thrown expected touchdowns, a game | td-expert | His throws' touchdown chances | 0.45 (0.40-0.50) | 0.41 | trait | Stage 1 for thrown touchdowns (R10) | Per throw 0.32/0.23 |
| Thrown touchdowns over expected, per throw | td-expert (S-3, I61) | Thrown touchdowns less expected, per throw | 0.15 (0.09-0.21) | 0.11 | trait | Past thrown touchdowns add about 4% to the rest of the season beside expected (interval reaches 0); knowing the passer in the throw's model doesn't change it (I61, R7) | The one touchdown efficiency that repeats; the exploration's 0.12 (F22) |
| Team touchdowns, a game | td-expert | Offensive touchdowns (rushing and receiving) | 0.53 (0.47-0.58) | 0.35 | trait | The target | |
| Team expected touchdowns, chances summed | td-expert | Every chance's expected touchdowns, summed | 0.36 (0.29-0.43) | 0.35 | trait | Not the ceiling (F21's warning): 12% next game against the hindsight's 61% (R1) | |
| Drive-aware hindsight, a game | td-expert | Each red-zone trip's chance at the 20 plus every long touchdown | 0.48 (0.42-0.54) | 0.36 | trait | The team ceiling (R1) | |
| Team touchdowns over the hindsight | td-expert | Touchdowns minus the hindsight: finishing from the 20 | 0.21 (0.13-0.29) | 0.15 | trait | Stage 2's `tdoe_g` for teams (R11) | Red-zone touchdown rate 0.09/0.15, a weak trait |
| Near misses, a game | td-expert | Field-goal drives' best touchdown chances, summed | 0.04 (−0.04-0.12) | 0.02 | **noise** | Never an input (the brief) | Per field-goal drive 0.11/0.07: a **state** |
| Goal-to-go pass share | td-expert (H67) | Targets among chances inside the 10 | 0.30 (0.22-0.37) | 0.29 | trait | A calling input: adds nothing beside volume (−0.01%); QBs +0.19% (R8) | A real tendency that doesn't pay |

**Role measures** (roles-archetypes' exploration, 2026-11-24): per **player-season** with 200+ snaps (7,871; WR, TE, RB, DL, OLB, ILB, CB, S), 2016-2024, from participation (who's on the field; retrospective) and play-by-play. "Week r" here is split-half: odd weeks against even weeks within a season, median over groups; "Season r" is consecutive seasons.

| Measure | Project | What it is | Week r | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Snap share | roles-archetypes | His snaps over his team's plays in games he played | 0.90 | high | trait | The obvious input: alone it is H102's whole gain | M1's clusters and M3's first component are mostly this |
| Team-adjusted own-snap shares | roles-archetypes (H99) | The share of his snaps that are runs, 11 or 12 or heavy personnel, 3rd or 4th down, red zone, minus his team's share | 0.69-0.88 (red zone 0.29) | 0.26-0.87 by group | trait (red zone weak) | The better role measure in H99 | Weakest for the back seven |
| On/off tilts | roles-archetypes (H99) | logit(on the field \| kind of play) minus logit(on \| the other kind) | 0.60-0.78 (red zone 0.31) | 0.11-0.80 by group | trait for offense and DL; **near noise for CB, S, ILB** (run tilt 0.17-0.23) | No: 0.051 worse than own-snap in season r | Better only for a back's 12-personnel tilt |
| Usage rates, offense | roles-archetypes | Targets per pass snap 0.69, target depth 0.52, behind-the-line share 0.45, outside-carry share 0.46, deep share 0.33, middle share 0.31, carries per run snap 0.90 | as listed | not measured | trait | Inputs to M1 and M2 | |
| Usage rates, defense | roles-archetypes | Tackles per snap 0.44, rushes per pass snap 0.42, tackle depth 0.34, solo share 0.32, passes defensed per pass snap 0.12 | as listed | not measured | trait; passes defensed **near noise** | Inputs to M1 and M2 | |
| Vertical route share | roles-archetypes (I57) | The share of his targeted routes that are GO, POST, CORNER or WHEEL | not measured | 0.60 (724 pairs, exploration); 0.51 (567 scored pairs 2021-2024, the build's round 2) | trait | Yes: his own share beats the position's mix by 18.6%, and the role table adds 9.1% (round 2, F86) | |
| Role components (M2 PCA, no measurables) | roles-archetypes (H100) | 6 components of the own-snap, on/off and usage features, per group, fit 2016-2020 | first 4: 0.57 (offense up to 0.96) | 0.42 | trait for offense (5, 5 and 3 of 6 at 0.5+); 1-2 components for defense | Not tested downstream | Loadings stable (congruence 0.9+ in 6 of 8 groups); with measurables 0.71 / 0.58, inflated by construction |
| Role labels (M1 mixture) | roles-archetypes (H100, H102) | A 2-6 cluster Gaussian mixture on 4-5 role-table features, k by BIC | flips between halves 14% | flips between seasons 22% | trait, but **mostly playing-time tiers** | H102: the change chance is the snap-share change | I123 asks for labels that aren't playing time |
| Pooled positionless coordinates (pz0-pz5) | roles-archetypes (H107) | One PCA across WR, TE and RB (no position label, no measurables): in tight or split out, the ball carrier, red zone and middle, 12 personnel, the featured player, heavy-set targets | 0.96, 0.94, 0.48, 0.78, 0.69, 0.77 | 0.87, 0.88, 0.48, 0.58, 0.60, 0.62 (movers 0.82 to 0.30) | trait | Targets per snap next season +44% over position labels; nothing beyond last season's volume; ties a 6-feature role table | The first two axes are the positions (recovered 98%) |
| Pooled defensive coordinates (dz0-dz5) | roles-archetypes (I124) | One PCA across DL, OLB, ILB, CB and S (no position label, no measurables): box or coverage, rusher or dropper, red zone, the tackler, 3rd down, playing time | 0.88, 0.88, 0.35, 0.72, 0.53, 0.56 (centred in position 0.82, 0.70, 0.33, 0.49, 0.52, 0.55) | 0.73, 0.84, 0.29, 0.73, 0.30, 0.46 (movers 0.65, 0.80, 0.22, 0.69, 0.18, 0.39) | trait (the 3rd-down axis is mostly the team's) | Next season's tackles and rushes per snap +26-28% over position labels; nothing beyond his own last-season rate | Positions blur: recovered 77.6%; half the listed OLBs sit with DL |
| Skill player's plain plus-minus (offense) | roles-archetypes (H108) | Ridge credit for being on the field, offense and defense team-seasons fixed, one season | | 0.21 stayers, 0.10 movers | mostly the team's (as VOE found) | Its team average forecasts next season's offensive EPA beyond last season's: partial r 0.19 | |
| Credit by role (the role's part) | roles-archetypes (H108) | The play's summed pooled coordinates as inputs; nearly all weight on the featured-player axis | | 0.53 stayers, 0.29 movers | trait (travels with the role) | With his own part, partial r 0.21: ties plain plus-minus | Partly circular: coordinates that repeat make a credit that repeats |
| Target value and support value | roles-archetypes (H108) | Credit split by whether he was the targeted receiver or ball carrier | | target 0.38 / 0.20 movers; support 0.16 / 0.01 | target: weak trait; support: **noise for movers** | No (team forecast -0.01) | Free data doesn't see a support player's job |
| EPA per target (WR, TE), per touch (RB) | roles-archetypes (noise ceiling) | Efficiency, shrunk | WR 0.11, TE 0.12, RB 0.29 | 0.16, 0.05, 0.39 | weak trait (TE season near noise) | The room for H103 and H106: little | |
| Role coordinates, offense (oz0-oz5, the build) | roles-archetypes (build) | The pooled space read held out: fit 2016-2020, scored 2021-2024 (in tight, ball carrier, red zone, 12 personnel, featured target, red-zone playing time) | 0.96, 0.95, 0.47, 0.81, 0.73, 0.76 (centred in position 0.87, 0.80, 0.34, 0.73, 0.72, 0.73) | 0.86, 0.88, 0.43, 0.63, 0.65, 0.63 (movers 0.78, 0.82, 0.18, 0.53, 0.53, 0.50) | trait; **the red-zone axis (oz2) is noise** (it doesn't repeat or travel, and alone it costs −0.52% on the rushing board: round 2) | Beats labels on targets (+43%), not carries; loses to the role table; receiving yardstick +0.30%, rushing −0.90% (F77, F78) | 90% intervals cover 86-91% |
| Role coordinates, defense (dz0-dz5, the build) | roles-archetypes (build) | As above (box or coverage, rusher or dropper, red zone, the tackler, late-down tackler, playing time) | 0.87, 0.90, 0.39, 0.75, 0.53, 0.59 (centred 0.78, 0.67, 0.35, 0.50, 0.48, 0.58) | 0.75, 0.86, 0.30, 0.72, 0.40, 0.47 (movers 0.67, 0.83, 0.25, 0.71, 0.29, 0.40) | trait (red zone and late downs weak) | Beats labels on tackles and rushes (+27%, +28%); +3.1% beyond his own rates on rushes; loses to the role table (F76, F77) | 90% intervals cover 84-90% |
| Role table, offense (the build) | roles-archetypes (build) | Snap share, targets per pass snap, carries per run snap, target depth, run tilt, 11-personnel tilt; shrunk, 2021-2024 | centred in position 0.91, 0.70, 0.97, 0.59, 0.89, 0.92 | movers 0.60, 0.58, 1.00, 0.90, 0.64, 0.59 | trait | Yes: the forecasting input (F76, F78) | |
| Role table, defense (the build) | roles-archetypes (build) | Snap share, rushes per pass snap, tackles per snap, tackle depth, 11-personnel tilt, 3rd-down tilt | centred 0.78, 0.47, 0.49, 0.45, 0.81, 0.88 | movers 0.58, 0.88, 0.84, 0.94, 0.55, 0.51 | trait | Yes (F76) | |
| Named roles (the build) | roles-archetypes (build, I123) | 12 fine roles by rules on the role table, cuts frozen on 2016-2020; 5 coarse groups | fine: flips between halves 16.3% (median group; DL 30%, OLB 34%); coarse 3.8% | not measured | coarse: trait; fine: **unstable in the front**, and a hysteresis band leaves DL 26% and OLB 31% (I134); shipped as leans with "how sure" | Inside the role table's rung (F76) | "How sure" calibrated (said 0.98, held 0.96) |
| Autoencoder codes (the build) | roles-archetypes (build) | A 6-number middle layer, 3 seeds, aligned to PCA | offense centred 0.80, 0.71, 0.44, 0.78, 0.84, 0.53; defense 0.70, 0.62, 0.32, 0.53, 0.54, 0.51 | movers r offense 0.87-0.42 | trait, weaker than PCA on most axes | No (F80) | |
| Passing-down share (team-adjusted 3rd-and-4th-down share, `adj_late`) | roles-archetypes (round 2, I43) | The share of his snaps on 3rd or 4th down minus his team's | within the role spaces (a space feature) | not measured alone | trait for the front | Yes for DL and OLB contracts (+5.4% to +5.8%, F85) | One of the defensive role table's six (`t5_adj_late`) |

**Vacated opportunity** (vacated-opportunity's exploration, 2026-11-24; 2016-2024 regular seasons; `vacated-opportunity/explore/`):

| Measure | Project | What it is | Week r | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Share transfer rates (the plus-minus's pooled part) | vacated-opportunity (H109) | How much a player's snap share rises per unit of an absent top teammate's share, per pair of groups | | Stable across team-bootstrap refits: no same-group sign flips in 40; WR 90% range +0.15 to +0.17 | **trait of the league** (one value per pair of groups) | Yes: weekly absences +31% of no change's error; offseason only where the group was left empty (I125) | Same group: WR +0.16, TE +0.28, RB +0.24, OL +0.08, DL +0.09; across groups about 0 |
| A stayer's snap share, next season | vacated-opportunity | His mean snap share over the games he played | 0.78-0.95 (odd against even weeks; OL lowest) | | **trait of the player with his team** | The target of H109 | Full-season 0.88-0.97 |
| A top player's absence cost | vacated-opportunity (H110) | The side's EPA per play in games he played minus games he missed | | Not measured | **noise** as measured: its SD (0.13) is what 3 missed games give by chance | No: doesn't forecast intake | Median 3 games missed |
| Share transfer rates, weekly (the build) | vacated-live (decision 0050) | The same pooled rates for snap, target and carry share, refit after each completed season, 2013-2024 | | Same-group snap rates across the ten refits through 2015-2024 stay within 0.007 (OL) to 0.032 (TE): WR .160-.174, TE .266-.298, RB .229-.249, OL .083-.090, DL .075-.092 | **trait of the league** | Yes: next game +33% (snap), +9% (target), +24% (carry) of no change's error | Team and coach rates add nothing (F4) |

## Feature candidates

> **The CEO's rule (2026-11-07):** experts exist to compress data into features for downstream experts and betting models. An expert output that is **consistent** (above) **and close to as good as the sportsbooks' close** is recorded here as a good candidate feature. Downstream feature selection, inside the folds, decides whether it's used (rule k).

| Output | Expert | Where to read it | Consistent? | Quality against the close | Note |
|---|---|---|---|---|---|
| The play-mix taxes (`dropbacks_tax`, `proe_tax`, `yards_per_play_tax`, `runs_tax`) and the total's tax | environment | `history.parquet` and `game.parquet` under `pcf.environment` v1 | League-wide, not a team trait: the exploration's odd and even-season fits agree 0.83-0.95; team and QB sensitivities are noise; the play-mix gains win 6-7 of 9 seasons | No close for the play mix; the total's tax ties the close (+0.50%) | The team yards board takes +2.16% (environment#F157) |
| Plays like this one (`plays-like-this-k300`) and the expected outcomes per play | context-live | `outputs/context-live/<champion run>/neighbours_history.parquet` and `history.parquet` (one row per play and outcome) | Per play, not a repeating measure; a player's or team's average context is (above) | No close: post-game. Method A's expected outcomes beat the shuffled nulls on held-out plays and the vault; plays-like-this is 0.3 to 3.5 points of share behind A (context-live#R8) | The CEO, 2026-11-19: plays-like-this "can be very powerful in the future for a feature for downstream models". Its outcomes agree with each other (one set of plays) and it can say how many past plays it stands on |
| Team rating (points against an average team) | elo | `home_rating`, `away_rating` in the `margin` history (decision 0021) | Yes: the end-of-season rating repeats into next season at r 0.58, and its inputs (margin, same-team share) are traits | Its margin forecast is 0.27 points behind the close (elo#F2), 0.22 outside the last two weeks | Ties the close when blended (elo#F4), so a betting model gains little from it directly. Most useful to other experts and before a line exists |
| Offense and defense ratings | elo | `home_offense`, `home_defense`, `away_offense`, `away_defense` | Yes: points scored r 0.44 and allowed 0.31 season to season | Its total is 0.30 behind the close (elo#F2) | Game environments for fantasy and props |
| Usual QB out, same-team share | elo | `h_qb`, `a_qb`, `h_share`, `a_share` | State (QB) and trait (share), above | Part of the 0.27 | Point-in-time availability, known by the Saturday run |
| Seed locked | elo | `h_lock`, `a_lock` in the `margin` history (decision 0022) | A state: one week a season, so the consistency test doesn't apply. Locked teams are the good ones (it follows the record) | Cuts Elo's final-week gap to the close from 1.32 to 0.89 (elo#F14) | A rest signal for any final-week forecast: player props, fantasy, totals (untested) |
| Margin, total, win chance | elo | `margin`, `total`, `win` histories | Built from traits | 0.27, 0.30 and 0.019 log loss behind the close | Calibrated ranges (elo#F5) |
| Wins next 3 games, rest of season | elo | `wins_next3`, `wins_rest` histories | Built from traits | No close to compare with; beats the record-based yardstick at every point in the season (elo#F8) | For futures and season-win markets |
| Offensive avoidance (pass, shotgun use) and the pass-gain blend | schemes-v2 (anti-traits) | `pass_use`, `shotgun_use` features; the `pass_gain_blend` forecast (not saved as outputs yet) | Yes: built from traits (pass rate over expected, shotgun rate) | No close to compare with. Use predicts the next game's gain from the option on held-out seasons, but faintly (+0.015 to +0.018 EPA a play per sd: schemes-v2#R6) | For play-mix and efficiency models (a team forced to pass); the raw use does as well as the opponent-adjusted one (R7) |
| Next game's expected points and expected yards (`eff_trees`, `eff_rec_yards`, `eff_rush_yards`); expected points per game over 3 games and the rest of the season (`eff_h3`, `eff_rest`) | opportunity-quality | `outputs/opportunity-quality/<variant>/<run_id>/history.parquet` (pinned in the registry) | Yes: built from expected points (0.84 week to week) and playing time | No close to compare with; adds +3.7% to next game's points beside playing time and about 4% to the crude forecast of yards (opportunity-quality R13, R14) | Opportunity features for fantasy, props and player-opportunity |

## Player rates (stabilization's exploration, 2026-11-25)

Per player-season, centred by the position's mean that season (`projects/stabilization/EXPLORATION.md`, `explore/m1_curves.txt`). Columns differ from the team table above:
- **k** is the 50% point in attempts.
- **Reliability** is the share of the spread between players that is real at a typical season.
- **Season r** is observed; **true r** is season r divided by the reliabilities' product's square root (under 1: the true rate drifts).
- **Verdict** is trait when season r is clear of 0 (every one is), and the reliability says how much a single season shows of it.
- **Helps its target** is M1 on next season's rate against the position's average.

| Measure | What it is | Attempts | k | Reliability, typical season | Season r | True r | Verdict | Helps its target? |
|---|---|---|---|---|---|---|---|---|
| `tprr` | targets a route | routes | 70 | 0.70 | 0.62 | 0.78 | trait | Yes: M1 +36% against the position average; drifts in-season (+2.7%) |
| `yprr` | yards a route | routes | 121 | 0.58 | 0.55 | 0.79 | trait | Yes: +30%; drifts in-season (+1.7%) |
| `adot` | aDOT (receiver) | targets | 18 | 0.69 | 0.62 | 0.79 | trait | Yes: +32%; drifts in-season (+3.9%) |
| `catch_oe` | catch over expected | targets | 136 | 0.22 | 0.20 | 0.58 | trait, mostly hidden in one season | Ties the position average (+0.8%) |
| `yac_oe` | YAC over expected | catches | 95 | 0.25 | 0.24 | 0.72 | trait, mostly hidden in one season | Yes, small: +5% |
| `car_per_run` | carries a run snap (RB) | run snaps | 2 | 0.98 | 0.96 | 0.97 | trait | Yes: +89% (a role marker) |
| `yaco` | yards after contact (PFR) | carries | 149 | 0.33 | 0.27 | 0.53 | trait, mostly hidden in one season | Ties |
| `broken_per_touch` | broken tackles a touch (PFR) | touches | 255 | 0.26 | 0.23 | 0.54 | trait, mostly hidden in one season | Ties |
| `hitsack` | hit-or-sack rate faced (QB) | dropbacks | 176 | 0.60 | 0.52 | 0.73 | trait | Yes: +27% |
| `sack` | sack rate (QB) | dropbacks | 269 | 0.50 | 0.42 | 0.68 | trait | Yes: +14% |
| `scramble` | scramble rate (QB) | dropbacks | 69 | 0.79 | 0.78 | 0.92 | trait | Yes: +57% |
| `qb_adot` | aDOT (QB) | attempts | 207 | 0.54 | 0.38 | 0.58 | trait | Ties (+9.6%) |
| `cpoe` | completion over expected (QB) | attempts | 242 | 0.50 | 0.46 | 0.75 | trait | Yes: +21% |
| `pressured` | pressured rate (QB, PFR) | dropbacks | 215 | 0.55 | 0.41 | 0.61 | trait | Ties (+13.6%) |
| `press_per_snap` | pressures a pass snap (PFR) | pass snaps | 346 | 0.25 | 0.31 | 0.76 | trait, mostly hidden in one season | Yes: +9.7% |
| `hits_per_snap` | QB hits a pass snap | pass snaps | 179 | 0.51 | 0.52 | 0.86 | trait | Yes: +26% |
| `tgt_per_cov` | targets a coverage snap (PFR) | pass snaps | 67 | 0.77 | 0.74 | 0.89 | trait | Yes: +53% |
| `catch_allowed` | catch rate allowed (PFR) | targets | 129 | 0.24 | 0.17 | 0.56 | trait, mostly hidden in one season | Ties |
| `adot_allowed` | aDOT allowed (PFR) | targets | 33 | 0.55 | 0.36 | 0.59 | trait | Yes: +6.8% |
| `missed_tackle` | missed tackle rate (PFR) | tackles and misses | 220 | 0.19 | 0.22 | 0.82 | trait, mostly hidden in one season | Yes, small: +4.1% |

Team tendencies (the same file, centred by the season's league rate):
- **Offense:** shotgun (k 68 plays), no-huddle (72) and pass rate over expected (194) are traits that also drift in-season (filter +10% to +37%).
- **Defense:** pass rate over expected, shotgun and no-huddle faced (k 1,477-3,391) are mostly the schedule: noise for the defense itself until read through its opponents (I155).

## Player and team rates, the build (stabilization's build, 2026-11-26)

The build's walk-forward numbers for the rates above (`projects/stabilization/RESULTS.md`, `build/players.txt`, `build/teams.txt`; decision 0052). k is refit each season on earlier seasons (here the 2006-2024 fit); **next season** is the shipped rung against the position's average (targets 2018-2024); **next 4 games** the same after games 4, 8 and 12. Every rate is still a trait (the exploration's season r).

| Measure | k (build) | Shipped next season | vs the average | Shipped next 4 games | vs the average |
|---|---|---|---|---|---|
| `tprr` | 48 | the pull | +47.7% | the filter | +45.6% |
| `yprr` | 91 | the ridge | +38.7% | the filter | +30.1% |
| `adot` | 17 | the ridge | +35.0% | the filter | +30.2% |
| `catch_oe` | 136 | M1 | +3.6% | M1 | +2.0% |
| `yac_oe` | 94 | M1 | +8.4% | M1 | +6.3% |
| `car_per_run` | 4 | the pull | +70.4% | the filter | +79.7% |
| `yaco` | 149 | the average (M1 ties, +3.6%) | 0 | the average (ties, +4.1%) | 0 |
| `broken_per_touch` | 255 | the average (the pull ties, +2.7%) | 0 | the average (ties, -1.0%) | 0 |
| `hitsack` | 176 | M1 | +30.9% | M1 | +30.5% |
| `sack` | 269 | M1 | +17.2% | M1 | +16.7% |
| `scramble` | 69 | the pull | +54.2% | the filter | +52.4% |
| `qb_adot` | 207 | the pull | +13.9% | M1 | +15.8% |
| `cpoe` | 242 | the pull | +12.3% | M1 | +11.8% |
| `pressured` | 215 | the average (M1 ties, +11.8%) | 0 | M1 | +18.9% |
| `press_per_snap` | 215 | the ridge | +18.7% | M1 | +14.4% |
| `hits_per_snap` | 132 | M1 | +34.2% | the filter | +24.8% |
| `tgt_per_cov` | 74 | the pull | +54.1% | the filter | +49.8% |
| `catch_allowed` | 129 | the pull | +2.1% | the filter | +2.6% |
| `adot_allowed` | 33 | the pull | +11.8% | M1 | +11.6% |
| `missed_tackle` | 220 | M1 | +5.1% | M1 | +2.6% |

`tprr`, `yprr`, `car_per_run` and `tgt_per_cov` in season use live stand-ins for participation's counts (routes, run snaps, pass snaps; stabilization#F128). Their k here is the stand-in's. Against participation's exact counts, the stand-ins for routes and run snaps are too poor to read as participation's rate.

**Team sides** (centred by the season's league rate; teams resampled):
- **Offense:** shotgun, no-huddle, pass rate over expected and success rate drift in season: the filter beats static by +28%, +32%, +12% and +12%. Next season, pass rate over expected and explosive rate tie the league average.
- **Defense:** the faced tendencies and the efficiency allowed mostly tie the league average, in season and next season. The exception is the explosive rate allowed next season (+9.7%).

**A defense's faced rates, read through its opponents (I155, a description; stabilization#F129).** Each game's faced rate, less the opponent's usual offensive rate (the opponent's earlier games that season, plus last season's pulled rate worth k plays), 2006-2024:

| Defensive rate | Game split: raw, adjusted | k (plays): raw, adjusted | Season r: raw, adjusted | Verdict |
|---|---|---|---|---|
| hit-or-sack | 0.27, 0.33 | 712, 611 | 0.32, 0.32 | trait (the defense's part repeats within a season; the forecast is untested) |
| pass rate over expected faced | 0.21, 0.32 | 1,477, 1,007 | 0.30, 0.27 | trait; adjusting sharpens it game to game, not season to season |
| shotgun faced | 0.19, 0.32 | 1,704, 978 | 0.30, 0.24 | trait, as above |
| no-huddle faced | 0.11, 0.19 | 3,391, 1,925 | 0.34, 0.33 | weak; mostly the opponent |
| explosive allowed | 0.26, 0.26 | 1,233, 1,199 | 0.34, 0.34 | trait; the opponent adds nothing |
| success allowed | 0.38, 0.44 | 855, 674 | 0.34, 0.38 | trait |
| aDOT allowed | 0.33, 0.36 | 593, 504 | 0.34, 0.32 | trait |

Whether the adjusted rates forecast next game's faced rates is I183.

## Per-play injury measures (aging's exploration, 2026-11-25)

Player-games with 5+ involvements (dropbacks, targets, carries), 2005-2024, `pcf.validation.consistency` with the player as the unit (`projects/aging/EXPLORATION.md`, `explore/m2_consistency.txt`).

| Measure | What it is | Week-to-week r (QB, RB, WR, TE) | Season-to-season r | Verdict | Helps its target? |
|---|---|---|---|---|---|
| `risk` | a play's chance of an injury to him, averaged over his involvements (a logistic on the play's kind, yards, a tackle, a QB hit; fit 2005-2009) | 0.36, 0.43, 0.15, 0.12 | 0.23, 0.40, 0.19, 0.09 | trait (it is his play mix) | Summed over a career, it beats age alone for next season's usage (+2.6%), but not plain mileage (+0.4%, not clear) |
| `hurt` | named as injured on the play, per involvement | 0.00, -0.01, 0.01, 0.01 | 0.03, -0.01, 0.09, 0.13 | noise | Not tested as an input |


## The weather tax (environment's build, 2026-11-27)

| Measure | Repeats? | Verdict | Note |
|---|---|---|---|
| The conditions' tax on each outcome (league-wide) | The exploration's odd and even-season fits agree 0.83-0.95; the build's play-mix gains win 6-7 of 9 test seasons, the totals gain 6 of 9 | signal (a league fact, not a team trait) | environment#F153; RESULTS.md, gains per season |
| A team's or QB's own weather sensitivity | No (the exploration's method 3) | noise | Not built (the brief) |
| The cold mix (a cold home team against a dome or warm visitor under 40°F) | — (a game flag) | no gain out of sample | environment#F158 |

## QB stats (qb-talent's exploration, 2026-11-27)

Per QB season with 200+ dropbacks, 2016-2024 (a stat that starts later on its own years; FTN's rows have 45 pairs and 8 movers). The details are in `projects/qb-talent/EXPLORATION.md` and `explore/first_look.txt`.
- **Split half:** odd weeks against even weeks.
- **Stayers r and movers r:** season to season; a mover changes main team. 33 movers at this floor.
- **Kept:** movers' r over stayers' r.
- **Game EPA share:** the share of the spread of his game EPA per dropback (over the situation's cell) the stat explains alone, out of fold by season.
- **Verdict:** trait when stayers' r is 0.30+ (his, if movers keep it too); noise when the split half is under 0.2.
- **Helps its target:** no single stat beside his pulled EPA per dropback improves next season's (`explore/readings.txt`: the best, shotgun, +0.3%).

| Measure | Split half | Stayers r | Movers r | Kept | Game EPA share | Verdict |
|---|---|---|---|---|---|---|
| Sack rate | 0.47 | 0.47 | 0.33 | 71% | 16% | trait, his |
| Scramble rate | 0.76 | 0.78 | 0.79 | 101% | 0.1% | trait, his |
| Out of the pocket (FTN) | 0.77 | 0.79 | 0.66 | 83% | 0% | trait, his |
| Throwaways (FTN) | 0.33 | 0.55 | 0.56 | 101% | 0.6% | trait, his |
| Intended depth | 0.58 | 0.47 | 0.39 | 82% | 0.6% | trait, his |
| Past the sticks | 0.59 | 0.48 | 0.17 | 36% | 2.8% | trait, partly his |
| Time to throw | 0.75 | 0.63 | 0.19 | 31% | 0% | trait, mostly his offense's |
| Bad throws (PFR, 2018+) | 0.29 | 0.49 | 0.56 | 115% | 8.9% | trait, his |
| Catchable balls (FTN) | 0.41 | 0.36 | 0.40 | 110% | 15% | trait, his |
| CPOE | 0.40 | 0.43 | 0.05 (0.28 at the 100 floor) | 13% (77%) | 38% | trait, whose unsettled (I198) |
| EPA per dropback | 0.43 | 0.41 | -0.06 (0.29 at the 100 floor) | -14% (68%) | (the outcome) | trait, whose unsettled (I198) |
| Interception rate | 0.10 | 0.19 | -0.01 | 0% | 20% | noise (the CEO's H129 shape) |
| Interception rate, opponent-adjusted (fourth look) | | 0.14 (0.15 at the 100 floor) | -0.01 | 0% | 17.9% beside the controls | noise: H129 held by its rule |
| Designed runs a game (fifth look; rushers with 50+ dropbacks) | 0.95 | 0.93 | 0.38 | 41% | | trait, his and his scheme's |
| Designed-run EPA a carry, over all runs in the cell (fifth look; 20+ carries) | 0.16 (0.11 at 10+) | -0.20 (0.10 at 10+) | (2 movers) | | | noise: no QB spread; a league-level QB-run premium of about +0.09 |
| Clean-pocket and pressured EPA per dropback mixed by his line's pressure share (fifth look) | | | | | | doesn't pay: -4.9% next season |
| The play-by-play rating (Kalman-Elo; fifth look) | | r 0.93 with his pulled EPA | | | | pays for the next game with the opponent (+2.7%); ties next season |
| Interception-worthy (FTN) | 0.25 | 0.21 | 0.08 | 38% | 10% | weak |
| YAC over expected | 0.30 | 0.46 | -0.06 | 0% | 15% | trait, his receivers' |
| Drops (PFR) | 0.18 | 0.06 | 0.05 | | 1.9% | noise |
| Receivers' separation (NGS) | 0.50 | 0.50 | 0.18 | 37% | 0.9% | trait, his receivers' |
| Pressure rate (participation) | 0.63 | 0.52 | 0.12 | 22% | 2.9% | trait, his offense's |
| Pressures (PFR) | 0.46 | 0.47 | 0.54 | 115% | 9.1% | trait, his |
| Man coverage faced | 0.59 | 0.38 | 0.44 | 117% | 0.4% | trait, his (defenses play him the same way) |
| Shotgun share | 0.88 | 0.73 | 0.07 | 10% | 2.5% | trait, his offense's |
| Fumbles lost | 0.07 | 0.04 | 0.45 | | 7.8% | noise |
| QB-fault sacks (FTN) | 0.38 | -0.07 | 0.00 | | 2.9% | not a trait across seasons |
| The style ability (method 3) | | 0.62 | 0.35 | 56% | (with season EPA r 0.21) | trait, his (I197) |

### The build's refresh (qb-talent's build, 2026-11-29: 2006-2024, 60 movers at the 200 floor)

`projects/qb-talent/build/map.txt`, `runs.txt`, `style.txt`; saved as the `map` and `traits` histories (run `8d3aa1042522416892448b6220ec5485`). Where it differs from the exploration's table above, this one stands (three times the pairs).

| Measure | Split half (stepped up) | Stayers r (90%) | Movers r | Kept (90%) | Game EPA share | Verdict | Helps its target? |
|---|---|---|---|---|---|---|---|
| Sack rate | 0.65 | 0.49 (0.38 to 0.57) | 0.24 | 48% (12% to 90%) | 14.6% | trait, partly his | — |
| Scramble rate | 0.88 | 0.81 (0.77 to 0.85) | 0.84 | 103% | 0.1% | trait, his | — |
| Intended depth | 0.68 | 0.43 (0.32 to 0.53) | 0.32 | 73% | 0.6% | trait, his | — |
| Past the sticks | 0.68 | 0.45 (0.33 to 0.55) | 0.28 | 61% | 2.8% | trait, his and matters | — |
| Bad throws (PFR, 2018+) | 0.45 | 0.47 (0.35 to 0.58) | 0.62 | 132% | 8.8% (29.6% of CPOE) | trait, his and matters | — |
| CPOE | 0.58 | 0.53 (0.45 to 0.58) | 0.17 (0.29 at 100) | 32% (60% at 100) | 38.8% | trait, mostly not carried at 200 (I198 failed) | — |
| EPA per dropback | 0.61 | 0.43 (0.33 to 0.50) | −0.01 (0.22 at 100) | −3% (52% at 100) | (the outcome) | trait; his pulled rate is the forecast (F180) | yes: next season +15.6% |
| Interception rate | 0.31 | 0.14 (0.02 to 0.24) | −0.04 | — | 22.5% | noise: luck on his card (H129 re-read, held) | kept in his rate |
| YAC over expected | 0.43 | 0.35 (0.26 to 0.42) | −0.13 | −36% | 12.9% | trait, his receivers' | — |
| Designed runs a game (200+ dropbacks both) | 0.92 | 0.92 (0.84 to 0.95) | 0.38 | 42% | | trait, his and his scheme's | in his value, × the premium |
| Designed-run EPA a carry (20+ carries) | 0.11 (−0.20 to 0.38) | −0.09 (−0.28 to 0.11) | (2 movers) | | | noise: the league's premium, +0.111 a carry (H136) | no: −1.15% against the premium |
| The style ability (2016-2024, loadings frozen on 2016-2017) | | 0.62 | 0.38 | 61% | (season EPA r 0.21) | trait, his; a descriptor | no (I197 killed) |
| The play-by-play rating (walk-forward drifts) | | r 0.88 with his pulled EPA at season end | | | | — | ties rung 2 next game, worse on the rest of the season (F182) |

## A game's luck, its replay, and the calls (game-replay's exploration, 2026-12-01)

Team-games, regular seasons 2006-2024. Split half: a team-season's odd weeks against its even weeks; season to season: the same team (the same head coach for the coaches' rows). The details are in `projects/game-replay/EXPLORATION.md` and `explore/`.

| Measure | Split-half r | Season to season r | Verdict | Helps the target? |
|---|---|---|---|---|
| The real margin | 0.49 | 0.42 | signal | its last 8: 12.4% of next game's margin |
| The earned margin (luck items at league rates) | 0.51 | 0.44 | signal | no: −0.93% against the real margin; ties beside Elo (H158) |
| The replayed margin (1,000 drive replays) | 0.48 | 0.38 | signal | no: −1.44% against the real margin; ties beside Elo (H158) |
| A game's luck, all items | 0.08 | 0.10 | noise | no (ties as an input) |
| Fumble recoveries | −0.08 | 0.04 | noise: pure luck | no (taking them out ties) |
| Field goals over the make rate for their distance | 0.11 | 0.14 | weak: kicking skill (I264) | — |
| Extra points over the rate | 0.15 | 0.13 | weak: kicking skill (I264) | — |
| Return touchdowns over the rate | 0.11 | 0.14 | weak: return units (I264) | — |
| Fourth-down conversions over the rate | 0.05 | 0.01 | noise | — |
| The first quarter's EPA margin a play → the second's, beyond the ratings | (partial r within a game: 0.035) | — | weak, within a game | not a pre-game forecast (H159) |
| The second-half edge (score, spread, first half out) | 0.005 | 0.07 (same coach), 0.02 (a change) | noise | no (H161) |
| A coach's fourth-down value given up a decision (version B) | 0.18 | 0.37 (0.43 with the situation mix out) | signal: the coach's | no: −0.12% beside Elo (H162) |
| A coach's fourth-down aggressiveness (go rate over the cell's) | — | 0.66 | signal: the coach's (the known trait) | untested here (I88, I265 in N7) |

## The defensive front (dline-play's exploration, 2026-11-30)

Team-seasons 2016-2024 (players 2018-2024); split halves are odd against even weeks; season to season pairs a team-season with the same team's next.

| Measure | Split half | Season-to-season r | Verdict | Helps its target? |
|---|---|---|---|---|
| A defense's pressure rate (sacks counted) | 0.50 | 0.28 | trait, but 71% of its true spread is the offense's (H153) | its last 8 adds +0.5% beside the opponent's last 8 (a tie) |
| A defense's sack rate | 0.24 | 0.15 | weak trait; 81% the offense's | no beside the opponent |
| A defense's stuff rate | 0.48 | | trait | its last 8 takes 37% of its 10% room |
| Yards before contact allowed (2018+) | 0.29 | | weak trait | its last 8 loses (unpulled enough) |
| Pressure on non-blitz dropbacks | 0.34 | 0.24 | trait | no: apart from blitz, −4.3% |
| Pressure on blitzes (5+ rushers) | 0.46 | 0.19 | state, the scheme's within a season | no |
| How often a defense blitzes | | 0.53 | trait, the scheme's | not tested here (schemes-v2) |
| Pressure on throws at the league's time mix (four bins) | | 0.33 | trait; more consistent than the plain rate on throws (0.25) | +2.1% on throws; ties the plain rate with sacks |
| Pressure with fast pressures dropped | 0.49 | 0.29 | trait, the same as plain | no |
| A rusher's pressures per pass snap (DL, OLB, 150+ pass snaps) | | 0.69 | trait, his | the front's average of them tracks the team's rate (r 0.41) |
| A rusher's sacks per pressure (PFR, 20+ pressures) | | 0.09 (slope 0.10) | noise: pull to the league | the pull wins 42% on next season's sacks |
| A run defender's stops per run snap, and missed tackles per snap | | | not measured here | no: the weakest and the average both tie |
## Line play (line-play's exploration, 2026-11-28)

Team-seasons and team-games, 2016-2024 (yards before contact 2018-2024). The details are in `projects/line-play/EXPLORATION.md` and `explore/`.

| Measure | Split half (a full season) | Season to season | Movers | Predicts | Verdict |
|---|---|---|---|---|---|
| The line's pressure over expected (the defense's habit out) | 0.59 (0.74) | 0.38 | (team) | previous 8 games: +4.5% of next game's squared error | trait, the line's |
| The line's yards before contact a carry | 0.38 (0.55) | 0.44 | (team) | near 0 at the game level | trait, the line's (r −0.03 with its pressure: a second trait) |
| A lineman's ridge plus-minus on pressure | | stayers 0.21 | 0.02 (479) | the five's mean +0.21% beside the line's previous 8 (a tie) | his line's, not his (agrees with F10) |
| The QB's part of the pressure (the same ridge) | | 0.38 | | | trait, his (agrees with H82) |
| Continuity: pair games, snaps of the same five | | | | snaps of the five +0.30% beside the previous 8 | between lines only (H139: no learning within a five) |


## Line play, the build (line-play's build, 2026-11-30)

Team-seasons, the line's own measures, from `projects/line-play/build/consistency.txt`. Split half is odd against even weeks (in brackets: stepped up to a full season); season to season is the same team's next season. Details in `projects/line-play/RESULTS.md`.

| Measure | Seasons | Split half (a full season) | Season to season | Pairs | Predicts | Verdict |
|---|---|---|---|---|---|---|
| Sacks and QB hits over expected (season cells, the defense's habit out) | 2007-2024 | 0.58 (0.73) | 0.48 | 544 | the earlier seasons' target (F308) | trait, the line's |
| Sacks and QB hits over expected, live (last season's cells, the opponent's habit before the game) | 2007-2024 | 0.57 (0.72) | 0.45 | 544 | +2.5% of next game's pressure error (F301) | trait, the line's; **feature candidate** (ships as the pass rating) |
| PFR's pressures over expected, live | 2018-2024 | 0.49 (0.66) | 0.30 | 192 | nothing beside sacks and hits (F302) | trait, weaker |
| Yards before contact over expected, the defense's habit out | 2018-2024 | 0.40 (0.57) | 0.41 | 192 | +2.7% next game, +21.5% next season (F306) | trait, the line's; **feature candidate** (ships as the run rating) |

## Defensive front, the build (dline-play's build, 2026-12-01)

Defense team-seasons, from `projects/dline-play/build/consistency.txt`. Split half is odd against even weeks (in brackets: stepped up to a full season); season to season is the same defense's next season. Details in `projects/dline-play/RESULTS.md`.

| Measure | Seasons | Split half (a full season) | Season to season | Pairs | Predicts | Verdict |
|---|---|---|---|---|---|---|
| Participation's pressure allowed over expected, the offense's habit out (`fpoe`) | 2016-2024 | 0.41 (0.58) | 0.28 | 256 | next game's front rate +1.17%; not the season (F319) | trait, the defense's, weaker than the line's (0.38) |
| Sacks and hits allowed over expected, live, the offense's habit out | 2007-2024 | 0.36 (0.53) | 0.28 | 544 | +1.07% beside the offense on next game's pressure (F313) | trait, the defense's; **feature candidate** (ships in the matchup) |
| PFR's pressures allowed over expected, live | 2018-2024 | 0.24 (0.38) | 0.26 | 192 | nothing beside sacks and hits (F321) | trait, weak |
| Stuffs a designed run over expected, the offense's habit out (`fst`) | 2006-2024 | 0.43 (0.60) | 0.39 | 576 | +17.6% rest of season, +11.8% next season (F317) | trait, the defense's; **feature candidate** (ships as the run rating) |
| Stuffs over expected, live | 2007-2024 | 0.43 (0.61) | 0.33 | 544 | +3.88% next game beside the offense (F317) | trait, the defense's; **feature candidate** |
| Yards before contact allowed over expected, live | 2018-2024 | 0.29 (0.45) | 0.02 | 192 | nothing beside the offense (F321) | within a season only; **noise** across seasons |
## Line play, the CEO's answers (line-play, 2026-12-01)

Team-seasons 2017-2024 (the starter's part needs last season's ridge), the same odd and even weeks split. Details in `projects/line-play/RESULTS.md` ("The CEO's answers").

| Measure | Seasons | Split half (a full season) | Season to season | Pairs | Predicts | Verdict |
|---|---|---|---|---|---|---|
| The line's own pressure over expected (the starter's part out) | 2017-2024 | 0.53 (0.69) | 0.23 (plain pressure on the same seasons: 0.34) | 224 | forecast by the line's window, +1.78% (F325) | trait, the line's; it repeats less once the QB is out |
| Sacks and hits over expected, live, each game's starter's part out | 2017-2024 | 0.55 (0.71) | 0.31 (plain: 0.39) | 224 | loses to the plain window (F325) | trait; a column only (`m_shq`) |

## Defensive front, the CEO's answers (dline-play, 2026-12-01)

Details in `projects/dline-play/RESULTS.md` ("The CEO's answers"). Neither new measure got its own consistency run, and why:

| Measure | Seasons | Split half | Season to season | Pairs | Predicts | Verdict |
|---|---|---|---|---|---|---|
| The CEO's front effect (the front's 8-game residual less its opponents' raw allowed rates, their games not against it) | 2018-2024 | | | | ties the build's adjusted window, fitted (F329) | a variant of the build's adjusted effect (r 0.94), whose consistency is in the build's section above; not measured apart |
| The front's schedule (its last 8 opponents' mean allowed rate) | 2018-2024 | | | | where adjusting helps a little more (F330) | not a trait of the front (it's who the schedule sent); a split, not a feature |
## Player opportunity (player-opportunity's exploration, 2026-11-30)

Player-games played, 2016-2024 (FTN's read 2022-2024). The details are in `projects/player-opportunity/EXPLORATION.md` and `explore/`.

| Measure | Game to game | Split half (a season) | Season to season | Predicts | Verdict |
|---|---|---|---|---|---|
| Designed targets a game (the first read or a designed throw), WR+TE | 0.61 | 0.91 | | beside undesigned, +0.15% of next game's targets | trait |
| Undesigned targets a game (second read, checkdown, scramble drill), WR+TE | 0.29 | 0.73 | | counts 0.82-0.85 of a designed target | trait, weaker |
| Designed and undesigned targets, backs | 0.32 and 0.32 | 0.75 and 0.74 | | no gain apart | trait, no split |
| A team's concentration of designed targets | | 0.77 (copies' best 0.33) | 0.35 | not tested | team trait |
| A team's concentration of undesigned targets | | 0.47 (copies' best 0.29) | 0.19 | not tested | team trait, weaker |
| Opportunities per snap: share of the team's targets over snap share, WR+TE | 0.35 | 0.75 | 0.74 | +0.77% of receiving yards beside participation (yardstick) | trait, the player's |
| Opportunities per snap, backs: targets / carries | 0.25 / 0.70 | 0.65 / 0.93 | 0.70 / 0.85 | +1.16% of rushing yards beside participation (carries) | trait, the player's |
| H148's backcast gap (actual minus a latest-week model's backcast) | not measured | | | the same as share per snap, nothing beside it | (its simpler cousin is the trait) |

## Player opportunity, the build (player-opportunity's build, 2026-11-30)

The build's new measures are mostly forecasts; the two tests where they apply:

| Measure | Consistent? | Predicts | Verdict |
|---|---|---|---|
| Pulled opportunities per snap (targets, carries; recency weight 0.1 and 0.2) | the raw ratio is a trait (the exploration: game to game 0.35 WR+TE, 0.70 backs' carries; season to season 0.74, 0.85) | +0.46% receiving, +1.24% rushing yards beside participation (yardstick); nothing on his own volume beyond participation's snaps (F342) | trait, kept |
| The team's forecast targets and carries (own last 8, the opponent's last 8 allowed) | not measured (a forecast) | +1.91% of players' opportunities beside rung 1 (F341) | shipped |
| The chance he plays, recalibrated on listed rows (I138) | not measured | +0.43% every row, carried by 2022-2024 (F350) | flagged small |
| Rookies' under-forecast (actual minus the shipped forecast) | flat across the season (+0.159 games 1-8, +0.151 after) | not yet (rookie terms tie) | a level, not a drift (F349) |
| Off-bye snap share miss by starter and backup (I220) | 2024's corrections +0.003 and −0.015 of share | ties | noise for a correction (I220 killed) |

## Coaches and calls (night batch N7, 2026-12-01)

Season r is year t against t+1, each trait centred by season, teams resampled (`retro/batches/n7.py`, F385-F389).

| Measure | Project | What it is | Week r | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Shotgun rate (team, regular season) | night batch N7 (I21) | Share of runs and passes from shotgun | | 0.75 coach kept, 0.22 changed (main QB kept) | **trait of the head coach** | Not tested here (schemes-v2 forecasts it) | Coach movers 0.41 |
| No-huddle rate | night batch N7 (I21) | Share of runs and passes without a huddle | | 0.72 coach kept, 0.43 changed | **trait of the head coach** | Not tested here | Coach movers 0.54 |
| Fourth-down go rate over expected | night batch N7 (I21) | Go for it, less the season's rate for the same distance, field position and score bucket | | 0.40 coach kept, 0.00 changed | **trait of the head coach, entirely** | No for the offense's later miss (I88) | N10's list; asked for `game-script` |
| Pass rate over expected (nflverse `pass_oe`) | night batch N7 (I21) | Mean pass over expected on runs and passes | | 0.57 coach kept, 0.38 changed | trait, partly the coach's | Not tested here | The drop ties (+0.18) |
| The defense's part of the faced pass rate over expected and shotgun | night batch N7 (I251) | Each play less the offense's season average, by defense; last 8 games against the next season's first 8 | (within a season: F190) | 0.19 and 0.24 coach kept, 0.01 and 0.09 changed | trait of the coach (or his coordinator) and the season, weak across seasons | Within a season yes (F190) | |
| A defense's box, blitz, rushers, man, two-high over the usual | night batch N7 (I71) | Schemes-v2's charted calls over the league's usual for the look | | 0.47, 0.49, 0.46, 0.53, 0.47 | **trait of the defense** | No on the team yards board (−0.25%) | N10's list |
| A team's play action over expected | night batch N7 (I93) | FTN play action less a situation model's chance | | 0.59 (2022-2024, 64 pairs) | **trait of the offense** | Not tested on a board | N10's list |

## The pre-game replay (game-replay's build, 2026-12-02)

Team-games, regular seasons 2006-2024. Split half: a team-season's odd weeks against its even weeks; season to season: the next season, same team.

| Measure | Split-half r | Season to season r | Verdict | Helps the target? |
|---|---|---|---|---|
| The chances margin (each drive's expected points at its start, team minus opponent) | 0.20 | 0.11 | weak | no: −12.3% against the real margin's last 8; ties beside it and beside Elo (F405) |
| The replay's game-by-game width (its cone on Elo's centre) | — | — | not a team trait: it ties one width for every game (F400) | no (F400) |

## Coaches and calls, second night (night batch N7b, 2026-12-02)

`retro/batches/N7b.md`, `n7b.py`. Rs are teams resampled, 1,000 draws.

| Measure | Split-half r | Season to season r | Verdict | Helps the target? |
|---|---|---|---|---|
| A team's second-half call risk over the league's, leading less trailing by 9+ (the tilt) | +0.12 (odd against even weeks) | +0.05 (+0.08 head coach kept) | noise | not tested (F410) |
| A team's call risk over the league's, previous 16 games (the habit) | — | — (r +0.11 with the next game's risk while leading) | weak | no: win chance −0.7 points, a tie (F409) |
| Blitz pressure rate (pressure on 5+ rushers, over the league's season rate) | — | +0.20 (+0.11 to +0.29) | weak, the team's | not a DC trait (F412) |
| Down-binned tendencies (pass rate over expected, shotgun, no-huddle, deep share, fourth-down go; early downs and third down) | — | 0.25 to 0.62, within 0.05 of pooled (pooled 0.32 to 0.61) | consistent, no better than pooled | forecast part with `play-caller` (F410) |

## VOE, the build (voe's build, 2026-12-06)

From [`voe/RESULTS.md`](voe/RESULTS.md). Season to season, with the share kept by movers.

| Measure | Level | Repeat (season to season) | Movers keep | Verdict |
|---|---|---|---|---|
| Pass-rush value (sacks and hits over the position group) | player | 0.72 (0.68 to 0.75) | 94% | consistent, the player's |
| Run-defense value (tackles for loss over the group) | player | 0.55 (0.45 to 0.63) | 77% | consistent, the player's; **counts sacks, see the next row** |
| Run-defense value, runs only (F1129) | player | 0.27 | movers 0.23, stayers 0.27 | weak |
| Coverage value (passes defended and picks over the group) | player | 0.36 (0.30 to 0.41) | 95% | consistent, the player's; kept though it adds nothing in the sum |
| QB value (smoothed EPA a dropback) | player | 0.40 (0.29 to 0.49) | 2% | consistent, the team's |
| Back value (smoothed EPA a carry, QBs included) | player | 0.47 (0.30 to 0.58) | -9% | consistent, the team's |
| Receiver value (smoothed EPA a target) | player | 0.37 (0.28 to 0.45) | 91% | consistent, mostly the player's |
| Lineman run credit by gap (even) | player | 0.31 | -4% | consistent, the line's |
| Target share over the receiver's usual share, against a defender | player | 0.03 (-0.01 to 0.06) | 18% | noise |
| Targets' zone rate against a defender | player | 0.35 (0.32 to 0.39) | 3% | consistent, mostly the stadium scorer's (F621, D8) |
| The unit term (offensive plus-minus, team sum by snap share) | team | 0.58 (0.50 to 0.64) | QB 70%, RB 87%, WR 77%, TE 81%, OL 93% | consistent (a trait), but last season's team rate in disguise (r 0.87); published, not summed (decision 0076) |
| N9: cross-fitted on/off for rotating players | player | 0.07 at best (EPA) | | noise (F452) |

## Nearest outcomes (night batch N8, 2026-12-06)

From [`retro/batches/N8.md`](retro/batches/N8.md).

| Measure | Level | Repeat (season to season) | Movers | Verdict |
|---|---|---|---|---|
| NGS average separation | player (WR, TE) | 0.58 (stayers) | 0.55 (keep 95%) | consistent, the player's |
| Yards after contact per carry | player (RB) | 0.35 plain; 0.26-0.28 over the per-game expectation | keep about 0.62 | consistent; the expectation lowers it |
| Broken tackles per carry | player (RB) | 0.21 plain, 0.19 over expected | 36 movers: own 0.19, new team's blocking 0.37 | consistent, owner unclear (I503) |
| The line's ridge value (N8b) | team (OL) | 0.16 | keep 12% | weak; the line's |
| The QB's pressure part (N8b) | player (QB) | 0.38 | keep 18% | consistent, the offense's |
| NGS average separation (N8b, again) | player (WR, TE) | 0.57 | keep 94% | consistent, the player's |
| A front's stuffs net of the carrier (N13, dline-play v3) | team (DL) | 0.597 within a season, 0.359 season to season (raw: 0.601, 0.361) | n/a | consistent, the front's (no better than raw) |
| Shotgun rate (N10b, ownership map) | team | season r 0.62 | n/a | consistent; owner: the head coach |
| 11 personnel (N10b, ownership map) | team | season r 0.58 | n/a | consistent; owner: the head coach |
| 21 personnel (N10b, ownership map) | team | season r 0.65 | n/a | consistent; owner: the head coach and offensive coordinator |
| Man rate (defense) (N10b, ownership map) | team | season r 0.53 | n/a | consistent; owner: the head coach |
| Pass EPA, offense (N10b, ownership map) | team | season r 0.41 | n/a | consistent; owner: the head coach |
| Pace over expected (N10b, ownership map) | team | season r 0.54 | n/a | consistent; owner: the offensive coordinator |
| Tempo (N10b, ownership map) | team | season r 0.50 | n/a | consistent; owner: the offensive coordinator |
| Sack rate, offense (N10b, ownership map) | team | season r 0.33 | n/a | consistent; owner: the offensive coordinator |
| Blitz, pass rushers, nickel, two-high (defense) (N10b, ownership map) | team | season r 0.49, 0.46, 0.47, 0.47 | n/a | consistent; owner: the defensive coordinator |
| Scramble rate (N10b, ownership map) | team (QB) | season r 0.57 | n/a | consistent; owner: the QB |
| Time to throw (N10b, ownership map) | team (QB) | season r 0.47 | n/a | consistent; owner: the QB |
| Blitz faced (N10b, ownership map) | team (QB) | season r 0.38 | n/a | consistent; owner: the QB |
| Fourth-down go over expected (N10b, ownership map) | team | season r 0.34 | n/a | consistent; owner: unclear (needs head coach and defensive coordinator both kept; a coordinator term with no football reason, I562, F601) |
| Pistol, heavy, dime, box, no-huddle, series success, pass rate over expected, and 19 others (N10b, ownership map) | team | season r 0.21 to 0.70 | n/a | consistent; owner: no clear owner |
| QB carry share (N10b, ownership map) | player (QB) | season r 0.89 | n/a | consistent; owner: the player (keeps 88% after a move) |
| Average depth, deep share, catch rate, goal share, separation (N10b, ownership map) | player (receiver) | season r 0.89, 0.73, 0.51, 0.42, 0.56 | n/a | consistent; owner: the player |
| Yards after contact, broken tackles (N10b, ownership map) | player (RB) | season r 0.26, 0.25 | n/a | consistent; owner: the player |
| Cushion, yards before contact, QB completion over expected, QB time to throw (N10b, ownership map) | player | season r 0.42, 0.26, 0.46, 0.67 | n/a | consistent; owner: unsettled, leans team |
| A defender's targets over his group's rate a pass snap (N17, I592) | player (DB) | 0.80 season to season (0.57 within corner, free safety, strong safety); movers keep 96% | n/a | consistent, the player's |
| A defender's yards a target over what the throw depth gets (N17, I592) | player (DB) | no real spread between defenders | n/a | noise |
| A team's zone rate faced (D8, I581) | team | 0.41-0.49 season to season; road games only 0.15; a stadium's both defenses 0.68 | n/a | noise as a team trait: the stadium scorer's (F621) |
| A receiver's job value, shipped EPA form (D8, I586) | player (WR) | 0.27; movers keep 22% (−29 to 77) | n/a | weak; doesn't travel (F626) |
| A receiver's depth of target (N18, H193) | player (WR) | stayers 0.68, movers 0.55 (82% kept) | n/a | consistent, his (F640) |
| A receiver's yards-after-catch share (N18, H193) | player (WR) | stayers 0.59, movers 0.44 (75% kept) | n/a | consistent, his (F641) |
| A receiver's touchdown rate a target (N18, H193) | player (WR) | stayers 0.18, movers 0.02 | n/a | noise (F642) |
| A receiver's contested catch rate, FTN (N18, H193) | player (WR) | stayers 0.01, movers 0.11 (2022-2024, few pairs) | n/a | noise (F643) |
| Share of a receiver's targets contested, FTN (N18) | player (WR) | stayers 0.35, movers 0.04 (35 pairs) | n/a | consistent when he stays; owner unclear |
| A QB's depth of target (D10, I670) | player (QB) | stayers 0.42, movers 0.33 (79% kept, 51 pairs) | n/a | consistent, his (F650) |
| A QB's scramble rate (D10, I670) | player (QB) | stayers 0.81, movers 0.83 (102% kept) | n/a | consistent, his (F650) |
| A QB's time to throw (D10, I670) | player (QB) | stayers 0.68, movers 0.16 (23% kept) | n/a | consistent, the offense's (F650) |
| A QB's sack rate a dropback (D10, I670) | player (QB) | stayers 0.48, movers 0.26 (54% kept) | n/a | consistent, owner split (F650) |
| A back's targets a pass snap (D10, I678) | player (RB) | stayers 0.59, movers keep 60% (37 to 83) | n/a | consistent, mostly his (F657) |
| player-style's 17 portable cells (player-style build) | player | stayers, movers and share kept per cell in `player-style/build/sort_walk.csv` (as of 2020 and 2024) | n/a | 7 of 17 still follow on 2021-2024 (F661) |
| roles-archetypes v2's eight codes (PCA, shipped) | player (all positions) | halves r median 0.56 (4 of 6 active codes >= 0.5); 3 of 6 follow movers; player share about 0.46 within position | n/a | consistent, mostly his; carries are the team's match (F681, F683) |
| A room's contract vacancy before the draft (draft-slot) | team room (position group) | season to season r 0.20 (0.14 to 0.27), 1,216 rooms | n/a | weak: rooms turn over; adds little beside the pick (F702) |
| A team's rookie usage above the draft-slot prior (draft-slot) | team | class to class r 0.07 (−0.03 to 0.15); halves of a class 0.05 (−0.04 to 0.14) | n/a | noise: not the team's trait (F706) |

**Coach cards** (coaching-choices' build, 2026-12-13): per head coach and season; week r is odd against even weeks, season r is to the coach's next season (567 pairs), against the best of 19 signal-free copies.

| Measure | Project | What it is | Week r | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Pass rate over expected (coach) | coaching-choices | Calls over the league situation model, downs 1-3 | 0.77 | 0.55 (copies 0.06) | trait | Yes, the policy | Same with the league level removed |
| Readability, pass or run | coaching-choices | Log loss after his own average, less the expected | 0.52 | 0.56 (copies 0.06) | trait | Describes | |
| Go rate (plain) | coaching-choices | Share of fourth downs gone for | 0.34 | 0.53 (copies 0.39) | trait | Yes, the policy | 0.33 with the league level removed |
| Go rate over expected | coaching-choices | Against the situation model | 0.34 | 0.46 (copies 0.12) | trait | Yes | |
| Decision value | coaching-choices | Win chance of his calls over the league's usual, a game | 0.20 | 0.27 (copies 0.09) | weak trait | No (results, tie) | r +0.50 with go over expected |
| Readability, fourth down | coaching-choices | The same on go or kick | 0.06 | 0.12 (copies 0.10) | noise | No | |

## WAR, the build (war's build, 2026-12-14)

Stabilization of each group's reader (player-seasons before 2024): K is the plays at which half the rate is expected to hold; r is between random halves of a season.

| Group | Measure | K (plays) | Split-half r | Verdict |
|---|---|---|---|---|
| QB | EPA a dropback | 244 | 0.45 | trait |
| OL | plus-minus | 326 | 0.50 | trait |
| TE | EPA a touch | 171 | 0.21 | weak trait |
| RB | EPA a touch | 316 | 0.20 | weak trait |
| WR | EPA a touch | 416 | 0.11 | weak trait |
| DL | plus-minus | 798 | 0.21 | weak trait |
| LB | plus-minus | 1,040 | 0.19 | weak trait |
| DB | plus-minus | 1,127 | 0.20 | weak trait |
| DL and LB | hits or sacks a pass snap | 159 | 0.48 | trait |

The line's plus-minus, whose it is (2024 board): 73% of the spread of linemen's values is between teams (teams shuffled: 95th percentile 20%), against 14% for defensive linemen. The team's, not the player's (F745).

A head coach's whole game plan (night batch D12, I784, F842): the share of his snaps in personnel 11 repeats at r +0.54 and in shotgun at +0.75 (surprise over what the league would call, 2019-2024, 126 season pairs; signal-free copies' best +0.18 and +0.16); motion +0.41 and play action +0.50 on 25 pairs. The coach's, not the team's: with the same coach.

## Night batch D11 (2026-12-17)

Season to season, no week-to-week or interval computed. A tight end's pass-catching score (targets and receiving yards among tight ends) repeats at r +0.73 (437 pairs): a trait. A receiving room's own niche overlap (how alike its returning receivers are used) repeats at r +0.11 (220 team pairs): noise (I735).

## Night batch N27 (2026-12-22): H260's 18 over-expected stats

Each play's outcome less the expectation from the situation before the snap (expectation-audit's walk-forward trees, 2009-2024), per owner-season with 50+ plays, the season's league mean taken out ([`retro/batches/n27_h260.py`](retro/batches/n27_h260.py)). None of the 18 was here before in this form; related measures over other expectations are above. "Yardstick" is expectation-audit's reading: does its past, play level, add to the next game's yards.

| Measure (over expected, per play) | Owner | Week r (90% low) | Season r (90%) | Players who changed teams (pairs) | Verdict | Helps the yardstick? |
|---|---|---|---|---|---|---|
| Rush yards | runner | 0.24 (0.20–) | 0.18 (0.12 to 0.24) | +0.02 (138) | trait | No |
| Stuffed-run rate | runner | 0.15 (0.10–) | 0.21 (0.16 to 0.27) | +0.17 (138) | trait | No |
| 10+ yard run rate | runner | 0.28 (0.24–) | 0.25 (0.20 to 0.31) | +0.03 (138) | trait | No |
| Run success rate | runner | 0.25 (0.21–) | 0.30 (0.24 to 0.35) | +0.01 (138) | trait | No |
| Run first-down rate | runner | 0.24 (0.20–) | 0.32 (0.27 to 0.37) | -0.07 (138) | trait | No |
| Run touchdown rate | runner | 0.14 (0.10–) | 0.20 (0.14 to 0.25) | +0.07 (138) | trait | No |
| Pressure (hit or sack) rate | QB | 0.37 (0.32–) | 0.50 (0.45 to 0.55) | +0.32 (114) | trait | No |
| Sack rate | QB | 0.22 (0.16–) | 0.39 (0.33 to 0.45) | +0.26 (114) | trait | No |
| Dropback yards | QB | 0.32 (0.27–) | 0.41 (0.35 to 0.47) | +0.21 (114) | trait | Yes |
| 20+ yard pass rate | QB | 0.20 (0.14–) | 0.18 (0.11 to 0.25) | +0.10 (114) | trait | No |
| Dropback success rate | QB | 0.33 (0.28–) | 0.49 (0.44 to 0.55) | +0.33 (114) | trait | Yes |
| Dropback first-down rate | QB | 0.33 (0.28–) | 0.44 (0.39 to 0.50) | +0.22 (114) | trait | Yes |
| Dropback touchdown rate | QB | 0.03 (-0.03–) | 0.11 (0.04 to 0.18) | +0.10 (114) | noise | No |
| Depth of target | receiver | 0.89 (0.89–) | 0.91 (0.90 to 0.91) | +0.86 (209) | trait | No |
| Completion rate | receiver | 0.48 (0.45–) | 0.57 (0.54 to 0.60) | +0.44 (209) | trait | No |
| Yards after the catch | receiver | 0.61 (0.58–) | 0.71 (0.67 to 0.73) | +0.54 (83) | trait | No |
| Penalty rate | team | 0.21 (0.14–) | 0.18 (0.11 to 0.25) | n/a | trait | No |
| Pass rate (called dropback) | team | 0.83 (0.80–) | 0.52 (0.46 to 0.57) | n/a | trait | No |

## The scrimmages (2026-12-22 and 2026-12-23)

Scrimmage 1's rows are 2016-2024, scrimmage 2's 2016-2022, scrimmage 3's as marked. Detail: F986-F1015 in [FINDINGS.md](FINDINGS.md).

| Measure | Level | Repeats | When he moves | Verdict | From |
|---|---|---|---|---|---|
| QB lift, yards a target | QB, on his receivers | +0.57 a yard of gap (+0.31 to +0.84) | that is the measure: 323 receivers | trait (his, his play-caller's and his line's together) | F986 |
| QB lift, yards a passing snap | QB, on his receivers | +0.07 (-0.23 to +0.38) | 418 receivers | not shown | F987 |
| How evenly a QB spreads the ball | QB | +0.36 (+0.22 to +0.48) | not measured | trait | F990 |
| Yards gained / allowed, within a season | team offense / defense | 0.57 / 0.39 | n/a | trait, the offense's more | F992 |
| Separation (openness), on throws he got | receiver | see movers | +0.43 (+0.27 to +0.59), 65 movers | trait | F995 |
| Openness beyond his targets | receiver | +0.62 | not measured | repeats, but the data can't see an open man not thrown to | F996 |
| Yards against zone minus against man | receiver, tight end | +0.23 (+0.10 to +0.35) | unclear (31 movers) | weak trait | F1000 |
| Mean points added a target, pulled to average (2018-2022) | receiver | not measured | +0.19 (+0.12 to +0.26), 508 pairs | weak trait | F1011 |
| The same, interceptions out | receiver | not measured | +0.31 (+0.24 to +0.39) | trait | F1011 |
| The same, capped at -2 and +3.5 | receiver | not measured | +0.29 (+0.22 to +0.36) | trait | F1011 |
| Yards over situation a target | receiver | not measured | +0.32 (+0.25 to +0.40) | trait | F1011 |
| Open catches: catchable and uncontested (2022-2024) | receiver | +0.17 (+0.07 to +0.26), stayers | -0.04 (-0.29 to +0.23), 58 movers | weak, not shown to travel | F1014 |
| Open throws allowed (2022-2024) | team defense | +0.04 (-0.16 to +0.20) | n/a | noise | F1014 |
| Uncatchable throws (2022-2024) | receiver | +0.18 (+0.05 to +0.32), stayers | +0.10 (-0.13 to +0.36), 58 movers | weak | F1015 |
| Uncatchable throws (2022-2024) | QB | +0.24 (-0.17 to +0.63), stayers | +0.55 (-0.12 to +1.50), 12 movers | unclear here; his by F186 | F1015 |

## Changing teams (H343 to H346, 2026-12-25)

Last season against this one, centered on position and season. Receivers 2016-2024, 30+ targets; pass rushers 2018-2024, 150+ pass-play snaps. "Kept" is movers over stayers. Detail: F1120-F1123.

| Measure | Player | Stayers | Movers (90%) | Kept | Moves |
|---|---|---|---|---|---|
| Target share | WR, TE | 0.73 | 0.59 (0.49 to 0.67) | 81% | 174 |
| Depth of target | WR, TE | 0.69 | 0.51 (0.40 to 0.61) | 74% | 174 |
| Share of receiving yards | WR, TE | 0.67 | 0.51 (0.40 to 0.60) | 76% | 174 |
| Yards per route run | WR, TE | 0.56 | 0.38 (0.25 to 0.49) | 68% | 174 |
| Separation | WR, TE | 0.37 | 0.36 (0.23 to 0.48) | 97% | 172 |
| Yards per catch | WR, TE | 0.43 | 0.35 (0.23 to 0.47) | 82% | 174 |
| Screen share | WR, TE | 0.58 | 0.24 (-0.09 to 0.60) | 42% | 44 |
| Catch rate | WR, TE | 0.41 | 0.23 (0.12 to 0.34) | 57% | 174 |
| Drop share | WR, TE | 0.25 | 0.17 (0.05 to 0.29) | 69% | 125 |
| 20+ yard catch rate | WR, TE | 0.24 | 0.15 (0.03 to 0.26) | 59% | 174 |
| Yards per target | WR, TE | 0.28 | 0.14 (0.02 to 0.26) | 52% | 174 |
| Cushion | WR, TE | 0.33 | 0.11 (-0.03 to 0.23) | 32% | 172 |
| Share of team's pass-play snaps | DL, rushing OLB | 0.73 | 0.53 (0.44 to 0.61) | 73% | 234 |
| Tackles | DL, rushing OLB | 0.46 | 0.41 (0.28 to 0.52) | 90% | 234 |
| Pressure rate | DL, rushing OLB | 0.57 | 0.34 (0.24 to 0.44) | 59% | 234 |
| QB hit rate | DL, rushing OLB | 0.51 | 0.32 (0.22 to 0.41) | 63% | 234 |
| How often he rushes | DL, rushing OLB | 0.25 | 0.29 (0.15 to 0.41) | 115% | 234 |
| Time to throw | DL, rushing OLB | 0.31 | 0.19 (0.07 to 0.30) | 61% | 234 |
| Tackles for loss | DL, rushing OLB | 0.29 | 0.18 (0.06 to 0.29) | 62% | 234 |
| Sacks | DL, rushing OLB | 0.28 | 0.13 (0.01 to 0.23) | 45% | 234 |

## Night batch N29 (2026-12-26)

Week r is odd against even weeks, season r is season to season ([`retro/batches/N29.md`](retro/batches/N29.md), `n29_consistency.py` and the tests' scripts).

| Measure | Level | Repeats | When he moves | Verdict | From |
|---|---|---|---|---|---|
| Deep share against the blitz (over the season's share) | QB | week +0.16 (+0.06 to +0.25), season +0.06 (-0.06 to +0.18) | +0.05 over expected (-0.24 to +0.30), 27 team changes | state | F1260 |
| Deep share against the blitz | team offense | week +0.14, season +0.09 (-0.01 to +0.19) | n/a | state | F1260 |
| Yards after a short catch over expected | receiver | week +0.18, season +0.30 per game-means, +0.37 on season values | +0.33 (+0.19 to +0.47), 166 movers | trait | F1265 |
| Designed share of targets (screen, play action, motion, behind the line) | receiver | week +0.60, season +0.61 | +0.50 (+0.28 to +0.69), 44 movers | trait, partly the offense's | F1266 |
| Scheme score (designed share beyond depth and position) | receiver | season +0.49 (+0.37 to +0.59) | +0.11 (-0.16 to +0.34), 44 movers | the offense's | F1266 |
| Separation beyond depth and position | receiver | season +0.41 (+0.32 to +0.49) | +0.40 (+0.25 to +0.55), 107 movers | trait | F1266 |
| Drops per catchable uncontested ball (2022-2024) | receiver | week +0.04, season +0.10 (-0.02 to +0.22) | -0.03 (-0.26 to +0.18) | noise (PFR's longer series repeats +0.16) | F1263 |
| The same, thrown by him | QB | week +0.05, season -0.14 (-0.38 to +0.11) | n/a | noise | F1264 |
## The run page's tests (2026-12-26)

| Measure | Project | What it is | Week r (90%) | Season r | Verdict | Helps its target? | Note |
|---|---|---|---|---|---|---|---|
| Vision | run page's tests (H338) | a back's yards before contact a carry minus his teammate backs' | 0.18 (0.09 to 0.26) | 0.12 (low end 0.002) | trait, weak | No clear gain | not shown to follow him; [`RP.md`](retro/batches/RP.md) |
| Balance | run page's tests (H338) | broken tackles and yards after contact a carry, standardized | 0.17 (0.08 to 0.25) | 0.26 | trait | No clear gain | follows him to a new team; [`RP.md`](retro/batches/RP.md) |
| Line shortfall | run page's tests (H337) | average quality of the five linemen minus the worst man's | 0.96 | 0.36 | trait | No (next game's stuff rate) | mostly the same men starting; [`RP.md`](retro/batches/RP.md) |
| Tight end's share of designed runs on the field | run page's tests (H330) | per game | 0.84 (low end 0.82) | 0.58 | trait | Not tested | input to the two-way label; [`RP.md`](retro/batches/RP.md) |
| Tight end's share of dropbacks on the field | run page's tests (H330) | per game | 0.93 (low end 0.92) | 0.69 | trait | Not tested | [`RP.md`](retro/batches/RP.md) |
| Tight end's targets a dropback on the field | run page's tests (H330) | games with 5+ dropbacks | 0.48 (low end 0.44) | 0.53 | trait | Not tested | [`RP.md`](retro/batches/RP.md) |
| Opening-drive edge | night batch D14 (I1077) | EPA over down, distance and field expectation on the first two drives minus the rest | 0.00 (-0.05 to 0.06) | 0.02 | noise | Not tested | [`D14.md`](retro/batches/D14.md) |
| Catches over expected minus teammates' | night batch D14 (I1075) | a receiver's, minus his quarterback's other 40+ target receivers' | not measured | 0.11 (with a new QB; raw 0.19) | weaker than the raw number | No | player measure; [`D14.md`](retro/batches/D14.md) |
| Own on/off pressure gap | shifts (I1273) | a lineman's pressure with him off minus on, same game | not measured | 0.02 (-0.04 to 0.08) | noise from season to season | No (F1193) | player measure; one season's error is about as big as the spread between men |

## Quarterback fit (2026-12-28)

Season's mean taken out, sneaks left out ([`war/qb_fit/TESTS.md`](war/qb_fit/TESTS.md)).

| Measure | Level | Repeats | When the caller or QB changes | Verdict | From |
|---|---|---|---|---|---|
| Designed QB runs, share of plays inside the 20 | team offense | week +0.66 (0.60 to 0.71), season +0.49 (0.41 to 0.57) | same QB, new caller +0.49; same caller, new QB -0.06 | trait, the quarterback's | F1591 |
| Designed QB runs, share of all plays | team offense | week +0.90 (0.89 to 0.92), season +0.66 (0.60 to 0.72) | same QB, new caller +0.53; same caller, new QB -0.01 | trait, the quarterback's | F1591 |
## More data (2026-12-28)
| Pressure rate faced, filled | more-data (I1549) | a quarterback's guessed pressured share of dropbacks, 2016-2019 (150+) | not measured | 0.53 (85 pairs; true rate 0.33) | trait | Can't see | [`more-data/RESULTS.md`](more-data/RESULTS.md) |
| Pressure rate made, filled | more-data (I1549) | a team's guessed pressured share of opponents' dropbacks, 2016-2019 | not measured | 0.39 (96 pairs; true rate 0.38) | trait | Can't see | [`more-data/RESULTS.md`](more-data/RESULTS.md) |
| Hits plus sacks a dropback, faced | more-data (I1549) | the plain count beside it | not measured | 0.47 | trait | Baseline | [`more-data/RESULTS.md`](more-data/RESULTS.md) |
| Hits plus sacks a dropback, made | more-data (I1549) | the plain count beside it | not measured | 0.35 | trait | Baseline | [`more-data/RESULTS.md`](more-data/RESULTS.md) |
Whose trait is it, college beside NFL (movers' year-to-year link / stayers'; standardized within season, level and position).
College movers keep less in receiving and defense and about the same in rushing share; one measurement, not tested (F1623).
| Stat | College movers / stayers | NFL movers / stayers |
|---|---|---|
| Carry share | 0.22 / 0.44 | 0.26 / 0.54 |
| Catch share | 0.09 / 0.48 | 0.29 / 0.52 |
| Receiving yard share | 0.02 / 0.47 | 0.30 / 0.50 |
| Yards per catch | 0.07 / 0.41 | 0.26 / 0.38 |
| Yards per carry | 0.30 / 0.44 | 0.04 / 0.18 |
| Completion % | 0.09 / 0.49 | 0.27 / 0.52 |
| Tackle share | 0.24 / 0.44 | 0.36 / 0.43 |
| Tackles-for-loss share | 0.16 / 0.35 | 0.26 / 0.39 |
| Sack share | 0.14 / 0.30 | 0.43 / 0.46 |
| Passes-defended share | 0.13 / 0.29 | 0.32 / 0.40 |
**Outcome-distributions measures** (exploration, 2026-12-21): per **player**. Week r is the split-half within a player-season, season r his next season. 90% intervals resample players' seasons.
| Script hedge size, WR and TE | outcome-distributions (H279) | How much more his efficiency than his targets rises as his team plays better | -0.01 (-0.04 to 0.03) | 0.06 (0.00 to 0.11) | noise | No: -0.01% of the range score | True of the average receiver, owned by none; backs 0.02 and -0.04 |
| Miss size, WR | outcome-distributions | His miss from the projection divided by the width of his range | 0.29 (0.22 to 0.36) | 0.20 (0.08 to 0.32) | trait | No: past spread doesn't improve his range (I996) | RB 0.26 (0.17 to 0.35), next season 0.19 (-0.00 to 0.36); QB 0.28 (0.06 to 0.46), 0.13 (-0.26 to 0.42) |
| Miss size, TE | outcome-distributions | The same | 0.02 (-0.09 to 0.12) | 0.07 (-0.08 to 0.23) | noise | Not tested apart | |
| Pay's lift over aging | team-capital v1 | pay-aware snap share minus aging's, per veteran | not measured | 0.49 | trait, moderate | Yes (+3.3%) | player measure; [`RESULTS.md`](team-capital/RESULTS.md) |
| Price surprise, player | team-capital v1 | what he was paid minus the fair price, his next deal against his last | not measured | 0.31 | trait, weak | Not tested | player measure; few players sign twice running; [`RESULTS.md`](team-capital/RESULTS.md) |
| Price surprise, team | team-capital v1 | a team's average surprise on its deals | not measured | 0.01 | noise | Not tested | no team overpays or underpays year after year; [`RESULTS.md`](team-capital/RESULTS.md) |
## Who calls the plays (play-caller's exploration, 2026-12-17)
Team-season calls over a situation model fit on earlier seasons only, neutral snaps (win chance 20% to 80%, more than 2 minutes left in the half); fourth downs all. Scripts in `play-caller/explore/`. Several re-cut schemes-v2 and coaching-choices measures.
| Neutral pass rate over expected | play-caller | Offense | 0.68 (0.64–0.71) | 0.45 | trait | Input to the attribution | |
| Neutral readability | play-caller | Offense: the log-loss surprise of pass or run after the team's own average | 0.48 (0.43–0.53) | 0.38 (0.32–0.43) | trait | Input | Season-to-season r, not week to week, is the second column |
| Shotgun over expected, neutral | play-caller | Offense, 2007 on | 0.93 (0.92–0.94) | 0.63 | trait | Input | |
| No-huddle over expected, neutral | play-caller | Offense, 2007 on | 0.89 (0.88–0.90) | 0.53 | trait | Input | |
| Fourth-down go rate over expected | play-caller | Offense | 0.31 (0.26–0.37) | 0.41 | trait | Input | |
| Blitz rate (5+ rushers) over expected | play-caller | Defense, neutral dropbacks, 2017 on | 0.66 (0.59–0.71) | 0.42 | trait | Yes: the coordinator's history beats the head coach's | Carry 0.67 with head coach and DC kept, 0.17 with a new DC (I892) |
| Box count over expected | play-caller | Defense, neutral, 2017 on | 0.77 (0.72–0.81) | 0.41 | trait | Input | Carry 0.56 kept, 0.42 with a new DC |
| Pass rate faced over expected | play-caller | Defense: what offenses choose against it | 0.28 (0.22–0.33) | 0.23 | trait | Yes, on defense (F391) | Carry 0.27 kept, -0.01 with a new DC |
## The market's second look (market's exploration, 2026-12-08)
| A referee's penalties a game, against the league that season (I685) | referee | r +0.30 (283 referee pairs, 8+ games each, 2006-2024) | n/a | consistent, a referee's trait; adds nothing to the closing total (−0.09 points a sd, a tie) |
| A referee's home-minus-away penalty yards a game (I685) | referee | r +0.04 | n/a | noise |
| A team's margin beyond the closing spread, odd weeks against even (market's first look) | team | r −0.015 within a season (829 team-seasons) | n/a | noise |

## One pass-rush rating (war/pass_rush_pair, 2026-12-29)

| Measure | Level | Season to season (movers, stayers) | Week to week | Verdict |
|---|---|---|---|---|
| VOE and WAR pass-rush pair, weighted on past seasons (I1674) | player (DL, edge) | r 0.35, 0.56 (212, 632 pairs, 2018-2023) | n/a (a season rating) | consistent; no better than VOE (0.35, 0.55) or WAR (0.34, 0.57) alone |
| Plain pass-rush stats: pulled pressure and hit rates a pass snap, half each | player (DL, edge) | r 0.46, 0.62 | n/a here (F1122) | consistent; the steadiest of the four |
| Offense pass rate over expected, by staff change (play-caller, F2043) | team (offense) | r 0.50 both kept, 0.53 new OC, 0.14 new head coach (258, 97, 120 pairs, 2006-2024) | n/a here | follows the head coach |
| Offense readability, by staff change (play-caller, F2043) | team (offense) | r 0.55, 0.24, 0.17 (same pairs) | n/a here | falls with either change; the two changes tie |

## Position ambiguity (batch N19, 2026-12-31)

| Measure | Level | Season to season | Week to week | Verdict |
|---|---|---|---|---|
| Position ambiguity: 1 minus the chance his usage gives his listed position | player | r 0.33 (all), movers 0.33, stayers 0.42 | n/a (a season measure) | consistent |
| Team offense's position ambiguity, same coordinator | team | r 0.53 (103 pairs; 0.04 after a new coordinator) | n/a | consistent, partly personnel; the spread beyond chance is two team-seasons |
| Team defense's position ambiguity, same coordinator | team | r 0.28 (117 pairs; 0.19 after a new one) | n/a | repeats a little; teams don't differ more than chance (safeties and corners offset) |

## scorekeeper: a stadium's lean on a charted column (2026-12-31)

| Measure | Level | Season to season (movers, stayers) | Week to week | Verdict |
|---|---|---|---|---|
| Lean on run middle, run end, assisted tackles, pass middle | stadium-season | 0.84, 0.81, 0.75, 0.70 (2006-2024) | n/a (a season measure) | a trait of the stadium |
| Lean on QB hits, passes defensed, receivers named | stadium-season | 0.25, 0.16, 0.28 | n/a | mostly noise |
