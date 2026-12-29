# The CEO's verdicts on the 20 watched plays

Viewer build v1b, pasted 2026-12-29, word for word. Play 14 has no verdict in the paste.

```
Play lab pocket, build v1b
Play 1 (4 rushers, THROWN CLEAN): believable
Play 2 (4 rushers, PRESSURE, BALL GONE): wrong | left end moves much too quickly and then suddenly stops before tackling the quarterback.
Play 3 (4 rushers, THROWN CLEAN): believable
Play 4 (4 rushers, SACK): believable
Play 5 (4 rushers, THROWN CLEAN): believable
Play 6 (5 rushers, SACK): unsure | left defensive tackle moves too quickly past the center and left guard.
Play 7 (5 rushers, SACK): wrong | left defensive tackle bounces off of other players too quickly
Play 8 (4 rushers, PRESSURE, BALL GONE): believable
Play 9 (4 rushers, THROWN CLEAN): wrong | right defensive tackle moves way too fast past the right guard.
Play 10 (4 rushers, THROWN CLEAN): believable
Play 11 (6 rushers, SACK): believable
Play 12 (5 rushers, SACK): believable
Play 13 (4 rushers, THROWN CLEAN): believable
Play 15 (4 rushers, THROWN CLEAN): believable
Play 16 (5 rushers, THROWN CLEAN): unsure | right guard reacts quite quickly even though the right guard is behind the center and can not see the blitzing linebacker
Play 17 (4 rushers, THROWN CLEAN): believable
Play 18 (4 rushers, THROWN CLEAN): believable
Play 19 (4 rushers, SACK): believable
Play 20 (4 rushers, THROWN CLEAN): believable
```

**Count:** 14 believable, 2 unsure, 3 wrong, of 19.

## What the flagged plays show (Claude, traced from the same plays)
| Play | Complaint | What the sim did | Cause |
|---|---|---|---|
| 2 | End too fast, then stops dead | Held, driving his blocker back at 10 yd/s, then 0 | No speed limit on the push; a "stood up" man stops instantly (no momentum) |
| 9 | Tackle way too fast past the guard | Still held, moving at 14 to 17 yd/s | No speed limit on the push |
| 6 | Tackle too quick past centre and guard | Held, moving at 8 yd/s, then wins | Same |
| 7 | Tackle bounces off players | Wins at 0.75 s moving at 8 yd/s, then swings 5 yards wide | Carries the push speed out of the block and cannot turn |
| 16 | Guard reacts to a blitzer he can't see | Every lineman knows every assignment at the snap | No sight or reaction time |

**The main one is a fault in the rules.** A held rusher moves at `v0 × exp(k × (power − strength) / 2)` with no upper limit, so a strong rusher on a weak blocker goes faster than any man can run. With the middle kept setting that is faster than an interior rusher's top speed (5.5 yd/s) in about 6% of match-ups, about 1 play in 4. No test checked speeds.
