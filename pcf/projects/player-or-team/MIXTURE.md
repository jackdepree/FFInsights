# Are VOE and WAR a mixture of experts?

The CEO, 2026-12-26: "should we think of either voe or war as a mixture of experts to help strengthen the two respective models and experts?" Tested in retro 16. **Rules and odds written before any number was seen.** 2025 and 2026 stay closed. Code: [`mixture.py`](mixture.py).

**In plain words.** A mixture of experts is several forecasters plus a **gate**, a small model that decides whom to trust in each case. Two ways to use it:

- **A gate between VOE and WAR:** trust one over the other depending on what we know (how long the lineup has been together, how much each man has played, the week).
- **Specialists in the seats:** WAR rates a quarterback from last season alone. We own a better quarterback expert. Hand it the seat, then do the same for the two lines.

**The yardstick:** a unit's points added a play in its next game, 2018-2024, squared error, beside WAR's shipped weekly forecast. Each season is forecast from earlier seasons only. Ranges are 90%, teams resampled whole.

| Idea | Holds if | Claude's odds, before any number | Middle and 80% range |
|---|---|---|---|
| I1255 A learned gate between VOE, WAR and the team's form beats the shipped forecast | Interval above zero on 2021-2024 and it beats 19 of 19 copies with the gate's clues shuffled | 10% | 0.0% (-0.4 to +0.3) |
| I1256 `qb-talent` in the quarterback's seat lowers the offense's error | Interval above zero on 2020-2024, 19 of 19 shuffled copies, most seasons positive | 75% | +0.9% (+0.1 to +1.8) |
| I1257 `line-play` and `dline-play` in the line seats add beyond that | The same, both sides | 30% | +0.15% (-0.2 to +0.5) |

**Simple steps come first** (reported beside I1255): a plain average of the two forecasts; then weights that bend with what we know, in an ordinary regression; then the learned gate. **Ceiling:** the bending weights fit on the test seasons themselves, which flatters them.

**Seen before the odds:** a learned blend per position didn't beat fixed readers (F734); VOE and WAR both add beside the crude forecaster (F741); a quarterback going out costs about 3 points (F633); `qb-talent` added +0.15% to quarterbacks' fantasy lines, a tie (I1000).

**Planted checks:** WAR's worth made to depend on how well we know the lineup; and a made-up seat effect.

**Known limit, stated now:** `qb-talent` uses the listed starter, final only at kickoff. A Saturday forecast usually knows him, not always.
