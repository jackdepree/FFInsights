# Stuffed runs from tracking: rules (H370, H371)

Written 2026-12-26, **before the file is opened**. For the strategy chat to review first. Code: [`stuff_rules.py`](stuff_rules.py) and [`made_up_2.py`](made_up_2.py), run on made-up plays only. Revised the same day after the strategy chat's review: the matching, the false-alarm subtraction and the verdict rule.

**Read this first: H370 still can't come out "held" on made-up plays it wasn't built on.** On the second set, stuffs planted as beaten > unblocked > better hole read in the right order raw, and in the wrong order once false alarms are taken off. See "What made-up plays show".

## The hunches, as recorded in `HUNCHES.md`
**H370** (the CEO, 30%; Claude 45%): **What gives a stuffed run away at the handoff, in this order:** "A Lineman Already Beaten (Most Common)", "An Unblocked Defender (Second Most Common)", "The Back Picking the Wrong Hole (Least Common at the Handoff)". A beaten lineman is backfield penetration or lost leverage on the edge; an unblocked defender is a numbers disadvantage, a missed blitz or a backside read, "usually a schematic or mental error rather than a physical loss"

**H371** (the CEO, 40%; Claude 50%): **A bad cut costs yards, it doesn't cause the stuff:** "usually, a bad cut turns a 6-yard gain into a 1-yard gain rather than a tackle for loss"

## Words
- **Stuff:** a handoff run that gains 0 or less. Quarterback runs are left out.
- **The frame:** the one frame at the handoff, with every player moved 0.3 seconds along his speed and direction. Yards are measured from the line of scrimmage and across the field.
- **Blockers:** the offense other than the back and quarterback. **Linemen:** tackles, guards, centers and tight ends (without tight ends is reported beside it).
- **Holding:** a blocker holds a defender if he's within 1.6 yards, or within 3 yards and within 1.2 yards of the straight line from the defender to the back. Each blocker holds at most one defender. Pairs are taken shortest first among those still free.
- **Threat:** a defender no more than 3.5 yards past the line and 7 yards across from the back. Only threats count.

## The three causes
**(a) A lineman already beaten.** A threat is past his lineman: nearer the back than the lineman by 0.3 yards with the lineman no longer in the way, or held but more than 1 yard behind the line. A lineman holding nobody, within 3 yards, whom the defender has got past counts too.

**(b) An unblocked defender.** A threat whom nobody holds and no such lineman was passed by.

**(c) A better hole than the one taken.** The back's heading at the handoff, drawn to 1 yard past the line, is the hole "taken". A free or beaten threat closes a lane if he can get within 1 yard of a point on it before the back (both at 6 yards a second). A held threat closes only the ground within 1 yard of him. The flag is on if the taken lane is closed and another, within 45 degrees, is open by 0.15 seconds. No flag if the back isn't yet moving forward.

**Two causes on one stuff:** the stuff counts in each (the deciding count). Counted half in each beside it. A stuff with none is "neither".

## H370's pass rule
Two shares for each cause, with ranges from resampling games:
- **Raw:** the share of stuffs showing it.
- **Net:** raw less the same flag's share on runs of 4+ yards, which is its false-alarm rate.

- **Held:** beaten > unblocked > better hole in 90% of draws, raw **and** net, counted both ways; every cause's net share above 0; and the same order, raw and net, in 8 of 10 other settings.
- **Failed:** only if the better hole is above the unblocked defender, raw and net, in 90% of draws and in 8 of 10 other settings.
- **Unclear:** anything else, **including an unblocked defender above a beaten lineman.** A block lost long ago reads as no block, and one frame can't tell them apart. That error works against the hunch, so "beaten above unblocked" can be trusted and "unblocked above beaten" can't. The same error gives the second step (unblocked above the hole) some help it hasn't earned.
- **Other settings:** 0 or 0.6 seconds; holding at 1.2 or 2 yards; reach 2.5 or 4; threats to 2.5 or 4.5 yards; without tight ends; cuts of 30 or 60 degrees; tackle reach 0.7 or 1.3.

## H371's pass rule
- **The picture:** each carry's chance of being stopped, and of gaining 1 to 3, from the three flags, the threats free and beaten, down, distance, box and the back's depth. **Not** the back's name, speed or heading. Fit walked forward (earlier seasons only).
- **Stuffs:** all carries, 1 if gaining 0 or less. **Short gains:** carries not stuffed where the picture's chance of 4+ is in the top half, 1 if gaining 1 to 3.
- **How much backs differ:** the share of one carry's spread that lies between backs, beyond luck, for backs with 100+ carries.
- **Held:** short gains above stuffs in 90% of draws (backs resampled) and short gains' range above 0. **Failed:** the reverse. **Unclear:** anything else.
- **Limit:** this asks *which backs* lose yards, as a stand-in for bad cuts. One frame shows no cut. The path (2025 data) would be needed to see one.
- **Not built yet:** the model for the picture. The estimator that reads its chances is built and checked.

## What made-up plays show
300 copies of each planted play, jittered by 0.35 yards. Share of copies flagged.

**The matching.** The first draft made as many pairs as possible, which handed a spare lineman a man he wasn't blocking: a free defender was flagged 0.42 of the time. Shortest pair first flags him 0.92, and fires 0.02 with nothing planted (0.003 before). Letting each blocker have only his nearest man flagged him 1.00 but fired 0.18 with nothing planted, so it was passed over. This choice was made on the first set.

**The second set** is six new plays (inside zone, power, outside zone against a three-man front, a short-yardage dive, a shotgun draw, a toss). They were written after the choice, committed (`3689f83f`), then scored once. One play had 12 men on offense; that was fixed before anything was scored. Nothing was changed after.

| Planted | First set: beaten / unblocked / hole | Second set, mean of six (lowest to highest) |
|---|---|---|
| Nothing | 0.13 / 0.02 / 0.30 | 0.25 (0.10-0.76) / 0.10 (0.01-0.29) / **0.40** (0.00-0.69) |
| A lineman beaten | **0.98** / 0.03 / 0.00 | **0.82** (0.24-1.00) / 0.09 / 0.00 |
| A defender unblocked | 0.13 / **0.92** / 0.15 | 0.25 / **0.94** (0.90-1.00) / 0.30 |
| Back runs at a held man's gap | 0.15 / 0.03 / **0.80** | 0.30 / 0.10 / **0.55** (0.14-0.65) |
| Beaten long ago (5 yards past) | 0.13 / **0.99** / 0.06 | 0.22 / **0.99** / 0.04 |

The first set's designed free man (the quarterback's read) is flagged unblocked 0.93 of the time.

**The order on 4,000 made-up stuffs.** Gains are the plays with nothing planted.

| Planted: beaten, unblocked, hole | Second set, raw | Second set, net | Verdict |
|---|---|---|---|
| 45, 35, 20 (the hunch) | 51, 39, 22 (right order) | 27, **28**, -18 (**wrong**: a tie at the top; right in 24% of draws) | unclear |
| 35, 45, 20 | 45, 47, 25 | 22, 37, -15 | unclear |
| 45 (half long ago), 35, 20 | 38, 59, 23 | 14, 48, -17 | unclear |
| 45, 20, 35 (hole above unblocked) | 52, 27, 26 (a tie at the bottom) | 28, 16, -14 | unclear |

On the first set the hunch's plant reads 53, 36, 20 raw and 37, 31, -6 net: the right order both ways, and still not "held", because the hole's net share is below 0.

**What this says**
- **The unblocked defender is now found** (0.94 on new plays).
- **A beaten lineman is found on five plays of six, not on the toss** (0.24). On the draw, where the line lets rushers come, the flag fires 0.76 with nothing wrong.
- **The hole flag is the weak one.** It fires on 0.40 of runs with nothing planted, more than on the made-up stuffs, so its net share is negative and "held" is out of reach.
- **The net shares here lean on a stand-in:** real runs of 4+ yards aren't the same plays with nothing wrong.
- **So a real "unclear" would mostly say these rules are too blunt, not that the hunch is wrong.**

**H371's estimator, on made-up backs** (40 runs each): no difference in either, held 2 times (the 90% rule's false alarms); a 4-point difference in short gains only, held 40; in stuffs only, failed 40; a 2-point difference, held 8 and unclear 32.

## For the reviewer, before the file is opened
1. **The hole flag.** All three of the CEO's causes stay. Choices: run H370 as written and expect "unclear"; or wait for a source that shows the back's path (the 2025 edition, step 2 of the plan) to judge the hole.
2. **Both sets are by the rules' author.** A set from someone else would be a fairer test.
3. **Check against the real header and a count of totals before any result. All from memory, none verified:**
   - columns `PlayDirection`, `Dir` (0 = +Y, 90 = +X), `FieldPosition`, `NflIdRusher`; seasons 2017 to 2019;
   - team codes that differ between columns (ARI/ARZ, BAL/BLT, CLE/CLV, HOU/HST), which `standardise` doesn't handle yet and which would flip the offense or the line of scrimmage;
   - 2017 angles and speeds measured differently from later seasons.
4. `standardise` has never run.
5. When run: on this machine, totals only, no play rows, nothing from `pcf/data/truth/` in git.
