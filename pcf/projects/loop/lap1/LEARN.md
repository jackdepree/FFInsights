# Lap 1: what we learned

**Player props, 2026-12-22/23. Nothing passed, so there was no exam and 2026 stays sealed.** The search's log: `SEARCH.md` on branch `claude/loop-lap1-search-8186e5` (a0ea7feb).

## The betting search
- **35 of 40 tries, 5 of 5 gate runs, 0 frozen.** Ten passed 2024; random columns would have given about seven.
- **One try cleared the gate's rule and was thrown out.** Our shipped targets and carries forecast has no 2025 values. The try filled in zeros, which only leaned every line toward the under. Opus read the code and agrees.
- **The best on 2024 died:** a player's catches line against his yards line, +0.075% on 2024 and -0.008% on 2025.
- **Still a loose end:** opposing defenders out, +0.072% then +0.023%, 18 of 19 copies. It missed the bar, and splitting it by unit failed. Not a lead.
- **Claude's odds:** 40% that something passes 2025: it didn't. 10% that something holds in 2026: nothing to test.
- **What this can't rule out:** the gate misses a 3-point edge four times in ten, so small edges may exist. No big, simple one showed.

## Is the football true?
Opus redid three checks after reading the search's results. The measures and pass rules were written first ([`recheck/PLAN.md`](recheck/PLAN.md)); code and output are beside it.

| Hunch | Football | Beat the line? |
|---|---|---|
| H291: QBs depend on teammates and can lift them | **Lift is real.** When a receiver's QB changes, 0.57 yards a target follow each yard of gap between the two QBs' lift (+0.31 to +0.84; 323 receivers; beats 99.9% of shuffles). With a backup in, receivers fall 8.1% (4.9 to 11.5); with the main man back, nothing clear (-1.2%, -5.8 to +3.5). **Not through spreading the ball:** spreading is a QB's habit (r +0.36), but the spreaders lift slightly less (r -0.30, 48 QBs). **The named four don't stand out** in lift since 2016: Stafford 11th, Mahomes 22nd, Rodgers 23rd, Brady 38th of 52. The other half of the belief, the QB's own dependence, was only tried on the line | No, five tries |
| H292: calls answer the defense | **Partly.** Against a poor run defense, teams run 0.53 points more of the time for each standard deviation of weakness (+0.27 to +0.78), the spread held. No such shift in who gets the targets (WR, TE, RB all within 0.4 points of zero). The defense's fix wasn't seen: a pass defense lately poor against receivers stays poor | No, four tries |
| H293: offense is planning, defense is reaction | **The stand-in is real.** An offense's yards repeat more than a defense's within a season (0.57 against 0.39; gap +0.17, +0.06 to +0.27). That fits the belief and doesn't prove the reason. No combine data | No, one try |
| H294: the quick-catch receiver gains most from a backup | **Unclear, leaning his way:** +7.5% (-3.0 to +17.4), 845 rows | No |
| H295: bettors are slowest on an uncertain injury | **Not seen:** the line's error after a Questionable teammate is no larger than after an Out (-2.4%, -7.9 to +3.5) | No, two tries |
| H296: the QB decides who takes over | **Unclear, small if there:** r +0.038 (-0.010 to +0.085) | No |

**Why the lift check was redone.** The search compared a receiver with his own last eight games, which already hold his QB, so a steady lift reads as zero.
**What lift can't separate:** a QB from his play-caller and his line. Brady's number starts at age 39, and ranks this close together are loose.

## Where it goes
- **I1098** (new): QB lift in a receiver's season projection when his QB changes. The most useful thing the lap found, and it's for fantasy, not for betting.
- **I1099** (new): the poor run defense in our team carries forecast.
- **Closed for the next card:** one player's two lines against each other; QB change, lift and quality on receivers' props; what a defense allows by position; teammates' and own injury tags; hot hand, snap trend, volatility, home and rest, line size.
- **Open:** our own forecast against the line. It had the largest gain on 2024 (+0.088%) and was never really tested on 2025.

## Added after the CEO's reply (2026-12-22)
- **Lift per passing snap** (the CEO's measure; 418 receivers): the QB's number doesn't carry to his next receiver (slope +0.07, -0.23 to +0.38; r +0.02). Per target it does (+0.60, +0.35 to +0.85; r +0.19). Likely why: yards per snap mostly follows how often a man is thrown to, which is his role. The per-target number already uses every target on the QB's team, the exception the CEO named.
- **Purdy or Shanahan:** with the head coach held, Purdy is still 2nd of 52. Shanahan's other quarterbacks: Garoppolo +0.43, Mullens +0.22, Lance -0.02, Beathard -0.56, Hoyer -0.77, against Purdy's +0.85. So it isn't only the offense. Fit or talent can't be split while he has had one coach: H297.
- **The leaving side** (the CEO: "I would be curious about the reciprocal of the lift measure where we look at receivers that leave a qb, I think that may help Brady for example"; 328 moves): both sides count. A yard of the new QB's lift is worth +0.73 yards a target (+0.37 to +1.10) and losing a yard of the old QB's costs 0.48 (0.13 to 0.86). By how far his own leavers fall against the usual fall: Josh Allen (5 leavers) and Matt Ryan are missed most, Stafford 5th of 47 (-0.73, -1.12 to -0.38), Rodgers 17th (-0.18, -0.75 to +0.35), Brady 41st (+0.50, -0.13 to +1.04), Mahomes 42nd (+0.56, -0.63 to +1.30). So it helps Stafford's case, not Brady's. Where a leaver goes is mixed in: Garoppolo and Mullens rank last (many of their receivers moved on to a better QB on the same team), and Brady's 2022 receivers went to Baker Mayfield's good 2023.
- **The audit:** [`AUDIT.md`](AUDIT.md).
