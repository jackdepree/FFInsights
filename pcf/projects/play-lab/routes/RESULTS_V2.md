# Receiver against coverage, version 2: results

**Date:** 2026-12-30 · **Rules and odds:** [`RULES_V2.md`](RULES_V2.md) · **Code:** [`sim.py`](sim.py) (switches), [`real_v2.py`](real_v2.py), [`gate_v2.py`](gate_v2.py), [`search_v2.py`](search_v2.py), [`diagnose_v2.py`](diagnose_v2.py), [`page_v2.py`](page_v2.py) · **Watch it:** [`viewer_v2.html`](viewer_v2.html) · An exploration: no package code.

**Later:** three of the faults below were fixed in [version 2.1](RESULTS_V21.md); man coverage still fits no setting.

## In short
- **The defender now matters.** They break up 7 to 12% of throws in the closest setting, against about 1% in version 1. Real is 6.5 to 17%.
- **It still does not match football.** No setting matches all 12 real numbers (caught, intercepted, broken up on four routes against man). The closest misses its worst number by 5.4 error bars.
- **So zone was not built, and nothing held back was opened:** go routes, zone, NGS separation and 2021-2022 are still unseen.
- **The patient quarterback did the most.** It took the gap at the catch from 3.2 to 2.4 yards.
- **The stick-with-them defender did little on their own,** and the off-coverage half of it is wrong: see the known faults.

## Gate: the closest setting, man coverage
| Route | Caught: real / lab | Picked: real / lab | Broken up: real / lab |
|---|---|---|---|
| Hitch | 67.0 / 69.0 | 1.5 / 1.4 | 13.0 / **8.9** |
| Quick out | 72.8 / **78.1** | 1.0 / 1.4 | 6.5 / **11.9** |
| Slant | 62.4 / **70.2** | 2.2 / 2.6 | 16.8 / **11.1** |
| Drag | 66.0 / **58.6** | 1.8 / 1.5 | 9.6 / 7.2 |

Percent of throws; bold is more than two error bars off. Interceptions fit on their own (141 of 900 settings). Catch rates and breakups never do. The search is sound enough to say so: planting one of its own settings as the target, it found a fit 92% of the time.

**The lab has the routes backwards on breakups:** in real football slants get broken up far more than quick outs (16.8 against 6.5); the lab has them about level.

## What each switch did (default knobs, average of four routes)
| | Gap at the catch, yd | Broken up | What moved |
|---|---|---|---|
| Version 1 | 3.61 | 10.7% | |
| + defender stays attached | 3.16 | 10.1% | **Missed its own bar** (0.45 yd against 0.5) |
| + quarterback waits | 2.41 | 26.6% | Met |
| + linebacker underneath | 2.18 | 27.6% | Drag only: caught 78 to 62% |

With the patient quarterback already on, the attached defender is worth another 0.3 to 0.4 yards, so both stayed on. One fault of mine was found and fixed on the way: the spot the defender aimed for sat inside the receiver's body and shoved them off the ball.

## Six-play page: faults seen before the CEO grades it
The six plays are drawn by real route shares: two slants, two gos, a hitch, a quick out. **No drag came up,** so the page does not show the linebacker's main effect.

1. **An off corner never stops backing up** while the receiver runs upfield, however far away. On play 6 they end 14 yards deep and 6.4 from the slant; on play 5 they retreat to 10 on a quick out.
2. **The press corner runs past a hitch** (play 4): about 4 yards too deep, then has to drive back.
3. **"Trailing" is wrong for a corner who is over the top** (plays 4, 5 and 6). They are facing the quarterback and would see the ball; the rule says they never look and cannot intercept.
4. **The receiver jogs the slant and quick out** (about a third of top speed) so that they catch it where real ones do at the real throw time.
5. **Go routes: the corner is glued** (0.7 yards on both) and the ball is caught anyway; one throw leaves at 4.0 s and travels 44 yards. Go numbers are held back, so nothing here is checked.
6. **The linebacker bumps drags off their line:** 30% of drag balls are out of reach (no drag is on the page).
7. **The receiver never adjusts** to where the defender is.

**Questions on the page:** believable; coverage loose, right or tight; route speed; when the defender turns for the ball; the throw; the result; worst part.

## The case against
- **The comparison itself may be off by more than the misses.** Real throws went to receivers the quarterback liked. Removing the lab's most tightly covered quarter raises catches 5 to 9 points and halves breakups. A fit or a miss against all lab throws could both be artefacts.
- **Hand numbers carry a lot:** press on 35%, the jam, the turn at 4 yards, the hip spot, route pace 0.75, the linebacker's spot.
- **The search is small** (900 settings, then 40 re-run). A fit could be hiding, though the closest miss is far from two bars.
- **Breakups are a scorer's judgement,** and passes a lineman touched are removed by the defender's listed position.
- **Route pace was chosen from real air yards,** so air yards are not evidence for the lab.

## The bets
| Idea | Claim | Odds | What happened |
|---|---|---|---|
| I1890 | Attached defender closes 0.5 yd | 70% | **Failed:** 0.45 |
| I1891 | Attached defender adds 2 points of breakups | 60% | **Failed:** -0.6 |
| I1892 | Quick out and drag gap still over 1.5 yd | 75% | Held: 3.2 and 4.1 |
| I1893 | A setting fits all 12 | 25% | **Failed:** closest 5.4 bars (expected 3) |
| I1894 | Closest setting breaks up two thirds of real | 65% | Held: 0.85 of real on average, wrong by route |
| I1895 | Waiting quarterback closes another 0.7 yd | 75% | Held: 0.75 |
| I1896 | At version 1's closest knobs, breakups reach 5% | 40% | **Failed:** 1.3% |
| I1897 | Air yards within 2 of real on hitch, out, drag | 55% | Held: 0.3, 0.3, 1.5 |
| I1898 | Linebacker adds 3 points of drag breakups and picks | 55% | Held: 4.4 |
| I1899 | Drag catch rate falls 3 points | 55% | Held: 16 |
| I1900 | Hitch and quick out unmoved | 90% | Held |

## Findings (exploration, not settled)
- **F1900:** against man, wide receivers' slants are broken up on 16.8% of throws, hitches 13.0, drags 9.6, quick outs 6.5 (2023-2024, 730 to 1,237 throws a route).
- **F1901:** in the lab, when the ball leaves matters more than how the corner plays: a real throw clock took 0.75 yards off the gap, the new corner 0.45.
- **F1902:** which throws the quarterback passes up moves the lab's catch rate 5 to 9 points, more than most of its misses.
- **F1903:** 2021-2022 `OUT` and `CROSS` are not the same routes as 2023-2024's quick out and drag; only hitch, slant and go carry across.

## Next, if it goes on
One change: **an off corner who reads instead of mirroring.** They stop giving ground once the receiver slows or breaks, drive on it, and see the ball whenever they face the quarterback (faults 1 to 3). Odds it gets a setting to fit: 15% (I1901). Zone waits for man.

## What the CEO's eye could settle
1. **Off coverage on a slant or quick out:** how deep does the corner get before they stop and drive?
2. **A corner facing the quarterback but several yards off:** do they see the ball leave, or still play the receiver?
3. **Route speed:** do receivers really throttle down on slants and quick outs?
4. **About 20 throws** in [`ceo_separation.csv`](ceo_separation.csv): cushion at the snap and gap as the ball arrives. It is empty and nothing waits for it.

## Run it
From `pcf/projects/play-lab/routes` with `PCF_DATA_DIR` set and `PYTHONPATH=.`: `real_v2.py`, `gate_v2.py 1|2|3`, `search_v2.py` (about 10 minutes, 3 processes), `diagnose_v2.py`, `page_v2.py`; tests with `pytest test_sim.py test_v2.py`. It needs version 1's `tune.json` and kept rows in `data/interim/play_lab_next`; version 2 writes to `routes_v2` inside it.
