# Exploration: Player style (`player-style`), first look (2026-12-08)

> The CEO's measure list ("air yards, yards after the catch and expected yards after the catch, completion over expected, run gap, scrambles; formation and personnel; time to throw and pressure; man or zone; the targeted receiver's route only"), read for every position group it can describe. Pass rules and odds were written first (commit 50dc184). Script [`explore/first_look.py`](explore/first_look.py), output [`.txt`](explore/first_look.txt), every cell in [`first_look_cells.csv`](explore/first_look_cells.csv). Discovery only: 2016-2024, regular season, the 2025 vault sealed (`seal()`, no read raised).

## In short

**Go.** Real, portable player traits exist in every position group except the offensive line, and the CEO's two-way sort (H195) splits them cleanly.

**The verdicts:**
- **H194 held.** A defender's assisted tackle share follows him (76% kept), and it beats his new team's rate. On road games alone, where his home scorer drops out, it still follows (70% kept), at a lower repeat (+0.23 against +0.38). So it's his, and the home stadium's scorer adds a large part on top (P35). It holds for DL and DB; LBs don't show it.
- **H196 failed as worded, real in part.** Separation follows a receiver strongly (kept 111%), but it doesn't go with being effective. By the CEO's own sort, separation is **style**, not talent.

**The sort, over 83 measure-by-position cells:**

| | Cells |
|---|---|
| Usage or the scorer (stays with the team, not effective) | 43 |
| **Style** (follows the player, not effective) | 17 |
| The system's (stays with the team, effective) | 8 |
| **Talent** (follows the player, effective) | 6 |
| The team's (OL: no individual effectiveness measure) | 6 |
| Noise (split-half under 0.2) | 3 |

## What we expected (W16), and what went against it

**The frame:** the grape and the vineyard. Pass-catcher and QB style follow the player; on-field context belongs to the team; few cells are talent, separation the likeliest.

**Matched (one line each):**
- 29% of cells follow the player (bet about 40%, 80% 25-55%: inside).
- 26% of the following cells are talent (bet about 30%, 15-50%: inside).
- On-field context (formation, personnel, coverage faced, pressure, time to throw around him) belongs to the team in 30 of 33 cells.
- WR depth, screen share and deep share follow, as roles-archetypes found (F77).

**Against the frame:**
1. **QB time to throw doesn't follow the QB** (kept 37%, movers' r +0.25 with an interval touching zero; 43 movers). Claude had 75%. The pressure rate doesn't follow him either (22%, against 60%). With 43 movers this is thin, but it says the line, the scheme and the receivers set the clock at least as much as the QB.
2. **A QB's completion over expected and his yards after the catch stay with the team** (kept 10%, −1% and −15%). They are the most effective-linked QB measures (r +0.72 with EPA a dropback for CPOE), and they're the system's. This repeats F442 (a QB's value kept 2%) through the CEO's sort.
3. **Separation is style, not talent** (H196). It travels fully, and once depth of target is held fixed it barely relates to yards a pass snap (r +0.08). Deep receivers separate less (r −0.51 with depth) and gain more, so raw separation says little about being good.
4. **The run gap belongs to the scheme.** An RB's outside-run share keeps 22%, his middle share 4%, and his new team's rate wins the race. Zone or gap is the offense's.

## The sort, by position group

| Group | Talent | Style | The system's | Usage or the scorer |
|---|---|---|---|---|
| **QB** | none | depth of throw, scramble rate (kept 98%, the strongest trait in the table) | CPOE, yards after the catch and over expected | time to throw, pressure, screen and deep shares, formation, personnel, coverage faced |
| **WR** | yards after the catch, and over expected | depth of target (89%), screen share, deep share, **separation** | catch over expected | formation, personnel, on-field context |
| **TE** | yards after the catch over expected; shotgun share (see the case against) | yards after the catch, screen share, 11 and heavy personnel, separation | depth of target, catch over expected | deep share, on-field context |
| **RB** | yards after the catch | depth of target, shotgun share, 11 and heavy personnel, pressure on the field | none | screen and deep shares, run gap (outside, middle), on-field context |
| **OL** | n/a | n/a | n/a | all six on-field measures stay with the team |
| **DL** | assisted share (see the case against) | none | pressure on the field | run gap of his tackles, nickel and dime shares, coverage, time to throw |
| **LB** | none | time to throw against, man share on the field | dime share | run gap of his tackles, nickel share, pressure |
| **DB** | none | assisted share | none | run gap of his tackles, nickel and dime shares, everything on the field |

**The horse race** (his own last rate against his new team's, movers): the player wins 14 of 83 cells, all of them pass-catcher, QB-scramble, RB-or-TE-personnel and assisted-share cells. The new team wins nearly every on-field context cell clearly (OL personnel, DB dime share, DL nickel share: the difference's interval sits below zero).

## The hunches

| # | Hunch | CEO | Claude | Result | Verdict (H194, H195 and H196 closed by the CEO as proposed, 2026-12-08) |
|---|---|---|---|---|---|
| H194 | A defender's assisted tackle share follows him, not his team | 55% | 40% | Pooled (position and season out): stayers +0.38, movers +0.29 (+0.22 to +0.35), **kept 76%** (61 to 94); the race: own +0.29 against the new team's +0.17, difference +0.03 to +0.21. By group: DB follows (91%), DL follows (71%), LB doesn't (−11%, noise at the split-half). **The scorer:** a stadium's assisted share (every team tackling there) repeats r +0.76, a defense's road games +0.13; **on his road games only** (added after the first run, so the home scorer drops out): stayers +0.23, movers +0.16 (+0.10 to +0.22), kept 70% (39 to 103); DL 81%, DB 76%, LB −11% | **Held** (real): the player's part survives on road games, at about two thirds of the repeat; the rest is the home scorer's |
| H195 | Follows and effective is talent; follows and not effective is style | 65% | 55% | The sort runs and splits cleanly (17 style, 6 talent). Second look: talent minus style on movers' next effectiveness +2.2 points (−1.2 to +5.4), style no better on usage; talent adds +2.1 points (+0.2 to +4.4) beside the obvious inputs | **Failed as worded, real in part** (closed by the CEO, 2026-12-08) |
| H196 | Separation follows a WR and goes with being effective, so it's talent | 60% | 25% (50% follows) | Follows: stayers +0.52, movers +0.58, **kept 111%** (92 to 131). Effective: raw r +0.05, depth held fixed +0.08 (+0.02 to +0.15) | **Failed as worded, real in part:** it follows, and by H195's sort it's style |

**Claude's side bets** (written first):
- Pass-catchers' depth, screen share and deep share follow (85%): held for WR (3 of 3), 5 of 9 cells across WR, TE and RB.
- QB scramble rate (85%): held.
- QB time to throw (75%): failed.
- QB pressure (60%): failed.
- QB CPOE (50%): failed.
- Skill players' shotgun and personnel shares (35%): RB and TE follow, WR doesn't (6 of 9 cells follow).
- Man share faced (15%): right, it doesn't follow, except LB on the field.
- DBs' nickel and dime shares (60%): failed.
- RB outside-run share (40%): failed, as I leaned.

## The noise ceiling

Split-half repeat within a season (odd weeks against even weeks):
- **Formation and personnel are near-perfectly measured** (0.78-0.94), so their failure to travel is real.
- **Defenders' on-field context sits at 0.20-0.29,** close to the bar.
- **Three cells are noise:** RB yards after the catch over expected, RB catch over expected and LB assisted share.

## The case against

1. **"Effective" mixes role with ability.** Yards a pass snap rewards being targeted more. That's why a TE's shotgun share lands in talent: receiving tight ends line up in shotgun sets and get targets. That's role, not skill. The second look should read effectiveness within roles-archetypes' role, as the CEO's own point about positions implies.
2. **Some talent cells are partly mechanical.**
   - Yards after the catch is part of yards: its link to next season's effectiveness is only +0.13 to +0.15 for WR.
   - A DL's assisted share correlates −0.51 with his plays made because sacks and tackles for loss are mostly solo tackles.
3. **QB movers are few** (43). The QB cells' "doesn't follow" verdicts have wide intervals.
4. **Expected YAC and completion probability are nflverse's models,** fit on all seasons, so the "over expected" measures carry a small look-ahead (W27 would refit them on earlier seasons in a build).
5. **The scorer owns tackles.** Assisted share is the clearest case, and pass direction was already one (F621). Every tackle-based measure should be read on road games, or with a stadium term (the `scorekeeper` pitch).
6. **One run of one design**, on 2016-2024 only, because participation starts in 2016. The play-by-play measures could reach 2009 and roughly double the movers.

## Go / no-go

**Go.** The next look:
- **H195's forecast test:** sort on seasons through 2020; forecast 2021-2024 movers.
- **Effectiveness within role**, as the CEO's own point about positions implies.
- **Road-only tackle measures.**
- **The play-by-play measures reaching back to 2009,** for more movers.
- **The obvious-input check** beside roles-archetypes' role table.

## The second look (2026-12-08)

Pass rules and odds were committed before the run (BRIEF.md, "The second look's pass rules and odds", commit 9064010). Script: `explore/second_look.py`; output: `explore/second_look.txt` and `explore/second_look_cells.csv`. 13,553 of 17,246 player-seasons have a roles-archetypes role; the rest (QBs, OL, thin seasons) are demeaned within position.

### 1. Effectiveness within role

**5 cells changed sort** (Claude 60% for 5+: held). **TE shotgun left talent** for style (Claude 75%: held): its link to effectiveness fell from +0.41 to +0.13 once role is out, so the first look's case against (point 1) was right.

| Cell | Within position | Within role | Sort |
|---|---|---|---|
| shotgun, TE | +0.41 | +0.13 | talent → style |
| shotgun, RB | −0.01 | −0.41 | style → talent |
| 11 personnel, RB | +0.18 | −0.34 | style → talent |
| heavy personnel, RB | −0.17 | +0.33 | style → talent |
| dime share, LB | +0.32 | +0.15 | system's → usage/scorer |

The new count: usage/scorer 44, style 15, **talent 8**, system's 7, OL team's 6, noise 3.

**Against the frame:** the three RB cells. Within a role (early-down back, passing-down back), the back who plays more of his snaps in shotgun and 11 personnel gains fewer scrimmage yards a snap. I read this as **usage, not talent**: a back on the field for passing downs touches the ball less often per snap, and the role table only splits backs coarsely. These cells pass the sort's rule but fail the football sanity check (rule h), so they're flagged, and they drag on H195's RB test below.

### 2. H195's forecast test

Sorted on pairs starting 2016-2019 (effectiveness through 2020). Ridge fits trained on pairs starting 2016-2019, scored on movers whose next season is 2021-2024, as the share of squared error removed.

- **Only RB, WR and TE had both talent and style cells** in the early sort. QB had no talent cell; DL, LB and DB lacked one side. 147 test movers in all (RB 52, WR 70, TE 25).
- **Next season's effectiveness:** talent +0.5%, style −1.7%; **talent minus style +2.2 points (90% −1.2 to +5.4)**. A tie. Claude's size: +3 (80% −1 to +8), in range.
- **Next season's usage:** talent +3.5%, style −8.3%; talent minus style +11.9 points (90% −6.5 to +27.4). Style didn't beat talent on usage (Claude 70% it would: failed). The point estimate is talent's, but it's a tie.
- By group, style beat talent on effectiveness for RB and TE; talent won only for WR (where talent is YAC and YACOE).

**H195 as registered: failed.** Neither part held. **Real?** In part: see the obvious-input check. **Pays?** Not as a talent-against-style split, on 147 movers.

### 3. The obvious-input check

Own last effectiveness plus roles-archetypes' t0-t5: +11.0%. Adding the talent cells: +13.1%. **Talent adds +2.1 points (90% +0.2 to +4.4)**: a clear gain. Claude gave 30% it would clearly add, size +1 (80% −1 to +4), so the size landed in range and the call went against me. Two caveats: the RB "talent" cells are the suspect personnel cells above, and 147 rows is small.

### 4. Play-by-play measures from 2009

About 1.6 times the movers (WR 238, TE 80, RB 51, QB 67, defenders 155-507).

- **QB CPOE still doesn't follow** (kept 25%, −29 to 73; Claude 65%: held). QB YAC and YACOE don't either. QB air yards and scramble rate do.
- **Verdicts agree with 2016-2024 in 23 of 26 cells.** The three that differ:
  - RB YAC loses "follows";
  - TE YACOE loses "follows";
  - LB tackle-outside gains it (kept 51%, just over the bar).
- WR catch over expected doesn't follow either way.

### 5. Tackle measures on road games only

- **Assisted share survives the road for DB** (kept 77%, follows).
- **For DL it's borderline:** movers +0.16 (+0.03 to +0.27), kept 81%, but stayers +0.20, at the bar.
- **It fails for LB,** as before.
- **Run-direction tackle shares don't follow on the road for any group.** Their home-game repeat was the scorer and the scheme.

### The case against, second look

1. **147 test movers across three groups.** The forecast test can't separate gains of a few points; every interval spans zero except the obvious-input check's.
2. **The early sort drifts:** RB personnel became "talent" only because of the role demeaning, which I read as usage.
3. **Ridge on 1 to 4 features per group** is a light test. A build would use more seasons of training and the walk-forward harness.

### What this changes

**H195** (closed by the CEO as proposed): **failed as worded, real in part.**
- Talent cells add about 2 points beside the obvious inputs.
- The talent/style split doesn't forecast differently on movers. Style doesn't own usage.

**For the brief:** the player-style table's value is as **features beside roles-archetypes** (option 1). The value is not in a talent-against-style label. The features to carry are:
- WR YAC and YACOE;
- QB scramble and air yards;
- pass-catchers' depth and screen share;
- DB and DL assisted share on road games.

The RB personnel cells stay out until a finer role table exists.
