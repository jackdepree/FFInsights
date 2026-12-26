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

## Results (2026-12-26)

**The seats work. The gate doesn't.**

| Idea | Got | Verdict |
|---|---|---|
| I1255 The learned gate | -0.24% (-0.43 to -0.03) against WAR's shipped columns, 2021-2024; three settings all lose | **Failed** |
| I1256 `qb-talent` in the quarterback's seat | **+1.56% (+1.08 to +2.03)** on the offense's next game, 2020-2024; all five seasons positive; 19 of 19 copies beaten | **Held** (F1171) |
| I1257 The two line experts beyond that | +0.16% (-0.15 to +0.46); 19 of 19 copies | **Failed by its rule.** The offense alone is +0.16% (+0.01 to +0.32) |

**Why the gate fails**
- **WAR alone already does it.** Dropping VOE costs WAR 0.03%, a tie. A plain average of the two is worse than WAR (-0.44%).
- Weights that bend with what we know: +0.04% (-0.16 to +0.23). This version finds planted effects (+0.53% from the smallest), so it isn't blind.
- Even fit on the test seasons themselves, bending gains +0.55%, about 0.14 of it flattery.
- **The learned gate itself is weak:** it missed planted effects of every size. The bending weights carry this verdict, not the gate.

**Where the quarterback gain comes from**
- A backup starts: **+4.20%** (491 games). The usual starter: +0.91% (2,195).
- Weeks 1-4: +2.80%. Later: +1.13%.
- His rate a dropback alone gives only +0.30%. The rest is what the expert knows beyond it: how much worse a little-seen backup is, how often he throws, and his runs, which WAR's reader leaves out.
- Taking WAR's own quarterback out and putting nothing back costs 1.04%, so the seat matters.

**The separate rebuild** ([`mixture_check.py`](mixture_check.py), raw play-by-play, its own regression): +1.51% (+1.03 to +2.01). With the same starter as last game, known all week: +0.87% (+0.37 to +1.38). No betting line is in the value.

**The case against**
- 2024 is the biggest season (+3.18%); the other four run +0.91 to +1.46.
- `qb-talent` was last improved on these same seasons (its backup numbers, N28), so some of this is flattery. Live 2026 weeks are the clean test.
- This is WAR's **weekly forecast**, not a player's season value on the board. The board's quarterback number is a separate test (I1259).
- Three ideas were read at once; the one that held would survive counting all three.

**What it means.** WAR stays the frame, and our specialists sit in the seats where we have a good one. That is a mixture by position, chosen by us, not one a model learns.
