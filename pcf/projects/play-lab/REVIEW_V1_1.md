# Review of version 1.1 (strategy chat, 2026-12-29)

Version 1.1 (`e21d7410`, branch `claude/play-lab-pocket-70a7d6`): the four faults are fixed (the step test misses its rule by a hair: 1.03 points at four rushers), no setting fits, the Ravens file stays sealed. This review adds one check, made after those results, with no odds written. It scores nothing.

## The players are too slow
Top speed and burst were set by hand in version 1.

| | Top speed, burst in the lab | 40 yards at that | Combine median since 2012 |
|---|---|---|---|
| Edge rusher | 6.5 yd/s, 7 yd/s² | 6.6 s | 4.67 s (EDGE) |
| Interior rusher | 5.5, 6 | 7.7 s | 5.07 s (DT) |
| Linebacker | 7, 7 | 6.2 s | 4.62 s (LB) |

A rusher in pads who has to bend is slower than a sprinter, but not by that much.

## Does real speed fix it? Only partly
The same 640 settings each time (400 spread wide, 240 near the lab's best), 1,000 four-man plays each. Real speeds: edge 9 and 8, interior 8.2 and 7.5, linebacker 9 and 8.5; "both sides" also speeds up the blockers (linemen 6.5 and 7).

| | Settings within two error bars on all ten | Closest worst miss, in bars | Pressure on throws under 2.0 s | 2.0 to 2.5 s |
|---|---|---|---|---|
| Real football | | | 5.7% | 14.2% |
| As built | 0 of 640 | 2.3 | 0.0% | 5.1% |
| Real rusher speeds | 1 | 1.7 | 0.0% | 8.6% |
| Real speeds, both sides | 2 | 1.5 | 0.0% | 9.9% |

- **Something fits once speeds are real,** at 1,000 plays a setting; not confirmed at 10,000 plays or on five and six rushers.
- **Pressure under 2 seconds is still zero.** So slow players were not the main cause, and a way to win right at the snap is still missing.
- **The bar hides this.** The error bar on throws under 2.0 s is 4 points, so zero counts as a fit. The next version must show some.
- `RESULTS.md` says version 1's fit "leaned on movement no player has". That stands for blocked rushers (14 to 17 yd/s), but free rushers were too slow.

## Next: version 1.2 (not started)
1. Speeds and bursts from the combine, for both sides. This was part B; it moves up because the hand-set ones are wrong.
2. A way to win at the snap, shaped by the CEO's answer on where quick pressure comes from.
3. A new rule: pressure on throws under 2.0 s has to be above 2%.
4. Then the sealed Ravens test and new plays. The CEO wasn't asked to judge version 1.1's 20 plays, since its men run too slowly; I1766 moves to version 1.2.

Run: `python speedtest_v1_1.py <play lab explore folder>` with `PCF_DATA_DIR` set, about 6 minutes on four workers.
