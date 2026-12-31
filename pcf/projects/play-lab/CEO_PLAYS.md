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

# Version 1.2: the CEO's verdicts

Viewer build v1.2 (`explore/viewer3.html`), 2026-12-30. Relayed by the strategy chat: every play "believable" except plays 2 and 13, whose notes are word for word. The other lines are filled in from the viewer.

```
Play lab pocket, build v1.2
Play 1 (4 rushers, THROWN CLEAN): believable
Play 2 (4 rushers, PRESSURE, BALL GONE): unsure | left end seems to really struggle to recover after the qb broke the first sack attempt
Play 3 (6 rushers, THROWN CLEAN): believable
Play 4 (4 rushers, THROWN CLEAN): believable
Play 5 (4 rushers, THROWN CLEAN): believable
Play 6 (5 rushers, THROWN CLEAN): believable
Play 7 (4 rushers, THROWN CLEAN): believable
Play 8 (6 rushers, THROWN CLEAN): believable
Play 9 (5 rushers, THROWN CLEAN): believable
Play 10 (4 rushers, THROWN CLEAN): believable
Play 11 (3 rushers, SACK): believable
Play 12 (4 rushers, THROWN CLEAN): believable
Play 13 (4 rushers, PRESSURE, BALL GONE): unsure | the left end got so close to making a sack but the qb still got away, this can happen but it seems unlikely
Play 14 (4 rushers, THROWN CLEAN): believable
Play 15 (5 rushers, THROWN CLEAN): believable
Play 16 (6 rushers, THROWN CLEAN): believable
Play 17 (4 rushers, THROWN CLEAN): believable
Play 18 (4 rushers, THROWN CLEAN): believable
Play 19 (4 rushers, THROWN CLEAN): believable
Play 20 (3 rushers, THROWN CLEAN): believable
```

**Count:** 18 believable, 2 unsure, 0 wrong, of 20. Outcomes: 1 sack (play 11), 2 pressure with no sack (plays 2 and 13), 17 thrown clean.

**This is weaker than it looks.** The set was easier than version 1's: 1 sack against 6 of 19 answered last time, and 17 clean throws, where little happens to object to. Both plays with pressure and no sack were marked unsure.

## The cause of both notes: a fault in our rules
A rusher who reaches the QB and misses is out for the rest of the play: `sim3.py` latches `missed` (line 226) and then sets his wanted speed to zero (line 306). Versions 1 and 1.1 do the same. The QB also barely dodges: he only drops to his set point, and otherwise moves only when bodies push him.

Checked on 4,000 four-man plays under each of three final settings (`ps`, the chance a reach brings the QB down: middle 0.47).

| | Strategy chat | Claude's re-run (seed 77) |
|---|---|---|
| Of plays where a rusher reaches the QB, at least one misses | 38-49% | 48-64% |
| Of plays with a miss, still end in a sack | 10-12% | 9-12% |
| Ball alive after the first miss, median | 0.7-1.3 s | 0.5-0.9 s |
| Same, longest tenth | over 2.6 s | over 1.6 to 2.8 s |

The two used different settings and draws, and may count "a rusher reaches the QB" differently (mine counts plays). Both say misses are common, most such plays do not end in a sack, and the ball then stays alive long enough to watch a man stand there.
