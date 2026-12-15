# WAR: first look (2026-12-14)

> Script [`explore/first_look.py`](explore/first_look.py), output [`explore/first_look.txt`](explore/first_look.txt). Pass rules were written in `HUNCHES.md` before the run. Regular seasons 2016-2024, 295,306 pass and run plays with all 22 players known; the 2025 vault stays closed.

**What ran:** way (b) of the brief, a shrunk plus-minus over all 22 players. Each play's EPA is fit on who was on the field, one season at a time. Offense and defense are separate columns, so a player is credited beyond his teammates and against the eleven he faced: the CEO's two deltas in one fit. Way (a) (VOE's job values plus a team effect) and way (c) (Shapley values, neural nets) wait for the second look.

## Verdict: go, but this design is not the value

There is signal: every group's value repeats above shuffled copies, and missing starters cost their teams in the direction the values say. **But the plus-minus can't separate a player from the teammates he always plays with.** Four results say so together:

1. **W37's planted check caught it on its first use.** A fake +0.05 EPA a play given to 40 offensive players comes back at **2%** of its size at the shrinkage that predicts plays best (lambda 10,000), and only 19% at the lightest shrinkage tried (100). The credit leaks onto teammates.
2. **The leaderboards are team lists.** 2023's top five per group: six 49ers on offense (Purdy, Kittle, Aiyuk, Deebo Samuel and two linemen), seven Ravens on defense. Football sanity (rule h): **flagged, not shippable.**
3. **Nothing follows a mover** (H226: 0 of 8 groups). Stayers repeat, movers keep 11-43%. A value that lives in the team repeats only while the team does.
4. **Absences say the sizes are about 4 times too small** (H229: slope +3.76, 90% +2.52 to +5.00). The direction is right; the scale is shrunk, as the planted check said.

**The headline as it stands:** the best QB is worth +11 points over replacement a season (0.3 wins, at 35.5 points a win). A starting QB's matched absence costs about 3 points a game (F633), about 50 a season. So the shrinkage takes off roughly four fifths, the same factor the absences give.

## The noise ceiling

- **A team's next season:** last season's margin explains 18% of it (r +0.42); offense EPA a play 15% (+0.39); defense 6% (+0.25). The room any roster sum works in is small, and defense's is smaller.
- **A player's value, split halves** (odd weeks against even), as a full-season repeat: offense +0.57 to +0.71; defense +0.31 to +0.34. Offense's halves share the same team, so its number is inflated by the leak above.
- **The stabilization point K** (plays at which a value is half signal; the reliability grade is plays / (plays + K)): QB 309, RB 311, WR 354, OL 327, TE 371; DL 1,086, LB 1,209, DB 1,334. A defender needs about two seasons of plays for his number to be half his own. The offense's K is flattered by the shared team, so these grades are upper bounds until the leak is fixed.

## The hunches (proposed verdicts; under W39 each closes as proposed after the CEO's next reply unless the CEO objects)

| Hunch | The CEO | Claude | Result | Proposed verdict |
|---|---|---|---|---|
| H226 more positions carry, and the sum forecasts the team | 40% | 20% | **0 of 8 groups carry** (repeats +0.15 to +0.45 beat copies; movers keep -11% to 43%, none half); the sum's forecast below | **failed** |
| H227 value is shared, so starters beat their backups | 20% | 30% | Starter above backup in **56%** of 11,750 pairs (55% to 56%); shuffled labels 55%. The "shared" half looks real (point 3 above) | **failed** as worded (the shared part real) |
| H228 bottom-up beats last season's team rate | 20% | 70% | Margin **+1.0%** (-3.0 to +4.7), offense +1.7% (-6.1 to +9.0), defense -2.3% (-9.2 to +3.9). VOE's credited jobs did +9.00% on the same kind of test (F440), so this design, not the idea, loses | **failed** (for this design) |
| H229 absences confirm the values | 30% | 25% | Slope **+3.76** (+2.52 to +5.00); without QBs +2.94; defense +3.42. Right direction, 4 times the size | **failed** by its size rule; real in part (direction) |
| H230 the four pairs add | 10% | 12% | Backs x the line **+0.0024%** of a play's squared error (lower bound just above zero; copies' best +0.0018%); the other three no | **held by its letter, flagged**: one of four tries, a speck (the groups' own values explain 0.14% of a play) |
| H231 every group adds to wins | 50% | 10% | **1 of 8** (DB +180 points a game per EPA a play, +67 to +296) | **failed** |

**Specialists, the gut check:** a kicker's points over expected repeat r +0.11 a season, a punter's +0.21; last season's kicker adds +0.06 a point to next season's margin (-1.27 to +1.38). No sign of overfitting, but the kick sample can't check much yet.

## What went against the frame

The frame (alpha and beta: most of a result is the team's, WAR is the small alpha) held for the team's share. **Against it: defenders' alpha didn't travel** (DB movers kept 11%, DL 43%, LB 31%), where VOE's job values follow defenders (F441: pass rush kept 94%). The difference is the design: VOE credits a defender for the plays he made (tackles, pressures) against his position group; the plus-minus credits him for everything that happened while he was on the field. **The credited job is the better base.**

## The second look (proposed; the CEO decides the direction)

New ideas, each homed in war's second look (odds in `IDEAS.md`):
- **I792, VOE's job values as the plus-minus's prior** (basketball's standard fix: a box-score prior keeps teammates apart).
- **I793, the absence-calibrated scale:** the matched-absence slope sets each group's size, then checked on held-out seasons.
- **I794, three seasons pooled** with a player's movers as the only thing separating him from his teammates (F443: pooling made VOE's offense carry).

The CEO's neural nets and stronger causal designs fit here too: Shapley values over a team model of who's on the field, and unannounced absences (F590) as the knockout that teams couldn't plan for.

---

# WAR: second look (2026-12-14)

> Scripts [`explore/second_look.py`](explore/second_look.py) (output [`.txt`](explore/second_look.txt)), [`explore/net_look.py`](explore/net_look.py) (output [`.txt`](explore/net_look.txt)), shared pieces in [`explore/common.py`](explore/common.py). The plan and each check's expected result were committed before the run (8899b51, `BRIEF.md`). Two crashes on the way (a column type in the injury files, a renamed argument in the net library) were fixed and rerun; no result was seen before them.

## WAR v0: VOE's credited jobs plus a share of the unit

**The leaderboard passes the football read now** (2023): QBs Allen +179 points, Mahomes +173, Prescott +160; receivers Lamb +102, Hill +91; tight ends Kelce +58, Kittle +52; McCaffrey +59; Watt +40, Garrett and Crosby +29; Hamilton +24. Linemen top out at +9: their WAR is only their share of the unit.

**But its sizes are too large as team impact.** Three designs say so:

| Design | Points lost per point of WAR | Reads |
|---|---|---|
| The books: credited jobs against the team's own EPA | 0.57 on offense, 2.11 on defense | Offense's credit is too big, defense's too small |
| A starter out (all positions) | **0.21** (+0.06 to +0.39) | About a fifth |
| A QB change (60 team-seasons) | 0.04 (-0.06 to +0.27) | A new QB barely moves the offense by the values (F442 again) |

**And the absence design itself leaks (check 5).** With each absence moved to the game before, which the player played, the slope is still **+0.12** (+0.05 to +0.25), more than half the real one. Part of what absences measure is the team's form around an absence, not the missing player. Every absence result in PCF (F633 included) should be read against this placebo from now on.

**Does the unit share help?** No: WAR v0's roster sums forecast slightly worse than the credited jobs alone (margin -2.0%, -4.9 to +0.6). The unit share is real accounting, and for forecasting it is noise.

**F440 doesn't reproduce in a pregame version.** With a week-1 roster and last season's playing time, VOE's own values tie last season's team rate (offense +2.3%, -2.7 to +7.0; margin -0.2%). F440's +9.00% weights each player by his actual share of next season's plays. Which difference carries the gap isn't checked; F440's row now says so.

## Carry, done honestly

The first version of this table compared pooled values in back-to-back seasons, which share two of their three seasons, so their repeat was inflated (8 of 8 for the three-season plus-minus). **With no shared seasons (s against s+3):**

| Values | Groups that carry | Notes |
|---|---|---|
| The plain plus-minus (first look) | 2 of 8 | |
| VOE credited only | 6 of 8 | Not OL, not TE (kept 48%) |
| WAR v0 | 6 of 8 | The same: the unit share doesn't carry |
| I792, VOE as the plus-minus's prior | 6 of 8 | Identical to VOE: the data barely moves the prior |
| I794, three seasons pooled | 5 of 8 | **The first value where linemen carry** (r +0.25, movers kept 104%) |

## The ten checks

| # | Check | Expected | Result | Read |
|---|---|---|---|---|
| 1 | Fake league | Under 20% of sizes back; a prior roughly doubles the rank | One season: **1-9% of sizes**, rank r -0.0 to +0.46. Lambda 300: sizes 16-87% but WR negative. Three seasons: 3-10%, rank +0.13 to +0.62. **A prior as noisy as the truth: 94-128% of sizes, rank +0.68 to +0.80** | As expected. The plus-minus can rank a little and can't size; a good prior fixes both, so the prior is what matters |
| 2 | Planted QB x receivers interaction | Found only when large | Missed at 0.005, 0.01, 0.02 EPA per sd squared; **found at 0.05** (+0.09%, +0.06 to +0.13) | H230's "no" only rules out large interactions; the test is blind to small ones |
| 3 | Planted team effect | The plus-minus hands it to players | Players absorb **37%** of it (plain and with the prior) | A third of any team effect turns into player value |
| 4 | Wrong side | A tie | Ties everywhere (-0.02 to +0.06 sd per sd, every interval spans zero) | Passes: the values don't carry the other unit |
| 5 | Fake dates for absences | Near zero | **+0.12 (+0.05 to +0.25)**, real +0.21 | **Fails: absences partly measure form** |
| 6 | Known truths | QBs on top; a QB change moves the offense | QBs **17.6 of each season's top 20**; a QB change: +0.04 (-0.06 to +0.27) | QB spread right; the QB-change truth doesn't show |
| 7 | The books | Credited jobs about half of offense | **75% of offense** (slope 0.57), **49% of defense** (slope 2.11); the plain plus-minus adds up to 41% of its team | Offense's credit is too big, defense's too small |
| 8 | Two designs agree | Overlap | QB absences +0.13 (-0.03 to +0.45), QB changes +0.04 (-0.06 to +0.27): **overlap, both near zero** | They agree that QB values are far too large as team impact |
| 9 | Unannounced against announced | Unannounced costs more | Announced +0.29 (+0.13 to +0.64), unannounced +0.16 (-0.01 to +0.43) | The opposite of expected, inside the noise; F590's lineman result doesn't generalize |
| 10 | Specialists | Small, no kicker on top | Kickers K = 138 kicks, top shrunk +8 points a season; punters +6.5; none near a top QB (+213) | Passes |

## H232 and the net (I795, I796)

**H232 fails** (proposed; closes under W39 unless the CEO objects): against the best shuffled copy the net is -0.23% on EPA (-0.44 to -0.06) and +0.005% on success (-0.11 to +0.10), against the CEO's 2.5% bar. The CEO 10%, Claude 2%.

- **I795 held on success:** real values beat all 19 shuffled copies, +0.25% of log loss (+0.15 to +0.34). On EPA they beat the copies' mean (+0.40%) but not every copy: one net's random start matters as much as the values.
- **The catch:** adding the values, real or shuffled, makes the net **worse** than the net on the situation alone (-0.42% EPA, -0.27% success). Eight more inputs cost more than they bring.
- **Importance:** receivers' values matter most on both outcomes (+0.12% EPA, +0.19% success when shuffled); the QB's less than expected (+0.04%, +0.06%).
- **I796 killed in substance:** the net beats a logistic model on success only because the situation is curved; on EPA the linear model wins (-0.48%).

## What this look says

1. **VOE's credited values rank players well and carry for 6 of 8 groups, but their sizes aren't team impact.** Three designs put a point of WAR at 0.04 to 0.57 points to the team.
2. **The tools that check sizes are weaker than we thought:** absences leak form (check 5), the plus-minus leaks team effects onto players (check 3, 37%), and interaction tests are blind below 0.05 EPA per sd squared (check 2).
3. **Linemen and tight ends are where VOE stops:** the unit share doesn't carry, and only the pooled plus-minus gives linemen a value that follows them.
4. **The prior is what matters** (check 1): a plus-minus with a good prior recovers sizes; VOE isn't a good enough prior to move it.

---

# WAR: third look, the joint latent-ability model (2026-12-14)

> Scripts [`explore/latent.py`](explore/latent.py) (the model), [`explore/elo.py`](explore/elo.py) (I802), [`explore/third_look.py`](explore/third_look.py) (output [`.txt`](explore/third_look.txt)), [`explore/third_look_tuning.py`](explore/third_look_tuning.py) ([`.txt`](explore/third_look_tuning.txt)) and [`explore/third_look_extra.py`](explore/third_look_extra.py) ([`.txt`](explore/third_look_extra.txt)). The plan, the technical calls and each check's expected result were committed before the run (94ce6ed).

## What changed from the plan, and why (all before any check's result)

1. **The model's scale was degenerate as planned.** With free loadings and abilities N(0, 1), the fit made the loadings large and the abilities small, which weakens the prior to almost nothing: a 2023 smoke test put centers at +480 points. Fixed by giving each group's loadings length one and the abilities a prior sd chosen on held-out weeks. Each group's average ability now lives in the baseline, and the personnel (how many of each group are on the field) entered the situation.
2. **The team terms' prior went from 0.3 to 1.0.** A looser control takes more of the team.
3. **The prior was chosen against a fitted model with no players** (2022-2023, fit on odd weeks, scored on even). This is the look's first result.
4. **A fault in the flag points** (a group with no flag record in a half-season blanked every flag value) broke H233 and H234's split halves in the main run. They were rerun after the fix in `third_look_extra.py`; nothing else used the halves.

## The headline: player abilities add nothing on held-out weeks

| Prior sd | Play outcomes (held-out log loss against no players; lower is better) | Flags |
|---|---|---|
| 0.003 | +12.3 | -4.1 |
| **0.01 (chosen)** | +28.6 | **-29.3** |
| 0.03 | +20.1 | +758.8 |
| 0.1 (the sensitivity) | +72.8 | +2,851 |

Fitted on half a season, the 22 players' abilities don't predict the other half's sacks, completions, interceptions, yards or stuffs better than the situation, the personnel and the two team-season terms. Only flags gain, and only at a tight prior. At the chosen prior every ability shrinks almost to zero: the 2023 WAR board is flags alone (linemen on top, QBs at 0). The looser 0.1 prior gives a board that reads like football (Hurts, Geno Smith, Lamar Jackson; Kelce, McBride; Donald, Mack) but predicts held-out weeks worse.

**What it means:** within a season, a play-level model that gives the team and the scheme their full share leaves almost nothing to individuals at this level of detail. This is the first look's plus-minus result again, now with every outcome and a learned structure. VOE's values carry because they are built per job against an expectation, then pooled.

## The hunches (proposed; each closes under W39 after the CEO's next reply unless the CEO objects)

| Hunch | The claim | The CEO | Claude | Result | Verdict |
|---|---|---|---|---|---|
| H233 | Linemen get reliable individual scores | 20% | 25% | Pass ability carries faintly (r +0.09, kept 93%); stabilization point about **52,000 plays** | **Failed** |
| H234 | Penalties help measure linemen | 60% | 40% | Linemen's halves repeat **falls** with penalties: +0.01 against +0.17; -0.16 (-0.27 to -0.03) | **Failed** |
| H235 | The sizes match absences | 40% | 20% | Real slope +0.30 is below the fake-date placebo +0.73; difference -0.43 (-0.97 to +0.10) | **Failed** |
| H236 | Pass ability carries better than run | 70% | 70% | Pass r +0.21 against run +0.05; +0.16 (+0.11 to +0.21) | **Held** |
| H237 | Defenders gain the most over VOE | 45% | 20% | DB's gain is the largest (+0.17; OL +0.13), but the latent model loses to VOE in the other 6 groups | **Held by its letter, flagged** |

## The ideas (closed)

- **I797 killed:** 2 of 8 groups carry (OL, DB), against VOE's 6.
- **I798 killed:** the fake league recovers a median 39% with rank r +0.08. The truths were drawn at the real fit's near-zero spread, so mostly this says there's little to find.
- **I799 killed in substance:** 0% of a planted team effect leaks, but only because there's nothing to leak into.
- **I800 killed** (as H235).
- **I801 killed:** TE doesn't carry; the pregame roster sum loses to VOE's (margin -1.6%, -5.4 to +2.2; offense -4.4%).
- **I802 held, flagged small:** the Elo carries in 2 of 8 groups (QB, RB), the same count as the latent model. Its ratings just before a game forecast the offense's EPA a play better than the season-start ratings, +4.0% (+1.5 to +6.4). **Flag:** most of that is likely the in-season team unit learning, and a planted +0.10 EPA a play on 30 players comes back at only 2%.

## The checks against what we expected

| # | Expected | Result |
|---|---|---|
| 1 | I798: 45% of sizes, r .55 | 39%, r +0.08 (weak test: see I798) |
| 2 | Not rerun | Not rerun |
| 3 | 8% absorbed | 0% (nothing to absorb) |
| 4 | A tie | A tie (+0.02 both ways, intervals across zero) |
| 5 | About half the real slope | **Larger than the real slope** (+0.73 against +0.30): with values this small, absences measure form |
| 6 | QBs about 12 of the top 20; a QB change +0.3 | **QBs 0 of 20** (OL 180 of 180, from flags); the QB-change slope +71 per unit is the tiny values' scale, not a size |
| 7 | 40% of the team total | **1%** |
| 8 | Overlap | Overlap (both large for the same reason as check 6) |
| 9 | No difference | Announced +0.80 (+0.02 to +1.48), unannounced +0.01: the reverse of the second look's, inside the noise again |
| 10 | Not rerun | Not rerun |
| W27 | r above .9 | **r +0.956**: the shared parts don't leak |

## What this look says

1. **The play-level road is closed for individuals, at least with free data.** Two designs, a plus-minus (first look) and a joint latent model (this look), give players almost nothing once the team, the situation and the personnel have their share. VOE remains the measure that carries.
2. **Penalties are real signal, but about flags, not linemen.** They are the one outcome where players beat no-players on held-out weeks, and they make linemen noisier.
3. **Pass skill repeats, run skill hardly does** (H236), in line with F657.
4. **The Elo's in-season learning helps forecast the next game,** but that's the team, not the players.
5. **H238 (roles) now starts from a model that ties having no players.** It can still win if roles sharpen the loadings, but the room is small.

---

# The fourth look: distributional WAR (option A), with roles (2026-12-14)

The plan, technical calls and expectations were committed before the run (6e4de80, [`BRIEF.md`](BRIEF.md), "The fourth look's plan"). Script: [`explore/fourth_look.py`](explore/fourth_look.py); output: [`explore/fourth_look.txt`](explore/fourth_look.txt). Two lines were scored: the **EPA line** (explosive = EPA +2 or more, 4.5% of plays; disaster = EPA -2 or less, 2.8%) and the **yardage line** (20+ yards, 6.0%; a sack, interception or lost fumble, 5.6%).

**What we expected, in one line:** tails are a noisier slice of the same skill VOE already measures; whatever repeats in them is a habit VOE half-knows (a QB's sack rate, a pass rusher's sacks).

**Two fixes during the run** (both before any result was read): a filter applied after its columns were dropped (a crash), and the absence placebo was called without its fake-dates switch in the first full run, so "real" and "fake" came out identical. Only the absence numbers changed when it was fixed; the bootstrap reseeded, which moved the soft- and fixed-role counts by one group each (H238 and I803 fail either way).

## The headline: tails repeat where there's a named event, and add nothing at the team level

- **What carries** (s against s+3, the first look's rule): the tail value in 4 of 8 groups (RB, DL, LB, DB), against VOE's 6. **Upside carries in 4; downside in 0** on the EPA line. DL and LB upside repeats at r +0.48: that is sacks.
- **Beyond the mean** it still carries in 3 of 8 (RB, DL, DB). So a player trait in the tails exists beyond VOE's mean, mostly pass rushers'.
- **It doesn't pay.** The coming roster's tail sum adds nothing to next season's team explosive or disaster rates beyond last season's rate and VOE's roster sum (four gains between -1.6% and +0.3%, every interval reaching zero), and slightly hurts the team's EPA a play (-0.9%, -2.0% to -0.0%).
- **Volatility isn't a trait:** its repeat beyond the mean is near zero in every group (-0.09 to +0.13), on both sides of the ball.

## The hunches (proposed; each closes under W39 after the CEO's next reply unless the CEO objects)

| Hunch | The claim | The CEO | Claude | Result | Verdict |
|---|---|---|---|---|---|
| H238 | Soft roles beat positions | 30% | 22% | +1 group carries (5 of 8 against 4), but the forecasts tie: +0.1% (-12.4% to +11.1%) | **Failed** |
| H239 | Nothing beyond the latent model; the mean reflects a player better than his tails | 60% | 45% | (a) beyond-the-mean carries in **3** of 8 (needed at most 2); (b) **held**: the tail sum adds nothing to team tail rates | **Failed by part (a)**; part (b) held |
| H240 | Calm-play values reveal the extreme plays | 10% | 25% | Calm-play r **-0.063** against volatile-play +0.020; -0.083 (-0.123 to -0.040) | **Failed** |
| H241 | The defense has more boom-or-bust players | 50% | 30% | Defense minus offense +0.03 (-0.05 to +0.10); no group above +0.13 | **Failed** |
| H242 | Avoiding disasters carries better than upside | 60% | 55% | **Reversed:** downside r +0.05, upside +0.42; -0.37 (-0.45 to -0.28) | **Failed** |

**H239 in plain words:** the CEO's spirit held (tails don't help forecast teams), but the letter failed because pass rushers' and backs' tails do repeat beyond their mean.

**H242's caveat:** the crediting isn't symmetric. A defender's upside is a named event (his own sack or interception), while his downside is only a share of the explosives allowed while he's on the field, which barely moves. On offense, where both tails are credited the same way, upside still repeats as well or better (RB +0.29 against +0.10), with one exception: **QBs' downside on the yardage line (sacks, interceptions, fumbles) repeats at r +0.40** at s+3, against their upside +0.10. That is the known sack-rate habit, and the one place the CEO's claim shows.

## The ideas (closed)

- **I803 killed:** fixed roles carry in the same 4 groups as positions; the forecasts tie (+0.1%).
- **I804 killed, half held:** the near-miss rate (QB hits and pressures without a sack, fumbles the offense kept, deep targets) **repeats better** than the real tail rate (r +0.48 against +0.25, +0.23 (+0.11 to +0.34)), but doesn't improve next season's real tail rate (+1.7%, -2.7% to +5.7%). A consistent measure that doesn't pay.
- **I805 killed:** the volatile-play tail rate repeats at r +0.028, below the copies' best (+0.031).

## The checks against what we expected

| Check | Expected | Result |
|---|---|---|
| W37, the planted receivers | Raw finds about 95%; shrunk about 50% | Raw finds **89%**. The shrunk share wasn't computed; instead the carry test finds the plant: WR upside carry goes from r -0.04 to **+0.40**, TE +0.14 to +0.36. **Deviation:** 40 receivers with 60+ targets in 4+ seasons, planted every season (the carry test needs it in both seasons), not 30 in 2019 |
| Stabilization points | QB downside about 500; receiver upside about 150; defender upside about 400 | **QB downside 10,500** (EPA line; 622 on the yardage line); **WR upside never stabilizes** (no split-half signal; TE 370); DL 601, LB 482 |
| Absences, real minus fake | About 0 (-0.5 to +0.5) | **+0.99** (-0.39 to +2.39): real +1.57 (+0.53 to +2.55), fake +0.58. The middle is outside the range, the interval reaches zero |
| Check 4, the wrong side | A tie | A tie (+0.01, -0.07, both across zero) |
| The 2023 board | QBs widest; sack- and interception-avoiding QBs lead the downside | QBs widest (sd 9 points against LB 6). **But QB downside shrinks to about zero for everyone**, and **every WR reads 0** (upside never stabilizes). Pass rushers lead the board (Watt +32, Josh Allen (JAX) +31, Hendrickson +27) |
| The yardage line | The same verdicts | The same verdicts for every hunch and idea it scored |

**Why the stabilization points came out so far from expected:** the EPA line's disaster is rarer (2.8%) than the yardage line's, and a QB's EPA disasters are mostly interceptions, which barely repeat. The yardage line, with sacks in it, stabilizes at 622 dropbacks, near the expectation. Receivers' explosive EPA over expected (given air yards) has no split-half signal at all: once the depth of the throw is known, the catch-and-run tail is luck.

## What this look says

1. **Distributional WAR doesn't add to VOE-WAR.** Tails repeat only where there's a named event (sacks for pass rushers and QBs, backs' long runs), and even those add nothing to the team's next season.
2. **Volatility isn't a player trait** on either side of the ball (H241, I805), and the calm plays don't help read the wild ones (H240).
3. **Roles don't sharpen anything** here (H238, I803), the second look in a row they tie positions.
4. **One measure to keep:** the near-miss rate repeats about twice as well as the real tail rate (I804). It doesn't pay here, but it is a consistent player measure (QB hits and pressures taken, deep targets drawn) for a later project.
5. **The volatility column can still sit beside WAR** as the CEO asked, labelled as descriptive: it describes a season and doesn't predict the next.

---

# The fifth look: knockouts plus backups plus top-down (D + E + F) (2026-12-14)

The plan, technical calls and expectations were committed before the run (247bcf3, [`BRIEF.md`](BRIEF.md)). Script: [`explore/fifth_look.py`](explore/fifth_look.py); output: [`explore/fifth_look.txt`](explore/fifth_look.txt).

**Four fixes during the run, all before the affected result was scored:** a NaN that escaped a null fill (E's backup rate), the injuries files' season type (the second look's bug again), the vault seal stopping a read that reached 2025 (fixed to read 2016-2024 only: the seal worked), and **flags counted only on pass and run plays**: holding and false starts are logged as "no play", so the first run read a median of 0 flags a lineman. H246 was rescored on every play. **Two additions after reading the run, labelled in the script:** points lost per absence by group (to read the slopes), and an unscored sensitivity whose fake game is one he played in full. One small instability: when two backs tie in carries, which one is the lead back can change between runs (H243 moved by 0.01 yards; its share didn't change).

**What we expected, in one line:** like a sports doctor's return-to-play notes: absences show what each player was doing, QBs clearly.

## The headline: the game before an absence is as bad as the absence

- **A QB's absence costs his team +2.08 points** (+1.28 to +3.01), form controlled, about F633's 3.1. **But the game before it costs +3.00**, and it still costs +2.97 when he played all of that game. The same holds for linemen (+0.70 against +0.95), linebackers and defensive backs.
- **Why:** teams slump *before* a player sits. Before an injury his own play is already down (-0.23 sd, H245), and before a coach's decision it's way down (-0.49 sd). The placebo we use to clean absences isn't a placebo: the "before" game is when he was hurt or playing badly.
- **So every knockout slope is small net of its placebo:** E +0.04, VOE-WAR +0.06, F +0.07 points a point (about +0.16 to +0.22 with the full-game placebo, unscored). That matches the second look: a point of value shows up as about a fifth of a point when he's gone.
- **Only tight ends cost clearly more than their game before** (+1.90 net, +0.05 to +3.70), 147 absences.

## The values

- **F, top-down** (the team's EPA split among the unit, plus his credited value over his unit's mean): carries in 6 of 8, as VOE does; **its board reads right** (2023: Allen +179 over replacement, Mahomes +173, Lamb +102, Kelce +58, McCaffrey +59, Watt +40, Garrett +29, Hamilton +24; linemen up to +22).
- **E, over his own backup:** carries in 5 of 8 but **not QBs** (r -0.01: a starting QB's backups barely play, so the comparison has nothing to stand on) **nor backs**.
- **Where zero sits, from the 2023 board** (300+ plays): with zero at the average player, 33% to 54% of players are negative; with zero at replacement, 8% (WR) to 27% (DL, DB).

## The hunches (proposed; each closes under W39 after the CEO's next reply unless the CEO objects)

| Hunch | The claim | The CEO | Claude | Result | Verdict |
|---|---|---|---|---|---|
| H243 | A starter beats his own backup under the same conditions; the reverse is rare | 50% | 35% | 56% of 259 team-seasons (51% to 60%); gap +0.18 yards a carry (+0.09 to +0.26) | **Failed**: starters are better, but backups win 44% of the time |
| H244 | Suspensions and injuries are clean knockouts; late scratches the least | 20% | 30% | +0.13 (-0.29 to +0.46); only 26 suspensions | **Failed** (suspensions too few to read) |
| H245 | Players play worse before a late scratch, somewhat before an injury | 45% | 40% | Injury -0.23 sd (held); late -0.12 (not clear, and smaller); coach's decision -0.49 | **Failed by its letter**; the injury part held |
| H246 | Each lineman his own number; flags help | 50% | 40% | Repeat +0.13 with flags, +0.10 without; +0.03 (-0.01 to +0.08). **Flags alone carry** (r +0.22, kept 54%) | **Failed**; a lineman's flags are his own trait |

## The ideas (closed)

- **I806 killed:** E sizes absences no better than VOE-WAR (+0.04 against 0.5-1.5).
- **I807 killed:** 26 suspensions of regulars in eight seasons; nothing to read.
- **I808 killed:** F carries like VOE, but its absence slope is VOE-WAR's.

## The checks against what we expected

| Check | Expected | Result |
|---|---|---|
| H243's share | 58% (50% to 66%) | 56%: in range |
| E's net slope (I806) | 0.6 (0.2 to 1.1) | **+0.04**: far below |
| VOE-WAR's slope | About 0.2 | Real +0.15, net +0.06 |
| F's net slope (I808) | 0.45 (0.1 to 0.9) | **+0.07**: below |
| Placebos | Suspensions near zero; injuries half their real slope | Suspensions unreadable; injuries +0.05 against +0.12 real, as expected. **For QBs the placebo is larger than the real cost** |
| By group | QBs clearly above zero | QBs' absence costs +2.08 points, but their game before +3.00 |
| H244's difference | +0.2 (-0.3 to +0.6) | +0.13: in range |
| H245's dips | Late -0.15, injury -0.10 sd | Late -0.12, **injury -0.23** (larger than expected) |
| H246's difference | +0.07 (-0.02 to +0.15) | +0.03: in range |
| Suspensions of regulars | 60 to 120 | **26** |
| W37: shuffled predicted loss | Near zero | +0.02: passes. H243's shuffled labels 50%, the +0.3-yard plant 73%: passes |

## What this look says

1. **Absences can't be the clean knockout in game-level data.** The team is already worse in the game before, because the player was hurt or playing badly. Subtracting that game takes out part of the real effect with the noise. F633's form match and our placebo answer different questions, and neither isolates the player.
2. **The sizes stay about a fifth of the values** whichever design: E, F or VOE-WAR. The fifth is likely real (backups fill in, and the team adjusts), and it's the number WAR's points should be scaled by, if anything.
3. **F is the board to keep:** it adds up to the team, carries like VOE, and reads right. E is worth a column for groups where backups play (receivers, tight ends, defenders), not for QBs.
4. **Kept for later:** a lineman's flag rate is his own trait (r +0.22 at s+3), and players' form drops before they sit (H245, coach's decisions -0.49 sd), a usable warning sign for availability.

---

# The sixth look: the learned credit engine, then matchups, in-game knockouts and proxies (Q, R, S, T) (2026-12-14)

The plan and pass rules were committed before any run (90b107d, [`BRIEF.md`](BRIEF.md)). The CEO's order: "Q first, then we can try the other one r,s, and t". Scripts and outputs: [`explore/sixth_look_q.py`](explore/sixth_look_q.py) ([`.txt`](explore/sixth_look_q.txt)), [`_r`](explore/sixth_look_r.py) ([`.txt`](explore/sixth_look_r.txt)), [`_s`](explore/sixth_look_s.py) ([`.txt`](explore/sixth_look_s.txt)), [`_t`](explore/sixth_look_t.py) ([`.txt`](explore/sixth_look_t.txt)).

**Calls added after 90b107d but before the runs they touch:** S counts only exits with the game in doubt (win probability 0.1-0.9) so starters pulled in blowouts don't count, leaves linemen out (VOE credits them nothing), and treats the missed-game slope's interval as normal and independent (its resamples weren't saved). Q's W37 check on the no-learning twin, and a volume check, were appended after reading Q's first run; no earlier number changed except a ridge-solver wobble (QB's difference against VOE +0.100 then +0.095).

**What we expected, in one line:** like teaching a referee to split the credit on each play by watching thousands of plays: it should learn that the QB and the target matter most, and carry about as well as VOE.

## Q, the learned credit engine (I810): fails, and it can't see a player

| | Carries in | QB | RB | WR | TE | OL | DL | LB | DB |
|---|---|---|---|---|---|---|---|---|---|
| Q, earned credit (the CEO's design) | **4 of 8** | +0.36 | +0.52 | +0.36* | +0.44* | +0.23 | +0.15* | +0.08* | -0.04 |
| No learning (all weights 1) | 5 of 8 | +0.34* | +0.53 | +0.54* | +0.56* | +0.17 | +0.33* | +0.17* | -0.01 |
| VOE credited (the base) | 6 of 8 | +0.26* | +0.26* | +0.34* | +0.54 | -0.04 | +0.54* | +0.53* | +0.17* |

r at s against s+3; * = passes the first look's rule (above its interval and 19 shuffles, movers keep half).

- **Against VOE, same pairs:** QB +0.10 (-0.27 to +0.36), WR +0.02 (-0.08 to +0.11): neither clear, so **I810 fails** (it needed 7 of 8 and both clear). It's clearly better than VOE for backs (+0.26) and linemen (+0.27), and clearly worse for all three defensive groups (-0.21 to -0.45).
- **The planted check (W37) fails, and that's the main finding.** A planted +0.05 EPA a play on 30 receivers shows up as 2% of the plant in the skill part and 4% in earned credit; with no learning, 4% and 8%. One season of plays with ridge at lambda 10,000 shrinks each player's skill to almost nothing. So the engine's "credit" is the **role's average** (a target is worth +0.76 EPA, a non-target route +0.20) plus a slice of the play's leftover. That is **usage and team context, not the player**. It carries because usage carries (backs' and receivers' roles are steady), which is the risk named in the plan.
- **The learned weights aren't football:** the largest weights go to roles with a few hundred plays (a defender lined up on offense, a TE carry). The QB's dropback weight is near the smallest (+0.22). Linemen away from the run come out negative (-2.87). The weights barely repeat between seasons (r -0.11 to +0.50).
- **Split halves (the noise ceiling):** earned credit repeats within a season at +0.78 to +0.90 for QB, TE and RB, +0.62 to +0.77 for WR, and +0.17 to +0.49 for the defense and linemen.
- **The 2023 board** (earned over the group's average, points): Tyreek Hill +110, CeeDee Lamb +108, Derrick Henry +85, Keenan Allen +84, Travis Kelce +83. Bottom: fullbacks (Ricard -85, Ingold -76, Juszczyk -76). **A sanity flag:** no QB in the top 12, and fullbacks at the bottom because their role averages are low. This is the usage effect, not value.

## R, matchup opponents (H248): fails, because the opponent barely moves anyone

- **Receivers (311 pairs, 50+ targets):** coverage-adjusted minus whole-adjusted -0.006 (-0.016 to +0.004). **Fails** part (a).
- **QBs (110 pairs):** whole-adjusted minus coverage-adjusted +0.019 (-0.016 to +0.052). The direction is the CEO's, but it isn't clear, so part (b) fails too. Whole-adjusted against raw: +0.035 (-0.007 to +0.076), the largest move in R, and still not clear.
- **Why it can't matter much:** the adjustment moves a receiver's EPA a target by an sd of 0.0095 against a spread of 0.18 between receivers (a QB's by 0.015 against 0.10). Over a season the mix of opponents evens out, as F320 found for teams. The planted check passed (a planted -0.30 slope was recovered as -0.30).

## S, in-game knockouts (H247): fails; the interval is too wide, and QB exits are benchings

- 988 regulars left before the 4th quarter with the game in doubt (2017-2024; DB 423, WR 152, LB 160, QB 83, DL 84, TE 51, RB 35). A backup was found for 60%.
- **Points lost per point predicted:** real +0.24 (-0.19 to +0.66), placebo splits -0.07; **net +0.31 (-0.17 to +0.80).** That's four times the missed-game net (+0.07), but the difference of +0.24 (-0.27 to +0.77) isn't clear, so **H247 fails** by its rule.
- **The QB surprise:** the offense gets *better* after the starting QB leaves mid-game (-0.073 EPA a play drop, i.e. +0.073 better; 83 exits; placebo +0.011). That's the in-game version of the fifth look's slump: a QB pulled mid-game was usually having a bad day (benched, or hurt after a bad stretch), and his backup regresses to the mean.
- W37 passed: a planted drop of exactly the predicted loss moved the slope by +1.00. A single shuffle gave -0.32, inside the slope's own noise (about ±0.4).

## T, the line and the QB by proxies (I811, I812): both fail

- **I811, lineman slot credit** (runs toward his depth-chart slot minus runs away, EPA over expected): r -0.01 (-0.08 to +0.06) at s against s+3 (505 pairs), and +0.01 at s against s+1. **No trait.** The planted check passed (+0.10 planted, +0.100 found), so the method sees an effect when one exists; the run side just doesn't carry one.
- **I812, QB process WAR** (time to throw, sacks per pressure, CPOE as points): carries r +0.145 against VOE's +0.166 on the same 110 QB pairs. Difference -0.02 (-0.33 to +0.30): **fails**. The pieces carry on their own: time to throw r +0.43 (a style), CPOE +0.24. Sacks per pressure didn't compute (empty seasons). Process and VOE agree at r +0.42 in the same season.

## The hunches (proposed; each closes under W39 after the CEO's next reply unless the CEO objects)

| Hunch | Proposed | The numbers |
|---|---|---|
| **H247** in-game knockouts size a player better than missed games (the CEO 25%, Claude 25%) | **failed**, leaning the CEO's way | net +0.31 against missed games' +0.07; difference +0.24 (-0.27 to +0.77). Claude's expected +0.10 (80% -0.15 to +0.35): inside |
| **H248** groups face their opposite group; the QB the whole defense (the CEO 40%, Claude 20%) | **failed** | receivers -0.006 (-0.016 to +0.004); QBs +0.019 (-0.016 to +0.052). The adjustment moves players by about a twentieth of their spread. Claude's expected +0.01 (80% -0.02 to +0.04): both inside |

## The ideas (closed)

- **I810** the learned credit engine: **killed**. Carries in 4 of 8; it fails the planted check (2-4% of a planted effect); its credit is role usage plus a slice of the leftover.
- **I811** lineman slot credit: **killed**. r -0.01.
- **I812** QB process WAR: **killed**. Ties VOE (-0.02, -0.33 to +0.30).
- **I813** luck as the leftover that doesn't repeat: **closed, not run**. It needed an engine that sees players. Q's leftover is nearly the whole play, so "luck" would be nearly everything.

## The checks against what we expected

- Q carries in 4, not 6. The weights aren't the expected football (QB largest), and the reason is the planted check: the engine doesn't see players at one season's ridge.
- R and T landed inside their expected ranges (ties).
- S's net was larger than expected (+0.31 against +0.10), but its interval is wide.

## What this look says

1. **Splitting credit inside a play needs a player signal first.** One season of plays can't support a learned split on top of each player's skill. The roles soak up everything, and the result measures usage. This is the same wall as the first look's plus-minus. A learned engine would need either many seasons pooled (true talent, direction M) or the player's own events as its input (VOE's way).
2. **Usage carries, skill doesn't, at this grain.** The engine's best groups (backs +0.52, linemen +0.23, both better than VOE) are where role usage is steadiest.
3. **The opponent is noise at the season level,** for matchups as much as for teams (F320 again).
4. **Mid-game exits are their own selection:** QBs pulled mid-game were having bad days, so even the in-game knockout isn't a clean experiment for QBs. For the other groups it's pointing the CEO's way (net +0.31), but 988 exits aren't enough to separate it from missed games.
5. **Linemen still have no individual trait** beyond flags (fifth look): the run side carries none.

---

# The seventh look: a synthetic league, the causal loop and the credit policy (V, W, U) (2026-12-14)

The plan and pass rules were committed before any run (24c9256, [`BRIEF.md`](BRIEF.md)). Script: [`explore/seventh_look.py`](explore/seventh_look.py); output: [`explore/seventh_look.txt`](explore/seventh_look.txt). One fix before any result (a float `down` column), and one check appended after reading the run (is the transfer reward regression to the mean?). The rerun with the appended check reproduced every number, except U's carry count, which moved from 3 to 4 of 8 (RB's movers-kept fell either side of the line under the bootstrap's draw).

**What we expected, in one line:** like a flight simulator for WAR: if we can build a fake league that flies like the real one, every method can be test-flown on it before it meets real data.

## The real league's targets (simple stats, same on both)

| | QB | RB | WR | TE | OL | DL | LB | DB |
|---|---|---|---|---|---|---|---|---|
| Split halves | +0.47 | +0.23 | +0.14 | +0.16 | +0.06 | +0.04 | +0.06 | +0.03 |
| Carry s to s+3 | +0.24 | +0.18 | +0.10 | +0.27 | +0.00 | +0.03 | -0.01 | +0.08 |

- **Knockout slope:** +0.45 points lost per point predicted (+0.30 to +0.59), 1,057 offensive regulars' absences.
- **Slump:** -0.13 sd in the 3 games before an absence (-0.22 to -0.03), 833 absences.

## V, the synthetic league (I815): holds

The tuned league (the real plays' skeleton, synthetic outcomes) lands inside the real carry interval in **7 of 8** groups (all but DL), and its knockout slope (+0.30) is inside the real interval. **The league that matches football:**

| | QB | RB | WR | TE | OL | DL | LB | DB |
|---|---|---|---|---|---|---|---|---|
| Impact, EPA a play per sd of talent | 0.10 as passer | 0.06 a carry | 0.06 a target | 0.06 a target | 0.01 on field | 0.02 | 0.02 | 0.035 |
| Persistence, season to season | 0.70 | 0.95 | 0.95 | 0.95 | 0.50 | 0.30 | 0.70 | 0.95 |

Read in football terms: a one-sd QB moves a dropback by a tenth of a point, and skill players by about half that on their touches. Every other player moves each snap by 0.01-0.035. Backs', receivers' and DBs' talent barely changes between seasons (0.95), while the season-to-season noise is luck. QBs change more (0.70), and DL the most (0.30).

## W, the causal loop (I816): holds, at a slump of half a sd

One league explains all three observations at once, with a slump of 0.5 sd of talent in the 3 games before an absence: carry inside in 7 of 8, knockout slope +0.33 (inside), slump statistic -0.04 (inside). With no slump, the slump statistic is outside. With a full sd, it overshoots (-0.28).
- **Caveat:** with no slump the league's slump statistic reads +0.19, not 0. Some offset in how absences fall against the schedule is unexplained, so the 0.5 is read against that baseline. The grid's d values were coarse (0, 0.25, 0.5, 1).

## The bench: which method finds a known talent (r with the true talent)

| Method | QB | RB | WR | TE | OL | DL | LB | DB |
|---|---|---|---|---|---|---|---|---|
| Simple stats (EPA a touch; on minus off) | **+0.79** | **+0.46** | **+0.41** | **+0.30** | +0.06 | +0.22 | +0.21 | +0.29 |
| One-season ridge plus-minus | +0.70 | +0.28 | +0.15 | +0.09 | **+0.12** | **+0.24** | +0.24 | +0.42 |
| Three seasons pooled (M's core) | +0.65 | +0.40 | +0.22 | +0.12 | +0.10 | +0.18 | **+0.26** | **+0.55** |
| U, the credit policy | +0.62 | +0.34 | +0.26 | +0.19 | +0.06 | +0.08 | +0.15 | +0.37 |

- **The ceiling, in plain terms:** even knowing the true talent exists, one season of free data finds it at r 0.79 for QBs, 0.3-0.46 for skill players, and 0.1-0.25 for linemen and LBs.
- **Pooling helps where talent persists** (DB +0.55 against +0.42; RB +0.40 against +0.28).
- **The case against the bench:** the league puts talent into the same touches the simple stats read. It's built to favor them for offense skill, so their lead there is partly circular. The defense and line rows are fairer, since there the talent is spread over every snap.

## U, the credit policy (I814): fails, and its reward was an artifact

- **Carry:** 4 of 8 (QB +0.33, RB, LB, DB pass), against VOE's 6.
- **Planted talent:** found at a slope of 0.16 (needed 0.50).
- **Transfer reward:** test transfer looked like a win: U +0.51 against VOE +0.33, difference +0.18 (+0.09 to +0.27). **The appended check shows it isn't.** A unit's change correlates +0.61 with minus its own value the season before (regression to the mean), and a departing player's credit is mostly his unit's value. With the unit's own last value held out, transfer is U +0.04, equal split +0.06 and **VOE +0.09**. The shuffled check (+0.06) couldn't see this, because shuffling breaks the artifact too.
- **The rules it learned** (passer +1.23, target +1.45, named defenders +2.53, more credit to everyone on passes) were learned on that artifact, so they aren't read as football.

## The ideas (closed)

- **I815** the synthetic league: **graduated**, as a test bench. It matches 7 of 8 groups' carry and the knockout slope.
- **I816** the causal loop: **graduated, flagged**. One league matches carry, knockouts and the slump at d 0.5, against an unexplained +0.19 baseline.
- **I814** the credit policy: **killed**. 4 of 8, slope 0.16, and its transfer win was regression to the mean.

## What this look says

1. **We now have a league that flies like the real one,** and it puts numbers on the CEO's football: a QB's talent matters about twice as much a touch as a skill player's; linemen and defenders move each snap by a few hundredths; and talent persists far more than the stats do (backs, receivers and DBs 0.95). The season-to-season wobble is mostly luck.
2. **The slump is real and about half a sd:** one league explains the knockout fifth and the slump together.
3. **No method finds much talent for linemen or linebackers in one season** (r 0.1-0.26), even when we know it's there. That's a wall of the data, not of the method.
4. **The best method differs by group:** touches for QB and skill players; pooled seasons for DBs, RBs and LBs; plus-minus for the line and DL. A WAR can use a different reader per group.
5. **A reward for any learned credit has to hold the unit's own past out.** Otherwise it learns regression to the mean.

---

# The gate: does a per-group WAR improve on VOE as an input? (2026-12-14)

The pass rule was committed before the run (1988d85, [`BRIEF.md`](BRIEF.md)). Script: [`explore/gate_look.py`](explore/gate_look.py); output: [`explore/gate_look.txt`](explore/gate_look.txt). Two checks were appended after reading the first run: which groups carry it, and shares known before kickoff. The rerun reproduced every scored number; the shuffle's single draw moved (-0.03, then -0.09).

**Gate WAR** uses the bench's reader per group: EPA a touch for QB, RB, WR and TE; three seasons pooled for LB and DB; one-season plus-minus for OL and DL. It agrees with VOE at r 0.61-0.78 for QB, RB, WR and TE, and hardly at all for the line and defense (0.01-0.28).

## The result: holds by its letter, flagged

| Each unit's next-season value a play (512 unit-transitions), with its own last value in the model | Partial r (90%) |
|---|---|
| VOE credited's roster projection | +0.15 (+0.10 to +0.24) |
| Gate WAR's roster projection | +0.25 (+0.19 to +0.30) |
| **Gate WAR's, added to VOE's (the gate)** | **+0.21 (+0.14 to +0.27): holds** |
| Offense alone / defense alone | +0.27 / +0.16 |
| Held-out seasons, squared error | 4.2% lower (+0.2% to +8.2%) |
| Next-season margin a game (W32, the outcome above it) | +0.18 (+0.04 to +0.31) |

W37 passed: a planted effect was found (+0.39), and the shuffled projection found none.

**Who carries it:** the QB's reader (+0.22, raw EPA a dropback instead of VOE's smoothed credit), the line's plus-minus (+0.17, where VOE credits linemen nothing) and the DBs' pooled plus-minus (+0.13). RB, WR, TE, DL and LB readers add nothing beyond VOE.

**The flag: it needs to know who plays.** The projection weights each player by his share of the unit's plays *in the season being forecast*. With last season's shares instead (known before kickoff), the gain shrinks to **+0.03 (-0.02 to +0.09)**, while VOE's own projection holds up (+0.23). Two readings:
- **Fair:** an in-season model knows each week's lineup before kickoff (injury reports, depth charts), so a WAR summed over the players who will play is a legitimate input, and that's where it helps.
- **Leak:** a season's playing time also reflects how a player is playing that season (a bad QB gets benched). Gate WAR's sharper QB numbers may be cashing in on that.

Only a game-by-game test with lineups known before each kickoff can separate the two.

## What the gate says

1. **For the first time in eight looks, a WAR adds to VOE as an input,** on the unit's next season and on the margin, carried by QBs (raw results, not smoothed), linemen (plus-minus) and DBs (pooled).
2. **It is not yet a pre-season forecast:** with last season's playing time, the gain is gone.
3. **The open question is a weekly test:** each game's unit value, from the players listed to play that week.

## The claims look, cheap half (2026-12-14)

Pass rules in 89f5b21; script [`explore/claims_cheap.py`](explore/claims_cheap.py), output `claims_cheap.txt`. Two fixes after the first run, neither touching a rule: rosters label corners `DB`, so H250's top corner reads the depth-chart position `CB` (the first run found no top corners), and a NaN guard in I819's reader. W37 passed for every new null (planted effects found at about their size, shuffles about zero).

| # | Claim | Holds? | Pays beyond gate WAR (90%) | Pre-kickoff shares |
|---|---|---|---|---|
| **I820** | Pass rushers are worth their hits, not their sacks | **held**: hits-or-sacks a pass snap carries s to s+1 at r +0.71 against sacks' +0.53 (difference +0.18, +0.15 to +0.21); movers +0.65 against +0.44; DL and LB alike | **+0.19 (+0.12 to +0.27): pays** | **+0.17 (+0.08 to +0.26)** |
| I819 | A receiver's value is partly his QB's | **held**: when his main QB changes, a receiver's change in EPA a target moves +0.47 for each unit of QB change (+0.32 to +0.62), r +0.28 | -0.08 (-0.16 to +0.02): no | -0.05 |
| H251 | A receiver over his teammates carries better | **failed**: worse than raw, r +0.09 against +0.14 at s+3 (s+1: +0.10 against +0.18, interval below zero) | -0.04: no | -0.04 |
| H249 | A QB plays better with long-time playmakers | **failed**: -0.005 EPA a target a season together (-0.015 to +0.004), 304 receivers with 2+ QBs | not tested (rule: only if it holds) | |
| H253 | Run blocking carries by run side over the line's average | **failed**: carry r +0.02 (-0.05 to +0.08) at s+3; movers about 0 | +0.00: no | -0.05 |
| I824 | Coverage lifts the pass rush (H252's plain twin) | **failed**: -0.0001 a snap per sd of coverage (-0.0005 to +0.0003), against a mean of 0.026 | (its slope is about 0, so its reader is I820's) | |
| H250 (simple) | Coaches steer away from a star corner | **failed**: the top receiver's share against a top corner +0.02 points (-0.54 to +0.65), 802 games; the offense's EPA a target that game -0.001 | weekly gate (hard half) | |

**I820's checks** (appended after the first read):
- **The obvious input:** beyond the team's own last-season hits-or-sacks rate, still +0.19 (+0.11 to +0.28). The team's rate alone adds +0.05 (-0.08 to +0.18). The players carry it, and it follows them to new teams.
- **By season:** positive in 7 of 8 (2021 -0.11), so it isn't carried by one season.
- **W37:** planted +0.43, shuffled +0.03.

**What the cheap half says:**
1. **The first gain that survives pre-kickoff information.** The gate's +0.21 shrank to +0.03 with last season's playing time; a defense's pass rush, read as its rushers' hits-or-sacks rate, adds +0.17 with only what's known before the season. It is the process stat (hits and sacks repeat) beating the outcome stat (EPA). It joins F-rows on pressure (H82, H153) that already said the rush repeats; what's new is that it adds to the unit's next season beyond VOE and gate WAR.
2. **The QB moves the receiver (I819), but that doesn't make a better receiver reader.** Taking the QB out, or the teammates (H251), makes the receiver's number carry worse. A receiver's EPA is a shared number, and the shared part is what repeats while he stays.
3. **Three of the CEO's claims and one twin failed cleanly** (H249, H251, H253, I824), and H250's simple version found no avoidance. Its side version waits for H254.
4. **W38:** a build that uses I820 bets on a fifth of +0.17, about +0.03 partial r.

## The claims look, hard half (2026-12-14)

Pass rules in 93ef058; script [`explore/claims_hard.py`](explore/claims_hard.py), output `claims_hard.txt`. One fix after the first run, not touching a rule: a NaN guard in I818 (a player with no chances). The rerun reproduced every other line; H254's planted recovery moves with which corners get planted (76%, 84%, 68% over three runs), always against a failing first condition. W37 passed for every new null.

| # | Claim | Holds? | Pays? |
|---|---|---|---|
| **Weekly gate** | Gate WAR adds to VOE game by game, with only what's known before kickoff | **held: partial r +0.078 (+0.058 to +0.095)** over 8,444 unit-games, beyond the unit's last season, its season to date and VOE's projection; offense +0.11, defense +0.05; weeks 1-4 +0.04, weeks 5-18 +0.08 | it is the pays test |
| **I820 weekly** | Rushers' hits-or-sacks rate, game by game | **held: +0.034 (+0.012 to +0.057)** on defense beyond all of that **and** gate WAR | (as above) |
| H250 (side) | The star corner's side gets fewer throws | **held: -1.45 points** of the offense's left-or-right throws (-2.29 to -0.68) against ordinary corners, 3,015 corner-games (366 by top corners); ordinary corners +0.15. Flag: the sides come from H254's estimator, which failed its own bar | not tested |
| I821 | The line's value shows when one is missing | **held: -0.019 EPA a play per missing starter** (-0.025 to -0.013), 4,734 team-games, team-season held; the weakest-link side bet failed (the five's lowest value -3.1, -6.8 to +1.0, beside their mean +20.7) | no (+0.01) |
| I822 | A good corner is the throw that never comes | **held: his side's share of throws repeats**, r +0.33 (+0.18 to +0.45), but over only 80 pairs; unrelated to his own gate value (r -0.09) | no (+0.01) |
| H252 | Rushers show talent only with coverage and time | **failed**: (a) the long-play rate carries a little worse than the all-play rate (+0.69 against +0.71, difference -0.02, -0.03 to -0.01); (b) no better in the better-coverage half (-0.02, -0.07 to +0.03) | its reader passes the letter (+0.14, pre-kickoff +0.12) but below I820's plain rate (+0.19): the condition adds nothing |
| H254 | Corners' sides by elimination | **failed**: 32% of starters at 70%+ on one side (the rule needed most); elimination helps less than hoped (own plays alone 41% on fewer plays); it beats all 19 shuffles (0-5%), so the side signal is real but weak; 66% keep their side next season | (through H250) |
| I817 | The QB is the offense | **failed**: the QB's projection on next season's run EPA +0.04 (-0.04 to +0.14) | no (+0.04) |
| I818 | Coaches see talent first | **failed**: chances a snap don't predict next season's efficiency (WR -0.03, TE -0.06, RB -0.01) | no (-0.05) |

I823 (contracts and draft capital) was not run: adding contract data to WAR needs the CEO's sign-off.

**What the hard half says:**
1. **The gate's flag is answered: the fair reading.** With the lineup known before each game and shares from earlier games, gate WAR still adds to VOE (+0.08 at the game level, where one game's EPA is mostly noise). The season-level +0.21 needed next season's playing time; the weekly gain needs only the week's active list. **WAR now improves on VOE as an input**, the CEO's bar for writing the brief.
2. **I820 adds on top of gate WAR** week by week (+0.03): the rush reader belongs in WAR's DL and LB readers.
3. **Two football claims held as facts and don't pay** (I821's missing linemen, I822's avoided corners), and H250's side version held: coaches do throw away from the star corner's side, about 1.5 points of the throws, without taking targets from their own top receiver (the cheap half).
4. **The condition claims failed again** (H252, H254's bar); their plain parts carry the value (I820).

**Calibration on the hard half:** Claude 30% on the weekly gate (held, +0.078 above the 80% range's top, +0.07); I820 weekly 55% (held, inside); I821 35% (held, inside); I822 30% (held, above the range); H250 side 30% (held, inside); H252 25%, H254 55%, I817 45%, I818 45% (all failed).
