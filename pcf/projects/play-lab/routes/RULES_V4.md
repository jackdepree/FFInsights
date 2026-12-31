# The whole coverage side, version 4: rules, checks and bets

**Written 2026-12-30, before any version 4 code or real number.** The strategy chat's call, under the CEO's direction to reach a first version with all 22 players ([`../MVP.md`](../MVP.md), on `main`). One receiver against one corner is frozen at round three ([`RESULTS_V3.md`](RESULTS_V3.md)). Version 4 is **five receivers against seven coverage defenders, no pass rush**. It keeps to the interface in `JOIN_POCKET_ROUTES.md` (branch `claude/play-lab-next-29d3a8`). Every number below marked *hand* is Claude's figure, not measured.

## The real checks, split before anything is computed
Pass attempts to any eligible receiver, regular season, no sacks or spikes, lineman-touched passes left out.

| | Numbers | Status |
|---|---|---|
| **Fitted** (may set a knob later; judged by the bar) | 2023-2024: caught, picked, broken up, **man and zone apart**, on hitch, quick out, slant, drag, in (dig), deep out, go, swing | Man hitch, quick out, slant and drag (WRs only) seen in rounds 1-3. Zone and go opened now |
| **Held out, not computed** | 2023-2024 **post and corner**, man and zone | The lab runs both routes; their real rates stay closed |
| **Held out, not computed** | **All of 2021-2022**, and NGS average separation | Never opened |
| **Inputs** | Route mix of targets (sets how often each combination is called), time to throw (the clock), cushion | So share of targets is **not** an independent check |
| **Compared, fits nothing** | Share of targets, median depth of throw and median time to throw, by route | |

**The bar (the plan's "roughly right"):** on the fitted routes, no route's catch rate, man or zone, off by more than **8 points**; and slants broken up **more than drags and more than quick outs**. Every miss is reported.

**No search.** Knobs stay at their hand defaults (the `KNOBS` of round three). Nothing is tuned until the rules run and look right.

## The play
| Part | Rule |
|---|---|
| **Field** | Ball in the middle; quarterback 7 yards back. Sidelines 26.65 yards each way. Step 0.05 s |
| **Lineup** | Split end at -19, slot at -10, tight end at +5, flanker at +19, back 6 yards deep beside the quarterback (either side, a die). All *hand* |
| **Routes** | Hitch, quick out, slant, drag, go, in, deep out, post, corner for the four on the line; swing and angle for the back. Each is a few waypoints run at full speed, braking into cuts. Break depths vary by about a yard (a die). *Hand* |
| **Combinations (judgments)** | Seven: slant-flat, mesh, stick, four verticals, flood, dagger, smash. Each gives all five a route and the quarterback an order to read them in. **How often each is called** is solved so that the mix of routes run matches the real mix of routes targeted |
| **Cover 1** | Man on all five (press or off on the four on the line, with a jam). One safety deep, shading the deepest receiver. One spare linebacker in the short middle who takes the nearest crosser. Man rules are round three's: a delay in what they see, a good or poor read of the break, look back only hip to hip |
| **Cover 3** | Three deep thirds (two corners and the safety) staying over the deepest man in their third; four underneath areas (two curl-flat, two hook) who lean on the nearest receiver in their area and pass him on when he leaves |
| **Coverage share** | Cover 1 on man snaps, Cover 3 on zone snaps, at the real man share |
| **Quarterback** | Throws on a clock drawn from real throw times. At that moment he takes the first receiver in his order who looks open (2 yards of room where the ball would arrive, give or take) and whose route is far enough along; if none, the most open |
| **Ball** | Led to where the receiver will be, with round three's placement error. The receiver adjusts what he can in the air |
| **At the catch** | Every defender near the ball has a die (round three's chance by distance, with the edge for being nearer). Every defender in the throwing lane can get a hand on it |

**Interface.** In: dice, coverage, combination, and optionally a throw time per play and the quarterback's spot (the pocket's to give). Out: `t_want` (the clock), who was thrown to, and the result. **One change to the join design:** an early throw under pressure can now go to any of five receivers, not only the one route.

## Bets (untuned knobs)
| Idea | Claim | Odds | Middle and 80% range |
|---|---|---|---|
| I1960 | Every fitted catch rate, man and zone, is within 8 points of real | 3% | 3 of 16 cells off by more than 15 points |
| I1961 | Slants are broken up more than drags and quick outs (all coverage pooled) | 40% | slant minus drag 0 points (-6 to +7) |
| I1962 | The lab catches more against zone than man, pooled over routes | 70% | +6 points (-3 to +14) |
| I1963 | Median time to throw by route is within 0.4 s of real on 6 of the 8 fitted routes | 25% | 4 of 8 (2 to 7) |
| I1964 | Share of targets is within 5 points of real on 6 of the 8 fitted routes | 45% | 5 of 8 (3 to 8) |
| I1965 | Median depth of throw is within 2 yards of real on 6 of the 8 | 55% | 6 of 8 (4 to 8) |
| I1966 | 5,000 plays of one coverage take under 60 s on one process | 90% | 15 s (5 to 45) |
| I1967 | The lab's catch rate over all throws is within 8 points of real | 45% | off by 9 points (2 to 20) |

## Changed after the first run (two faults in how the rules were written; no knob tuned)
1. **The quarterback judged room wrongly.** It compared where the receiver would be with roughly where the defenders stood, so every deep route looked wide open (median 10 yards of room). He now takes the room each man has as he looks.
2. **Slants never sat down** and were caught 23 yards downfield. They now sit at about 8 yards, and the angle route sits the same way.
3. **Small geometry:** routes still running at the end of their points now carry straight on (they circled), nobody runs over the sideline, a ball past it is out of bounds, and the drag runs flatter.

The first run, before any of these: catch rate 82.5% against 67.2 real; slants, drags and quick outs broken up 10.3, 3.5 and 6.7% of the time.
4. **Added when the first page was checked:** the quarterback does not throw a ball that would land more than 40 yards downfield (*hand*). Deep routes stayed live however long he held, and two of six plays were thrown 45 and 66 yards.
