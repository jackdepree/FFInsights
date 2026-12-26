# When a great defensive lineman sits (H372 to H375, first look, 2026-12-26)

**In short:** the pass rush drops first, the run defense second, and the offense's calls barely move. Stars matter more than ordinary linemen on every defensive measure, but over a few plays each change is small.

Rules: [`TEST_PLAN.md`](TEST_PLAN.md), locked before any real gap was seen. Numbers: [`first_look.txt`](first_look.txt), rebuilt in separate code in [`rebuild.txt`](rebuild.txt). 2016-2024; 8,538 star man-games.

| When he's off, against plays with him on | A star | An ordinary lineman | Star minus ordinary (90%) |
|---|---|---|---|
| Pressure, points | -1.3 | +0.1 | **-1.5 (-1.8 to -1.1)** |
| Seconds to throw | +0.018 | +0.005 | **+0.014 (+0.005 to +0.023)** |
| Five or more rushers, points | 0.0 | -1.1 | **+1.1 (+0.7 to +1.5)** |
| Yards a run | +0.24 | +0.15 | **+0.09 (+0.04 to +0.14)** |
| No-huddle, points | +2.9 | +2.2 | **+0.7 (+0.5 to +1.0)** |
| Runs called, points | +0.1 | -0.3 | +0.3 (0.0 to +0.6) |
| Inside share of runs, points | -1.0 | +0.2 | **-1.2 (-1.8 to -0.6)** |

## The hunches (closed as proposed, 2026-12-26)
- **H372, the order: failed.** In units of each one's usual spread: pass rush 0.032, run defense 0.019, calls 0.007. The rush falls more than the calls change (gap past zero). Rush ahead of run defense, as the CEO said, is likely but just short (+0.013, -0.000 to +0.027).
- **H373, offenses attack at once: failed.** They run inside *less*, not more. No-huddle does rise, by under a point. The free data can't see audibles.
- **H374, the whole rush drops and the defense makes up for it: held, but small.** All three parts pass and hold in the rebuild. The "extra half-second" is about a fiftieth of a second. And the blitz part is only beside ordinary men: with a star off, defenses blitz about as often as with him on.
- **H375, it depends on who left: unclear.** By the locked rule it just held: anchors cost +0.10 yards a run beyond other interior men (+0.005 to +0.19), and edge stars' +0.07 stayed under the 0.2 limit. **Claude proposes unclear instead**, because the rule was too easy: it let a 0.07 rise count as "stays the same" and a 0.10 rise as "a drop-off". With the defense's package held, edge stars cost +0.10 too (+0.03 to +0.17), and the 315-pound anchors slip to +0.08 (-0.01 to +0.17). The heaviest men, 325 and up, cost more: +0.17 (+0.04 to +0.30), a lead found after the fact.
- **I1268, any interior man: held.** +0.29 yards a run (+0.26 to +0.32), above the range Claude gave. This one has no comparison group, so part of it may be when coaches rest men.

## Correction, the same day
**"Stars matter more" on run yards is unsettled.** Runs gain more when an interior man rests than an edge man, and the comparison mixed the two. Random sets of men average +0.03 yards a run, not zero, and 11 of 300 matched or beat the stars' +0.10 ([`random_men.py`](random_men.py)). `first_look.txt` had already shown it: stars beat only 14 of 19 shuffled copies there, and Claude should have said so. By position the star gaps are +0.07 (edge) and +0.05 (interior), each touching zero. The pressure result is the same in both positions, so it stands, as do the verdicts on H372 to H375.

## The case against
- **Coaches choose when to rest a man.** We hold the situation, the package and the offense's personnel, not fatigue or a plan we can't see.
- **No-huddle runs both ways.** It also keeps a resting star on the sideline, so its rise may be that, not an attack.
- **On/off gaps are for a few plays.** They don't say what a season without him costs.

## What it means for VOE and WAR
A star's on/off gap is real for the pass rush, so it can be tried as a way to split a man from his team. It is an average over many men; one man's own gap will be noisy. Next: I1270.
