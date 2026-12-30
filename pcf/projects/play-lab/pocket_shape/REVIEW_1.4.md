# The CEO's review of the 1.4 page (2026-12-30), word for word

Play lab pocket, build v1.4
Play 1 (4 rushers, BALL GONE): believable | tackle ground: yes | QB moves: yes
Play 2 (4 rushers, SACK): believable | tackle ground: yes | QB moves: yes
Play 3 (4 rushers, SACK): believable | tackle ground: yes | QB moves: yes
Play 4 (4 rushers, BALL GONE): no verdict | tackle ground: - | QB moves: - | Edge rushers' depth: too deep | Inside push: too little | When the QB moves: right
Play 5 (4 rushers, BALL GONE): unsure | tackle ground: - | QB moves: - | qb should have been sacked earlier by the left defensive tackle. the ldt beat he pass block and got to the qb but the sack was not triggered in time.
Play 6 (4 rushers, BALL GONE): believable | tackle ground: yes | QB moves: - | Edge rushers' depth: too deep

## What play 5 shows: a bug since the first version

**A rusher nobody blocks can never sack.** The simulator marks a man free only when he beats a block, and a sack needs a free man, so an unblocked rusher is never free. In play 5 nobody blocked the left tackle: he is within the 0.9 yd sack distance from 2.25 s, ends 0.25 yd from the quarterback at 3.5 s, and no tackle is ever tried ([`trace_play5_1.4.txt`](trace_play5_1.4.txt), `trace_play5.py`).

- It holds in every version checked (no switches, 1.2, 1.3, 1.3d, 1.3f, 1.4) and comes from `explore/sim3.py`.
- 21.5% of plays have an unblocked man (first gate setting). In 2,000 plays held 8 s none of the 430 was ever marked free.
- So every sack rate reported for the pocket is too low by some unmeasured amount, the fitted settings were fitted with the bug in, and the 1.4 trace of missing late sacks did not see it.
- **Not fixed here.** A fix is a new version: rules first.
