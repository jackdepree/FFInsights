# H359 and H360: the linebacker, the box and the safety

Rules written 2026-12-25, after the CEO's 20% and 15% and before the tests. Claude: 30% and 35%.

**Both:** off-ball linebackers (listed inside or middle, 200+ run snaps in the season), run plays, quarterback scrambles left out. A stop is as in H356. Ranges are 90%.

## H359: stops against a light box are the linebacker's own
- **Light box:** six or fewer defenders. Heavier: seven or more. 75+ snaps of each in the season.
- **The two rates:** his solo stops a run snap in each, over what's usual for the down, distance, field position and exact box count that season. The half with more snaps is cut down at random to match the other (50 draws, averaged), so neither wins on sample size.
- **The target:** his stops a run snap next season, all boxes, over what's usual the same way. 2016-2023 forecasting 2017-2024.
- **The number that decides:** the light-box link less the heavier-box link (correlations). Resampling players.
- **Held:** the range is above zero. **Failed:** the range is all under +0.05. **Unclear:** anything else.
- **Beside it:** linebackers who changed teams; each half against next season's same half.

## H360: a safety coming down makes the linebacker's tackle easier
- **The comparison:** the same linebacker, same season, stops a run snap with eight in the box against seven, 40+ snaps of each. Down, distance, field position and the offense's backs and tight ends are taken out first. 2016-2024. Resampling team-seasons.
- **Held:** the range of the percent change is above zero. **Failed:** the range is all under +5%. Above zero and all under +5%: held, small. **Unclear:** anything else.
- **Beside it:** solo stops; tackles for loss; seven against six; how often the whole defense makes the run fail; a defensive back's share of the stops.

**Can the tests see it?** H359: made-up linebackers whose light-box stops carry their skill and whose other stops carry less, and some where both carry the same. H360: made-up stops with no lift, +5% and +10%.

**What the data can't show:** safety shells on runs, who came down, or when.

## Results (2026-12-25, after the rules above were committed)
**H359, unclear** (closed 2026-12-25). Light-box stops link to next season's stops at +0.235, heavier-box stops at +0.209: a difference of +0.026 (90% -0.092 to +0.138). 225 season pairs.
- Linebackers who changed teams lean the other way: light +0.05, heavier +0.26, difference -0.21 (-0.48 to +0.06), 47 pairs.
- The test can only see a big difference. When light-box stops carried all the skill it was held 11 times of 16; when both halves carried the same, 3 of 16 were called held by mistake.
- Rebuilt in separate code: +0.237 and +0.206.

**H360, held** (closed 2026-12-25). The same linebacker makes about 9.5% more stops a run snap with eight in the box than with seven (90% +4.9 to +14.0). 316 linebacker-seasons.

**The first cut read "unclear".** Matching each situation exactly gave +6.1% (-0.4 to +12.9), and that is what these rules would have closed on. A separate regression gave +10.4% (+5.9 to +14.9). The reason: exact matching could only use 49% of the snaps. The snaps it dropped show +12.1% (+5.0 to +19.2).

| How the situation is held, all snaps | Change |
|---|---|
| Nothing held | +6.5% (+2.2 to +10.9) |
| Down, distance, field position | +9.8% (+5.4 to +14.2) |
| **... and personnel, together** | **+9.5% (+4.9 to +14.0)** |
| Every yard to go, 10-yard bands, personnel | +8.9% (+4.3 to +13.5) |

**What it means.** These come from the exact matching, so they are the cautious sizes:

| Eight against seven | Change |
|---|---|
| The whole defense's failed runs | +11.1% (+8.5 to +14.0) |
| A defensive back makes the stop | +23.5% (+15.0 to +33.0) |
| The linebacker's solo stops | +7.0% (-2.5 to +16.6) |
| All the linebacker's tackles | -3.5% (-7.7 to +0.8) |
| Stops, seven against six | +6.4% (+1.9 to +11.3) |

- **The extra man helps everyone.** The linebacker's stops rise about as much as the whole defense's. We can't show that his own tackle got easier.
- **A linebacker's stops need the box taken out** before they are called his.
- Planted, on the version that decides: no lift was called above zero 2 times of 20, +5% 12 of 20, +10% 20 of 20.
- The box count doesn't say a safety came down. Code: [`h359_h360.py`](h359_h360.py), [`h360_check.py`](h360_check.py).
