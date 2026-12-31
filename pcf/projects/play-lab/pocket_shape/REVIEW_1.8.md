# The CEO's review of the 1.8 page (2026-12-30), word for word

Play lab pocket, build v1.8
Play 1 (4 rushers, BALL GONE): believable | tackle ground: yes | QB moves: yes | Edge rushers' depth: right | Inside push: right
Play 2 (4 rushers, BALL GONE): unsure | tackle ground: yes | QB moves: - | left defensive tackle probably should be credited with a sack here, the qb must have made a really good move to avoid the sack if not.
Play 3 (4 rushers, BALL GONE): believable | tackle ground: yes | QB moves: - | Inside push: too little
Play 4 (4 rushers, BALL GONE): believable | tackle ground: yes | QB moves: yes
Play 5 (4 rushers, SACK): believable | tackle ground: - | QB moves: - | When the QB moves: right
Play 6 (4 rushers, SACK): believable | tackle ground: - | QB moves: -

## Play 2, traced (`trace_play2.py`, [`trace_play2_1.8.txt`](trace_play2_1.8.txt); nothing changed)

**There is no good move in the model.** The unblocked left tackle arrives at 4.5 yd/s and tries at 2.2 s from 0.72 yd. A try works 57% of the time at these settings, and this one did not: a die, with nothing on screen to show why. The quarterback then speeds up from under 1 to 3 yd/s and is 1.2 yd away when the tackle has recovered at 2.7 s. The tackle has almost stopped. His next try, at 3.6 s, comes after the ball has gone at 3.4 s.

So two things are missing: a miss that looks like something (a dodge, a whiff), and perhaps a better chance for a man who arrives unblocked and straight. Neither is built.
