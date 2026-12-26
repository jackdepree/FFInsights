# Testing H372 to H375: the rules (written 2026-12-26, before any real on/off gap was seen)

**Can we see it?** Yes, by a wide margin ([`can_we_see_it.txt`](can_we_see_it.txt)): a 0.6 point change in pressure, 0.015 seconds to throw, 0.08 yards a run. The danger isn't noise, it's **who gets rested when**.

## The comparison
- **Data:** participation and play-by-play, regular season and playoffs, 2016-2024. Kneels and spikes out.
- **Same man, same game:** plays with him off against plays with him on, only between his first and last play of the game, so an injury exit doesn't count. He must play 40% to 90% of those plays.
- **Held:** expected pass chance (and its square), down, distance, third and long, score, clock, field position, the offense's personnel.
- **Stars:** the 40 edge men and 40 interior men with the most sacks, hits and tackles for loss **the season before**. **Ordinary men:** everyone else at those positions.
- **The deciding number is the star's gap minus the ordinary man's gap.** Any rested lineman changes the play a little; the hunches are about great ones.
- **Error:** by game, 90% interval. Beside it: 19 copies with the star label shuffled among men, a planted effect found, and the count of seasons with the right sign.
- **Calls** (run or pass, inside runs, no-huddle) skip the first play after he leaves: he can't leave during a no-huddle, and coaches pick that moment for the down. **Gate for calls:** the sign must stay, interval above zero, when plays are sorted by whether he was off on the *play before*, whether or not he has come back.

## A part holds, fails or is unclear
**Holds:** the interval is past zero the right way. **Fails:** it isn't, and its far end is short of the size worth finding. **Unclear:** anything else.

| Hunch | Parts, and the size worth finding | Verdict |
|---|---|---|
| H372 | The change in runs called, pressure lost, and yards a run, each in units of its own spread, stars pooled | Held: calls > pressure > run yards, both gaps past zero. Failed: either gap past zero the wrong way. Else unclear |
| H373 | Inside share of runs +3 points; no-huddle +2 points | Held if both hold, failed if either fails |
| H374 | Pressure -3 points; time to throw +0.05 seconds; five or more rushers +3 points | Same. "An extra half-second" is reported as a size, apart |
| H375 | **Rusher:** edge stars, yards a run doesn't rise by 0.2 (the far end is under +0.2). **Anchor:** interior men of 315 pounds or more among the 64 busiest the season before, against other interior men, yards a run rises, size +0.2 | Same |
| I1268 | Any interior man off, yards a run rises (his own gap, no comparison) | Holds or not |

**Does it pay?** Not here. That needs a lineman's own on/off number to improve VOE or WAR's forecast, which is `shifts`' next step if anything holds.
