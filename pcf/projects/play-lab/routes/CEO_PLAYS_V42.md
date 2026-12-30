# The CEO's grades: version 4.2's six plays

**Given 2026-12-30** on [`viewer_v42.html`](viewer_v42.html). Word for word, as pasted:

```
Play lab five against seven, build v4.2
Play 1 (Cover 1: quick out, CAUGHT): routes: yes | coverage: too loose | quarterback choice: yes | throw: right
Play 2 (Cover 1: quick out, BROKEN UP): believable: unsure | coverage: right | quarterback choice: no | notes: The linebacker is super slow to get to the running back. The qb could have thrown to either “h” or the running back.
Play 3 (Cover 1: quick out, CAUGHT): believable: no | notes: The linebacker that follows the running back starts his coverage oddly by shifting the opposite direction of the running back’s route. “Z” was wide open, the cornerback on Z was able to completely rewrite their own mistake in the coverage which is unlikely after such a strong beat by z.
Play 4 (Cover 3: quick out, CAUGHT): believable: yes | routes: yes | coverage: too loose | quarterback choice: no | throw: right
Play 5 (Cover 3: slant, CAUGHT): believable: yes | notes: Very risky throw by the qb. “Z” also looked open here. Same with the running back; they were open too.
Play 6 (Cover 3: go, OUT OF REACH): believable: yes | routes: yes | coverage: too loose | throw: too late | result: yes | notes: When the qb threw the ball a lot of defenders froze as if they thought the ball was going to them instead of over their heads.
```

**Count:** believable on 3 plays, unsure on 1, no on 1, not marked on 1. The first version's bar is 5 of 6: **not met**.

## What each complaint traces to (checked in the play data, nothing changed)
| Complaint | Found | Cause |
|---|---|---|
| Plays 2, 3: linebacker slow to the back, starts the wrong way | **Confirmed.** He moves inward for about 1 s while the back runs out, and is 5 to 10 yd behind | The man rule keeps him on his man's inside, but he lines up outside the back, so he steps in first |
| Plays 2, 4, 5: the quarterback passed up an open man | **Confirmed.** Play 2: back 9.9 yd open. Play 4: X 8.2, back 10.5. Play 5: Z 7.0, back 12.3 | He takes the first man in his order with enough room and **never compares**; the back is read last |
| Play 3: Z wide open | **Confirmed:** 6.6 yd at the throw | The same rule: the quick out came earlier in the order |
| Play 3: Z's corner fully recovered | **Confirmed:** the gap goes 6.5 to 3.8 yd in half a second | He reads the break after a short lag and loses no speed turning, while Z slows to cut |
| Play 5: very risky throw | Thrown at 0.9 s, faster than real passers | His "room" counts where defenders are now, not who can reach the ball's path |
| Play 6: defenders froze at the throw | **Confirmed:** three underneath men drop to about 2 yd/s | Once he sees the ball, each defender moves only as fast as needed to arrive with it |
