# Pocket 1.0: two dice-roll stand-ins, a visible miss, and a wider search (rules and odds, before any code)

The strategy chat's brief under the CEO's standing instruction ([`../MVP.md`](../MVP.md) on main): a first complete version by a wider search, with more randomness in the basic layers.

## Three switches (each off reproduces 1.8)
| Switch | Rule | Status |
|---|---|---|
| `late` | A rusher still blocked at 2.5 s or later wins on a die: chance per second `late` x exp(0.51 x the matchup margin the lab already uses for how hard he pushes). He is then free, like any other winner. | **A stand-in.** No experiment may ask why a late win happens. If the CEO says how it happens, their answer replaces it |
| `headon` | The first try of a man nobody blocked succeeds with chance `psf`, not `ps`. "Head on" is read as every unblocked man's first try (a judgment) | The CEO: play 2 "probably should be credited with a sack". No number given, so it is searched |
| `dodge` | After a miss, for 0.3 s: half the time the rusher carries on past, in the direction he was going; half the time the quarterback steps sideways, away from him, at 3.5 yd/s | **A stand-in for a picture**, and a judgment |

The share of plays with an unblocked man is the existing setting `bust`, now drawn freely.

## The search
**1,000 combinations** (fewer only if the time runs out, and then said). Combination i takes setting i mod 400 of the 1.2 search's 400 (`keep3_sets.npy`, read only) for lw, v0, R, lr, k, d, ps, snap, and draws new (seed 111):

| Setting | Range |
|---|---|
| `late` | 0.01 to 0.4 per second, even on a log scale |
| `psf` | 0.4 to 0.95 |
| `bust` | 0.02 to 0.35 |

**Ten numbers fitted**, four rushers, real 2023-2024, **screens left out** (the lab has none; the fit has always used this sample): pressure 29.0 ± 1.5, sack 7.5 ± 0.7, pressure by time to throw 5.6, 11.9, 19.3, 27.9, 62.1 ± 4, sack time 10th, middle, 90th 2.43, 3.19, 4.66 s ± 0.44, 0.25, 1.08. Pressure under 2.0 s must be above 2%. (The "6.3% real sacks" I quoted before counts screens; it is not the same sample as these.)

**Two numbers held out,** never used to choose: the **five-rusher pressure rate and sack rate**, same seasons, no screens. They are not untouched: the first pocket version opened five-rusher numbers.

**Stages:** screen all at 2,000 plays (seed 11), pass if every number is within 2.6 bars. The best 80 by their worst number are re-run at 10,000 (seed 12).

**"Fits about as well as the best"**, fixed now: every number within 2.0 bars **and** worst miss no more than 0.5 bars above the best combination's. If over 30 do, the 30 lowest. If under 10 do, all of them. No bar is loosened.

**Planted check, read before the real scoring:** the first combination (in order) whose screen sack rate is 6 to 10% and pressure 24 to 34% is played at 10,000 plays with seed 99. Those are the fake real numbers. The search passes if that combination is kept by the rule above.

**If none fits:** say which number blocks it and stop. **If some fit:** write them to `pocket_1.0.json`, then the gate once, the held-out numbers, and a page of six plays, play i using kept setting i (evenly spaced), sacks on, each with its own real throw time.

## Odds (Claude, 2026-12-30, before any code)
| | Bet | Odds |
|---|---|---|
| I1941 | The planted combination is kept | 75% |
| I1942 | At least one combination fits all ten | 35% |
| I1943 | Median kept setting's five-rusher pressure is within 4 points of real | 30% (if any fit) |
| I1944 | Median kept setting's five-rusher sack rate is within 1.5 points of real | 35% (if any fit) |
| I1945 | The CEO calls 5 or more of the 6 pocket 1.0 plays believable | 45% (if a page is drawn) |
