# Receiver against coverage, round three: rules and odds (written before any of its code)

**Why a third round:** the CEO's grades on the 2.1 page ([`CEO_GRADES_V21.md`](CEO_GRADES_V21.md)) named missing rules, which no search of knobs can find. The strategy chat lifted the stop (2026-12-30). Plan: [`../MVP.md`](../MVP.md). Four switches on top of 2.1, which replays exactly without them.

## Switch `SPOT`: position at the catch (play 6)
| Part | Rule | Where the number comes from |
|---|---|---|
| **Lead** | How many yards nearer the landing spot the defender is than the receiver, over 0.7 (a body), held between -1 and 1 | Version 1's body width |
| **Breakup** | Defender nearer: their chance rises from today's toward certain-if-on-it by `edge` x lead. Receiver nearer: it falls by the share `edge` x lead | `edge`: **searched**, 0 to 1 |
| **Interception** | Their share of plays on the ball that are picks is `pick` x (1 + lead), so a receiver in front allows none and a defender in front doubles it (version 1: x1.5 or x0.5) | Hand |
| **Who** | The corner, only if they can see the ball, and the underneath defender | 2.1 |

## Switch `TURN`: when the man corner turns for the ball
They turn `look` seconds before it arrives (never before 0.25 s after the throw). Version 1 and 2 fixed it at 0.5; the CEO called it late on 3 of 5 plays. **Searched, 0.2 to 1.5 s.**

## Switch `LANE`: a hand in the throwing lane
| Part | Rule | Where the number comes from |
|---|---|---|
| **The ball's height** | Leaves and arrives at 2 yards, with a thrown ball's arc between (gravity 10.7 yards/s² and the flight time) | Physics |
| **Reachable** | While under 3 yards high and more than 1.5 yards from the landing spot (nearer than that is the catch) | 3 is hand |
| **Who** | The corner, only once they have turned and can see it; the underneath defender always | 2.1 |
| **Chance** | `lane` if the ball passes within 0.35 yards, fading to nothing 1 yard further out; one die each. It ends the play: broken up, or picked with the share `pick` | `lane`: **searched**, 0 to 1; reach is hand |
| **The line** | 1.1% of throws are batted at the line | Data: a lineman got a hand on 124 of 11,565 throws on these routes |

Batted balls are **left out of the lab's rates**, because the real targets already leave them out. So the line changes nothing in the gate; it is there for the full pass play. **The CEO has not said who breaks up slants,** so there are no shares to check the lab's against; it reports its own.

## Switch `SETTLE`: full speed, then sit (play 2)
The receiver runs at top speed (no jog) and sits down where real ones catch it. Each play draws a catch depth D from the route's real air yards (they barely move with throw time).

| Route | Path |
|---|---|
| Hitch | Run to D + 1.5 (held to 4 to 12), come back and sit at D (held to 2.5 to 10) |
| Quick out | Break out at depth D (1 to 10), stop 7 yards outside |
| Slant | Break at 3.5 as now, stop when D deep (at least 4) |
| Drag | Break across at depth D (1 to 10), stop 8 yards inside |
| Go | No stop: full speed |

7 is version 2's; 8 and 1.5 are hand. Stopping is at version 1's braking. Catch depths are then an input, not evidence.

## The search
- **Nine knobs:** version 1's six, `edge`, `look`, `lane`. Ten switches on. Thrown plays, as in 2.1.
- **Size:** 1,200 random settings (600 plays a route), 600 near the best 40 (1,500), the best 80 re-run (8,000).
- **Planted first:** one random setting (kept away from the range ends) makes the 12 target numbers on other dice; the same search must find a worst miss of 2 bars or less.
- **Kept settings, fixed now:** of the 80 re-run, every one whose worst miss is within 0.75 bars of the best, at most 30, the best first. Fewer than 10 is reported as fewer.
- **Good enough to move on:** the best setting's worst miss is **3 bars or less** (2.1: 4.48) **and** the kept settings' median slant breakups exceed quick out breakups by **5 points or more** (real +10.3; 2.1: +0.9). If so: a page, then stop for review, zone next. If not: stop and say what is missing.

## Bets
| Idea | Claim | Odds | Middle and 80% range |
|---|---|---|---|
| I1950 | `SPOT`: of slant throws where the defender is nearer the ball, the share caught falls from about two thirds to 40% or less (default knobs) | 85% | 30% (20 to 40) |
| I1951 | `LANE` adds 3 points or more to slant breakups minus quick out breakups (default knobs) | 45% | +2.5 (0 to 7) |
| I1952 | `SETTLE`: median catch depth within 1.5 yards of real on hitch, quick out, slant and drag | 65% | worst off by 1.2 yd (0.5 to 3) |
| I1953 | `SETTLE` alone moves slant minus quick out breakups up by 2 points or more (default knobs) | 35% | 0 (-4 to +5) |
| I1954 | The search finds the planted setting (2 bars or less) | 80% | 1.3 bars (0.8 to 2.2) |
| I1955 | The best setting's worst miss is 3 bars or less | 20% | 4 bars (2.5 to 6) |
| I1956 | Kept median slant minus quick out breakups is 5 points or more | 30% | +3 (-1 to +8) |
| I1957 | Both bars are met | 12% | not a size |
| I1958 | Kept settings turn earlier than 0.5 s (median `look` above 0.6) | 55% | 0.7 s (0.3 to 1.2) |
| I1959 | All four interception numbers are within 2 bars at the best setting | 50% | not a size |

## Fixed after measuring the switches, before the search
**`SETTLE` did not do what its rule says on quick outs and drags.** A full-speed 90 degree cut drifts several yards upfield, so "break out at depth D" caught them 7.5 and 8.9 yards deep against 4 real. The break point is now set early enough that the route **ends** at D (read off the route run with nobody on it). After it, median catch depths are hitch 6.4 (real 6), quick out 4.4 (4), slant 7.2 (6), drag 4.1 (4): [`gate_v3.txt`](gate_v3.txt).

**I1950 had the wrong starting point:** with default knobs the caught share where the defender is nearer was 38% on slants before `SPOT`, not two thirds (that was the 2.1 closest setting). With `SPOT` it is 24%.
