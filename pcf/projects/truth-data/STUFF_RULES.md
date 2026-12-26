# Stuffed runs from tracking: rules (H370, H371)

Written 2026-12-26, **before the file is opened**. For the strategy chat to review first. Code: [`stuff_rules.py`](stuff_rules.py), run on made-up plays only.

**Read this first: as drafted, the test can't yet judge H370's order.** On made-up stuffed runs planted as beaten > unblocked > better hole, the rules read beaten > better hole > unblocked. See "What made-up plays show".

## The hunches, as recorded in `HUNCHES.md`
**H370** (the CEO, 30%; Claude 45%): **What gives a stuffed run away at the handoff, in this order:** "A Lineman Already Beaten (Most Common)", "An Unblocked Defender (Second Most Common)", "The Back Picking the Wrong Hole (Least Common at the Handoff)". A beaten lineman is backfield penetration or lost leverage on the edge; an unblocked defender is a numbers disadvantage, a missed blitz or a backside read, "usually a schematic or mental error rather than a physical loss"

**H371** (the CEO, 40%; Claude 50%): **A bad cut costs yards, it doesn't cause the stuff:** "usually, a bad cut turns a 6-yard gain into a 1-yard gain rather than a tackle for loss"

## Words
- **Stuff:** a handoff run that gains 0 or less. Quarterback runs are left out.
- **The frame:** the one frame at the handoff, with every player moved 0.3 seconds along his speed and direction. Yards are measured from the line of scrimmage and across the field.
- **Blockers:** the offense other than the back and quarterback. **Linemen:** tackles, guards, centers and tight ends (without tight ends is reported beside it).
- **Holding:** a blocker holds a defender if he's within 1.6 yards, or within 3 yards and within 1.2 yards of the straight line from the defender to the back. Each blocker holds at most one defender, matched to make as many pairs as possible, then the shortest.
- **Threat:** a defender no more than 3.5 yards past the line and 7 yards across from the back. Only threats count.

## The three causes
**(a) A lineman already beaten.** A threat is past his lineman: nearer the back than the lineman by 0.3 yards with the lineman no longer in the way, or held but more than 1 yard behind the line. A lineman holding nobody, within 3 yards, whom the defender has got past counts too.

**(b) An unblocked defender.** A threat whom nobody holds and no such lineman was passed by.

**(c) A better hole than the one taken.** The back's heading at the handoff, drawn to 1 yard past the line, is the hole "taken". A free or beaten threat closes a lane if he can get within 1 yard of a point on it before the back (both at 6 yards a second). A held threat closes only the ground within 1 yard of him. The flag is on if the taken lane is closed and another, within 45 degrees, is open by 0.15 seconds. No flag if the back isn't yet moving forward.

**Two causes on one stuff:** the stuff counts in each (the deciding count). Counted half in each beside it. A stuff with none is "neither".

## H370's pass rule
Shares of stuffs, with ranges from resampling games.
- **Held:** beaten > unblocked > better hole in 90% of draws, counted both ways; the same order in 8 of 10 other settings; and each cause shows more often on stuffs than on runs of 4+ yards (a flag that doesn't can't give a stuff away).
- **Failed:** either step reversed in 90% of draws, and in 8 of 10 other settings.
- **Unclear:** anything else.
- **Other settings:** 0 or 0.6 seconds; holding at 1.2 or 2 yards; reach 2.5 or 4; threats to 2.5 or 4.5 yards; without tight ends; cuts of 30 or 60 degrees; tackle reach 0.7 or 1.3.

## H371's pass rule
- **The picture:** each carry's chance of being stopped, and of gaining 1 to 3, from the three flags, the threats free and beaten, down, distance, box and the back's depth. **Not** the back's name, speed or heading. Fit walked forward (earlier seasons only).
- **Stuffs:** all carries, 1 if gaining 0 or less. **Short gains:** carries not stuffed where the picture's chance of 4+ is in the top half, 1 if gaining 1 to 3.
- **How much backs differ:** the share of one carry's spread that lies between backs, beyond luck, for backs with 100+ carries.
- **Held:** short gains above stuffs in 90% of draws (backs resampled) and short gains' range above 0. **Failed:** the reverse. **Unclear:** anything else.
- **Limit:** this asks *which backs* lose yards, as a stand-in for bad cuts. One frame shows no cut. The path (2025 data) would be needed to see one.
- **Not built yet:** the model for the picture. The estimator that reads its chances is built and checked.

## What made-up plays show
300 copies of each planted play, jittered by 0.35 yards. Share of copies flagged:

| Planted | Beaten | Unblocked | Better hole |
|---|---|---|---|
| Nothing | 0.14 | 0.00 | **0.32** |
| A lineman beaten | 0.98 | 0.02 | 0.00 |
| A defender unblocked, near busy blockers | 0.12 | 0.42 | 0.25 |
| Back runs into a held man's gap | 0.15 | 0.00 | 0.82 |
| Beaten and unblocked | 0.94 | 0.51 | 0.00 |
| **Beaten long ago** (5 yards past) | 0.12 | **0.99** | 0.06 |
| Left unblocked by design (quarterback's read) | 0.29 | 0.93 | 0.20 |

**Can one frame separate the causes?** Only partly.
- **A fresh beaten block against a clearly free man: yes.**
- **A block lost a while ago against no block at all: no.** It reads "unblocked" 99 times in 100. This moves real losses from (a) to (b).
- **A designed free man against a missed one: no.** The frame has no play call.
- **A defender near a busy blocker:** flagged unblocked 2 to 8 times in 10 across settings.
- **The wrong hole: poorly.** It fires on 32% of plays with nothing wrong, because the back hasn't chosen yet at the handoff.

**The order on 4,000 made-up stuffs**

| Planted (beaten, unblocked, hole) | Read as |
|---|---|
| 45, 35, 20 (the hunch) | 52, 19, 25: **wrong order** |
| 35, 45, 20 | 43, 23, 27: wrong order |
| 45 (half long ago), 35, 20 | 33, 40, 26: wrong order |
| 55, 45, 0 | 60, 23, 9: a cause that isn't there reads 9% |

**H371's estimator, on made-up backs** (40 runs each): no difference in either, held 2 times (the 90% rule's false alarms); a 4-point difference in short gains only, held 40; in stuffs only, failed 40; a 2-point difference, held 8 and unclear 32.

## For the reviewer, before the file is opened
1. **(c) and (b) need work, or H370's verdict will be about these rules, not football.** Choices: (i) run as written and expect "unclear" or a misleading order; (ii) judge only beaten against unblocked and report the hole as unreadable, which narrows the CEO's claim and so is the CEO's call; (iii) redesign (c) and (b) first. **Claude suggests (iii) for one short round, then (ii).**
2. The made-up plays are a sketch by the same author as the rules. A second set from someone else would be a fairer test.
3. **Columns and conventions are from memory** (`PlayDirection`, `Dir` as 0 = +Y and 90 = +X, `FieldPosition`, `NflIdRusher`; seasons 2017 to 2019). Check them against the header and a count of totals before any result. `standardise` has not been run.
4. When run: on this machine, totals only, no play rows, nothing from `pcf/data/truth/` in git.
