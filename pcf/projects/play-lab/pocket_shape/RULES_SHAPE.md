# Version 1.3, the shape of the pocket: rules (written 2026-12-30, before any version 1.3 run)

Brief: `POCKET_SHAPE.md` on `main` (commit 81376824; the CEO's words in full). Starting code: **version 1.2's `sim3.py`**, copied to `sim5.py`, not the blitz branch's `sim4.py`. With every change off, `sim5` must equal `sim3` (a test). Exploration: no package code.

**Seen when written:** everything from 1.2 and the blitz fix, and the strategy chat's table of where 1.2's blocked edges are at 2.5 s. **Not seen:** any 1.3 number, any sack-yards number by rusher count.

## The five changes, each a switch, added in this order
1. **`path`.** Each edge rusher picks at the snap: **outside** (70%), **through** (20%) or **inside** (10%). *Our default; the CEO has been asked.* Interior men and linebackers go through, as now. Outside: he aims at a corner point level with a spot 0.5 yards in front of the quarterback and 2.5 yards to his side, then turns to the quarterback. Inside: he first aims 1.0 yard from the middle, 1.5 yards behind the line.
2. **`ride`.** Contact **slows** him and no longer pins him: blocked, he moves along his own path at **3.5 yd/s** in an even match (ours), faster or slower with the match-up (speed against feet for an edge, power against strength inside, the 1.2 weights). His blocker stays between him and the quarterback, giving ground.
3. **`move`.** The "beaten" die and the stun go. A man is free when he gets **1.5 yards** from his blocker, or is 0.3 yards nearer the quarterback than the blocker is. A better speed-against-feet edge turns a tighter corner (2.5 − 0.5 × the gap, between 1.5 and 3.5 yards). If his blocker gets 0.4 yards wider than him, an outside rusher comes back inside.
4. **`again`.** A man who misses the sack is up after **1.0 s** (ours; the CEO has been asked) and comes again, with a fresh sack die.
5. **`qb`.** He **steps up** (2.5 yd/s, no closer than 6 yards behind the line) when a rusher he has seen is within 1.5 yards of his depth and wide of him, and **slides** up to 1.5 yards away from a side where a rusher he sees is within 3.5 yards. He only reacts to men in his field of view, and remembers them. A blocked man counts as pressure only within 1.5 yards, so a collapsed pocket is not by itself a pressure.

`snap` goes. A missed block still can't be picked up (unanswered by the CEO). Speed limits, contact and sight are 1.2's.

## The picture gate (before any tuning)
Throw held back, no sacks, four rushers, 1,500 plays at each of 10 of 1.2's fitting settings (every 20th). Those settings give only `bust`, the pressure distance and the double-team factor; the new numbers are the fixed ones above. **Blocked edge** means an edge rusher somebody took at the snap. Middle values:

| Line | 1.2 does | Must be |
|---|---|---|
| Depth behind the line at 2.5 s | 2.0 to 2.5 yd | **4.5 to 8.5 yd** |
| Width from the center at 2.5 s | 2.2 to 2.4 yd | **3.3 to 6.0 yd** |
| Distance from the quarterback at 2.5 s | 6.0 to 6.5 yd | **2.5 to 5.5 yd** |
| Share who get level with or behind him by 4 s | under 10% | **25 to 60%** |

All four must pass. Depth, width and distance at 1.5 and 3.5 s are reported. A first failure allows one stated fix; a second stops the work. **These ranges are my reading of the CEO's words. There is no free tracking data: the judge of the picture is the CEO's eye, not a number.**

## After the gate
A page of 6 plays with an edge going around, throw held back, drawn by seed. **Then stop for the strategy chat's review.** No re-tune and no sack yards until it replies. The plain rule for four-man sack yards is written before those are opened; this session has not seen them.

## Bets (Claude, before any run)
| Idea | Claim | Odds | Middle | 80% range |
|---|---|---|---|---|
| I1818 | The picture gate passes on its first run | 30% | 3 of 4 lines | 2 to 4 |
| I1819 | It passes within its two tries | 65% | | |
| I1820 | `ride` moves the depth at 2.5 s more than any other change | 70% | +2.5 yd | +1 to +4 |
| I1821 | With the die gone (`move`), interior rushers still beat their man by 4 s in at least a tenth of plays | 30% | 6% | 1 to 20% |
| I1822 | After a re-tune (later), the ten four-man numbers still fit | 45% | | |

## Run 1 (`gate_run1.txt`): failed, 3 of 4
Depth 6.8, from the quarterback 2.65, behind 51%: pass. **Width 2.2 yd: fail** (needs 3.3 to 6.0). The "1.2 as it was" row in that file is **not exactly 1.2**: only three of 1.2's knobs are taken from its settings and the rest are defaults.

## The one fix (written before run 2)
The corner an outside rusher aims for was 2.5 yards beside the quarterback, inside where he starts (4.3), so he cut inward from the snap. **Now he goes up the field at his own starting width and turns at the quarterback's depth.** A faster edge against slower feet still turns tighter: start width plus (corner − 2.5), so 1.0 yard either way. Nothing else changes, and the gate lines stay.

**Bet for run 2 (Claude):** all four pass, 65%. Width at 2.5 s: middle 3.8 yd, 80% 3.2 to 4.6.
