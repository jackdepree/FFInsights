# Play lab step 1, the pocket: rules (written 2026-12-29, before any 3-, 5- or 6-man outcome was opened)

Exploration. Code in [`explore/`](explore/). Design: [`KICKOFF.md`](KICKOFF.md).

**What had been looked at when these rules were written:** four-man outcomes for 2018, 2022, 2023 and 2024, and how many dropbacks each rush size has (row counts only).

## Bodies and jobs
A flat field in yards. The line of scrimmage is y = 0, the offense is behind it (y < 0). Steps of 0.05 s.

| Body | How many | Starts | Top speed, burst | Job |
|---|---|---|---|---|
| Linemen (LT, LG, C, RG, RT) | 5 | x = -3, -1.5, 0, 1.5, 3; y = -1 | 4.5 yd/s, 6 yd/s² | Get between his rusher and the QB. A spare man helps the nearest engaged rusher |
| Back | 1, only on 6-man rushes | beside the QB | 6 yd/s, 7 yd/s² | Takes the sixth rusher |
| QB | 1 | y = -5, drops to y = -8 | 4 yd/s, 5 yd/s² | Drop, then throw at a drawn time; get rid of it sooner under pressure |
| Edge rushers | 2 | x = ±4.3, y = 1 | 6.5 yd/s, 7 yd/s² | Go to the QB |
| Interior rushers | 2 (1 on 3-man) | x = ±1.4 (0 on 3-man; 3-man ends at ±3.6) | 5.5 yd/s, 6 yd/s² | Go to the QB |
| Blitzing linebackers | 1 (5-man), 2 (6-man) | x = ±2.2, y = 4.5 | 7 yd/s, 7 yd/s² | Go to the QB from depth |

- **Blocking rule.** Rushers are sorted left to right and matched to linemen in order, picking the match with the least total sideways distance. Each spare lineman helps the rusher whose own blocker is nearest to him. With 6 rushers the back takes the one left over. A beaten rusher is not picked up again.
- No stunts, slides, chips, stepping up in the pocket, or scrambling as a separate act.

## Traits
One scale, 0 average, 1 clearly good starter. Each play draws every man afresh from a normal with spread 0.7.

| Role | Traits |
|---|---|
| Rusher | speed, power |
| Blocker | feet, strength |
| Back | none: fixed at -1 on both (assumed, can't be tuned from four-man rushes) |
| QB | none: the throw time is drawn |

Speed also changes a rusher's top speed by 4% a point. Weight is folded into power and strength.

## Contact: dice as rates per second
A rusher and blocker within 1.1 yd are **engaged**. The match-up is m = w·(speed − feet) + (1 − w)·(power − strength), with w = 0.75 on the edge and 0.25 inside.

| Outcome | Rate per second | What happens |
|---|---|---|
| Win (rusher) | λw · exp(k·m), times δ if doubled | Rusher is free and runs to the QB, going round bodies |
| Lose (rusher) | 0.5 · exp(−k·m) | Rusher is stood up for 0.7 s: no push, no win |
| Neutral (the rest of the time) | — | Blocker gives ground toward the QB at v0 · exp(k·(power − strength)/2) yd/s, times δ if doubled |

Rates, not per-step chances: each contest has a random "amount of risk to use up", drawn once, so cutting the time step doesn't change who wins.

- **Pressure:** any rusher within R yards of the QB before the ball leaves.
- **Sack:** a free rusher within 0.9 yd of the QB before the ball leaves.
- **The ball leaves** at the drawn time T, or sooner: after pressure, at rate λr per second.
- **T** is drawn from the real time-to-throw of four-man throws, 2023-2024.

## Knobs searched (six)
| Knob | Meaning | Range searched |
|---|---|---|
| λw | rusher's win rate, average match-up | 0.01 to 1.0 per s (log) |
| v0 | how fast an average block gives ground | 0.1 to 2.0 yd/s |
| R | how near counts as pressure | 1.0 to 2.5 yd |
| λr | how fast a pressured QB gets rid of it | 0.3 to 10 per s (log) |
| k | how much one trait point moves the rates | 0.2 to 1.2 |
| δ | what a second blocker leaves of the rusher | 0.1 to 0.9 |

Everything else above is fixed by hand and listed again in RESULTS. If no setting fits, the fixed ones may be changed and listed, as long as no 3-, 5- or 6-man outcome has been opened.

## Changes after the first commit (all before any 3-, 5- or 6-man outcome was opened)
Each one overrides the text above.

| Change | Why |
|---|---|
| A pressured QB's release is now pressure time + the escape wait, sooner **or later** than planned (it could only be sooner) | None of 6,000 settings fit: the closest was 1.34 error bars off, and real pressured plays run long |
| A free rusher who reaches the QB gets one die: a sack with chance p, otherwise he misses and is out of the play. **p is a seventh knob**, searched 0.05 to 1.0 | With every arrival a sack, a pressured QB could not hold on without sacks far above the real 6% |
| Search ranges widened: v0 to 3.0 yd/s, R to 3.0 yd | The closest settings sat at the old edges |
| Contact is made at exactly 1.1 yd however far the step carried the rusher; positions move by the average of the old and new speed; a free rusher slides along a blocker he touches | Halving the step moved pressure by up to 2.5 points, over the 1-point rule |
| A free rusher sliding round a blocker keeps his speed | The first sliding rule stopped him dead behind the man he had just beaten, and the closest setting moved from 1.34 to 2.38 error bars off |
| Non-sack plays are counted as scrambles at the real four-man rates (one for pressured plays, one for the rest) and left out of the sim's curve | Real scrambles count toward overall pressure but not the curve; without this the two targets could not both be met. No new knob |
| The time the ball is due to be held is drawn from throws **plus** charted sacks and scrambles, each group at its real share of four-man dropbacks | Throws alone run short (sacked and scrambled plays last longer), so the sim had too few long plays and about 3 points too little pressure. The extra times come from about 100 charted plays |
| A second search round scatters 6,000 more settings around the 150 closest of the first | No setting fit in one round. Kept settings therefore crowd where fits are |
| **The keep bar is 2 error bars, not 1.** I1750 (at least one setting fits) is scored against 1 | After two rounds of 6,000 settings the closest was 1.54 error bars off at 10,000 plays. Changing the model further to force a fit was stopped here |
| Once pressured, the QB has a body: he gives ground to blocked rushers, blockers and missed rushers instead of being walked through. Kept settings re-run and re-frozen after this | Watching the plays before the test numbers: a blocked rusher could be driven straight through the QB. The four-man numbers moved by at most 0.6 points |

## Real numbers
Regular season dropbacks from play-by-play joined to participation (2025 and 2026 never read). Spikes, kneels, two-point tries and plays wiped out by penalty are out. **A sack counts as a pressure.** Rushers = `number_of_pass_rushers`. The curve uses throws only (not sacks, not scrambles), since time to throw is blank on sacks: pressure rate in the bins under 2.0, 2.0-2.5, 2.5-3.0, 3.0-4.0, 4.0 s and over. The sim's curve is over its plays that weren't sacks (it has no separate scramble).

**Main source: 2023-2024.** 2018 and 2022 are only checked for the same shape.

### Tuned on (four-man rushes only)
Pressure rate, sack rate, and the five curve bins. **Error bar** for each: the larger of twice its sampling error, the gap between 2023 and 2024, and a floor (pressure 1.5 points, sack 0.7, curve bin 4). **A setting is kept if all seven are inside.**

### Only tested on (3, 5 and exactly 6 rushers)
Pressure rate, sack rate and the curve. Opened after the kept settings are committed. **No retuning afterwards.**

- **Down and distance:** real 3/5/6 numbers are reweighted to the four-man mix of down (1, 2, 3-4) by yards to go (1-3, 4-7, 8+). Raw numbers are shown beside them. Coverage, score and who is on the field are **not** handled.
- **Throw clock:** the main forecast uses the four-man T for every rush size (nothing from the tested plays). A second, labelled forecast draws T from that rush size's own throws. It doesn't decide anything.
- **The forecast** is the middle value across kept settings.
- **Error bar:** the larger of twice the sampling error (resampling games) and a floor (pressure 3 points, sack 1, curve bin 6). A number **passes** if the forecast is inside.

### Plain rules to beat
- **Same as four:** every rush size has the four-man rate and curve.
- **Line in rushers:** four-man rate × n / 4 (a line through no rushers, no pressure).
- **Also shown, doesn't decide:** independent rushers, 1 − (1 − four-man rate)^(n/4).

**The deciding number:** the average gap, in points, between forecast and reweighted real pressure rate over 3, 5 and 6 rushers. The sim **beats** a plain rule if its gap is smaller and the 80% range of the difference (resampling games) stays clear of zero. A tie goes to the plain rule. The same is reported for sack rate and for the curve (bins weighted by real throws).

## Properties that must hold
1. Halving the time step moves the four-man pressure and sack rates by under 1 point each.
2. Same random numbers, same settings: identical plays. One trait changed: a paired difference whose noise is well below that of two separate runs.
3. No body passes through a blocker.

## Bets (Claude's, before any test; the CEO's are hunches and none were asked)
Sizes are in percentage points unless said.

| Idea | Claim | Odds | Middle | 80% range |
|---|---|---|---|---|
| I1750 | At least one setting fits all seven four-man numbers | 70% | 40 of 4,000 fit | 0 to 300 |
| I1751 | The sim beats both plain rules on 3/5/6 pressure rate | 25% | sim gap 8 minus best plain gap 4 = +4 | -3 to +14 |
| I1752 | It beats both on sack rate | 25% | +1.5 (sim worse) | -1 to +5 |
| I1753 | It beats both on the curve at 3/5/6 | 35% | +2 (sim worse) | -5 to +10 |
| I1754 | Real pressure rises 3 < 4 < 5 < 6 rushers at a fixed throw time, as in the sim | 60% | real 6-man less 4-man, same bins: +8 | -2 to +16 |
| I1755 | Kept settings disagree at least twofold on what one bad left tackle costs | 75% | largest over smallest 2.5 | 1.5 to 6 (times) |
| I1756 | Kept settings disagree on which costs more: the bad tackle or a QB holding 0.3 s longer | 40% | tackle wins in 30% of settings | 0% to 100% |
| I1757 | 2018 and 2022 have the same shape as 2023-2024 (curve rises bin by bin) | 85% | curve gap to 2023-2024: 6 | 3 to 10 |
| I1758 | Halving the step moves pressure under 1 point | 85% | 0.4 | 0.1 to 1.2 |
| I1759 | The CEO marks at least half of the 20 watched plays believable | 25% | 6 of 20 | 1 to 13 |
