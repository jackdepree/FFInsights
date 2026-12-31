# Running plays, version 2.2: rules and odds (written before the code, 2026-12-30)

Changes to [`RULES_V2_1.md`](RULES_V2_1.md). One switch.

## What was traced (no rule change)
On play 4 of the 2.1 page the nose tackle beats the center at 1.6 s and cannot see the back (a body is within 0.4 yd
of his line of sight until 3.0 s). A defender who cannot see runs at the last spot he saw the back, standing still.
His last sight was before the handoff, at the back's starting spot, so he runs there while the back goes the other
way. No block or push is acting on him.

On 2,000 plays (seed 8420, [`away_v21.txt`](away_v21.txt)), a free box defender moves away from the back for more
than 0.5 s on 30 / 35 / 28% of plays (box 6 / 7 / 8); 2.0 reads 33 / 38 / 31%. By cause in 2.1
([`away_why_v21.txt`](away_why_v21.txt)): cannot see him, last sight over 3 yd out 60%; cannot see him, sight within
3 yd 19%; still turning 12%; steering round bodies 8%; aim point away from him 1%.

## The switch: `SEES_FREE`
From the handoff, a front or box defender with **no blocker on him** sees the back. He then runs at where the back is
going to be, by the rules already there, within the speed and turning he already has. Before the handoff, and for a
man still locked with a blocker, sight is unchanged. Safeties already always see; corners already use the back.
This is a judgment: a free man 1 to 10 yd from the ball carrier finds him. Nothing is fitted.

Not changed: turning, steering round bodies, the kicked end staying home, a linebacker's aim when far from a back
behind the line, a linebacker's short delay after he regains sight.

## "Breaks free", counted only
On the gate plays: how often a box defender (blocked or not) is within 2 yd of the back when "breaks free" turns
true, and at any time after. The rule is not changed.

## Runs
Gate on seed 8212 (the 2.1 seed), 16 lines, once, then the same plays with the switch off (2.1). No tuning of any
other part. The moving-away count again on seed 8420. New page, seed 8313, six plays.

## Bets
| Bet | Odds |
|---|---|
| Plays with a moving-away man, box 7: under 15% | 70% |
| Lines passed, of 16 | 13 (11 to 14) |
| Stuffed, box of 6, still fails | 85% |
| Linemen's share of short tackles still fails | 85% |
| Stuffed, boxes of 7 and 8, both still pass | 70% |
| "Breaks free" true with a box defender within 2 yd, at any time | over half of the plays where it turns true: 55% |
