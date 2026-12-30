# Pocket 1.8 refit: rules, before the refit is run (2026-12-30)

**Why:** 1.8's sacks are 9.7% of dropbacks against 6.3% real ([`sacks_1.8.txt`](sacks_1.8.txt)). The strategy chat asked for a refit holding the sack rate, the time split and pressure together.

**Settings:** only the 400 the 1.2 search re-ran at full size (`keep3_sets.npy`, read only).

**Targets, all the fit's own (`tune3.json`), no new one:**
- **sack rate** 7.5% ± 0.7 (the fit's clock and sample; the real 6.3 is another sample and is reported, not targeted);
- **time split:** sack time 10th, middle, 90th 2.43, 3.19, 4.66 s ± 0.44, 0.25, 1.08. These come from 46 charted sacks and mix four, five and six rushers. 1.6's refit left them out for that reason; here they are in, because the time split was asked for;
- **pressure** 29.0% ± 1.5 and by time to throw 5.6, 11.9, 19.3, 27.9, 62.1 ± 4;
- pressure under 2.0 s above 2%.

**Steps:** 1.8 rules, four rushers. Screen 400 at 2,000 plays (seed 11): kept if all ten are within 2.6 bars. Re-run those at 10,000 (seed 12): **fits** if within 2.0.

**If any fit:** ten evenly spaced, then the gate, sacks and page with them. **If none fits:** keep the old settings; report the nearest, how many settings meet each number, and **how many would pass with each one number dropped** (which number is stopping it). No bar is loosened.

Odds: I1939, 5% that any fits (written before the switch was built).
