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
