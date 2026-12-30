# Play lab: the shape of the pocket (version 1.3 brief)

**Status:** set by the strategy chat, 2026-12-30, after the CEO watched version 1.2's 20 plays. It comes **before** the blitz path and the quarterback's decisions, because both depend on where the bodies are.

## The CEO, word for word
> I am noticing that the pocket seems very tight and very far away from the quarterback. A lot of times the pocket will collapse, but there isn't exactly pressure onto the quarterback because then it becomes the quarterback's job to move within the pocket and stay calm and not get hit. So I think the pocket mechanics are a little different. I think the offensive line is almost too good in the sense that they hold their ground really, really well. from what I see watching all these SAC plays and charting the times, I'm seeing that a lot of times the tackles will let the edge defender or edge pass rusher go all the way around them and even all the way make a half circle behind the quarterback. But in these simulations that I'm seeing, these 20 plays, they all stop about 2 to 3 yards away from the line of scrimmage, where in reality, usually not always, but the edge rusher will be given more room to use by the tackle, because the tackle isn't necessarily just trying to hold them in one spot. The tackle is just trying to keep them away from the quarterback. And so if the tackle decides that, hey, they're going on the outside, instead of trying to bull rush me straight ahead, they're going on the outside, they're trying to hit the edge, they're going to go around me, I'm just going to give them room to keep going around, but so far around that they're going to go around the quarterback too.

**Answered since (2026-12-30):** the path mix, the depth behind the quarterback and the time after a miss are in [`CEO_ANSWERS.md`](CEO_ANSWERS.md), and replace "asked of the CEO" below.

## The lab does what they saw
Strategy chat's check, version 1.2, four rushers, throw held back, 1,500 plays at each of three final settings:

| At 2.5 s | Lab |
|---|---|
| Blocked edge rusher's depth behind the line | 2.0 to 2.5 yards (middle; deepest tenth 2.3 to 3.4) |
| His width from the center | 2.2 to 2.4 yards; he **starts** 4.3 wide, so he is squeezed inside |
| His distance from the quarterback | 6.0 to 6.5 yards |
| Quarterback's depth | 8 yards, and he never leaves the spot |
| Edge rushers level with or behind the quarterback | 4 to 6%; none before 2.0 s |

**Why:** a blocked rusher has one move, pushing straight at the quarterback, and the blocker's one job is to stand on that line. "Going around" does not exist. He is stuck until a die frees him.

## What to build, one change at a time
Measure after each change, so we know which one did what.
1. **The rusher picks a path:** around the outside, straight through, or back inside. Edge men mostly choose the outside; the mix is **the CEO's to say** (asked 2026-12-30). Until then use a stated default and label it ours.
2. **The tackle guards the quarterback, not a spot.** He gives ground, stays between his man and the quarterback, and against the outside path rides him deeper and wider. Winning means the rusher runs **past** the quarterback's depth, out of reach. Contact slows the rusher; it no longer pins him.
3. **How the rusher wins:** he turns the corner tighter or faster than the tackle can ride him (speed against feet), drives him back (power against strength), or comes back inside when the tackle has gone too wide. Prefer movement to the "beaten" die. If the die can go, drop it.
4. **A rusher who ran past, or who missed, is still alive.** He turns under the speed rules and comes back from behind. How long that takes: asked of the CEO.
5. **The quarterback moves in the pocket:** up when men go around him, a slide when one side caves in, using only what he can see. No scrambling and no smarter decisions yet. A collapsed pocket is not by itself a pressure.

Keep 1.2's movement rules (top speed, no instant turns, nobody through a body, sight). `snap` goes. The rule that a missed man can't be picked up stays, still unanswered by the CEO.

## How we'll know
**First, the picture (gate, before any tuning).** With the throw held back, the session writes ranges down before running and shows: the blocked edge rusher's depth, width and distance at 1.5, 2.5 and 3.5 s; and the share of blocked edge men who go behind the quarterback. Compare with the table above. There is no free tracking data, so **the judge of the picture is the CEO's eye, not a number.** Say so.

**Then the numbers.** Re-tune on the same ten four-man targets as 1.2. More rules can fit more, so report how many settings fit and how loosely; don't add a knob without a knob-off test; ties go to the simpler version.

**Held back, never tuned to:**
- **Yards lost on four-man sacks** (free play-by-play). Where a sack happens is the most direct free sign of pocket depth, and version 1.2 can hardly vary it. Say first whether anyone has seen the split by number of rushers. Write the plain rule to beat before opening it.
- 3, 5 and 6 rushers, already seen, reported only. The blitz's own fix comes after.
- The Commanders', Ravens' and Broncos' sack times are all used. They can't be a fresh test again.

**The CEO's page:** 20 plays, half with pressure, drawn by seed and said so on the page. Bet first.

## Rules
Rules, ranges and odds committed before each run. Seasons through 2024 only. Exploration: no package code, no merge, no push. Ideas I1818-I1829, findings F1860-F1879. If the picture gate fails twice, stop and report.
