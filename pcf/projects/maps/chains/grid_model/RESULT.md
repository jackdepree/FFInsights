# The grid model: the final result (angle 1)

2026-12-25. Scored once, after [review](../REVIEW3.md) (on `pcf/retro-15`). Tuning is in [`REPORT.md`](REPORT.md). Numbers: [`scores.csv`](scores.csv), [`score_extra.csv`](score_extra.csv). No single cell's value or miss has been printed or saved.

## The verdict, by the rules as written
**The model works, warm. It does not clear the bar cold.** The rules ask for either way.

- **Warm** (told whether a stat repeats, then asked the harder questions): the small network beats the straight line, +0.0138, 95% +0.0044 to +0.0181. None of 19 shuffled spellings gains as much (their average is -0.0010). Both conditions met.
- **Cold** (told only how the stat is spelled): the ridge is ahead of the position average by +0.0228, 95% -0.0013 to +0.0405. The interval includes zero, by a little, so this is a tie. None of 19 shuffles gains as much.

Score: weighted squared miss in correlation units, lower is better. "Typical miss" is its square root.

| 8 final families | Rival | Chosen model | Gain (95%) | Shuffles as good | Families ahead | Best possible |
|---|---|---|---|---|---|---|
| Cold, 728 cells | 0.0433 (miss 0.21) | ridge 0.0205 (0.14) | +0.0228 (-0.0013 to +0.0405) | 0 of 19 | 6 of 8 | 0.0025 |
| Warm, 414 cells | 0.0224 (0.15) | network 0.0086 (0.09) | **+0.0138 (+0.0044 to +0.0181)** | 0 of 19 | 8 of 8 | 0.0026 |

## Extra readings (fixed before scoring; none changes the verdict)

**A tougher cold rule** (position average plus the average for that kind of number): 0.0336. The ridge is ahead by +0.0131 (-0.0027 to +0.0238), a tie, and ahead in 4 of 8 families.

**Without passing and receiving yards** (389 of the 728 cold cells), 7 families:

| | Cells | Gain (95%) |
|---|---|---|
| Cold, against the position average | 339 | +0.0012 (-0.0020 to +0.0146) |
| Cold, against the tougher rule | 339 | +0.0004 (-0.0037 to +0.0122) |
| Warm, against the straight line | 187 | +0.0113 (+0.0040 to +0.0195) |

Cold's gain is nearly all that one family. Warm's is not.

**By question** (gain; positive favours the model):

| Question | Cells, families | Cold vs average | Cold vs tougher rule | Warm vs line |
|---|---|---|---|---|
| Within season | 159, 8 | +0.047 (+0.005 to +0.073) | +0.026 (+0.007 to +0.038) | |
| Next season, same team | 155, 8 | +0.028 (-0.000 to +0.046) | +0.016 (+0.002 to +0.024) | |
| Next season, new team | 108, 6 | +0.029 (-0.002 to +0.054) | +0.019 (+0.004 to +0.028) | **-0.005** (-0.013 to +0.002) |
| Next person inherits | 147, 8 | +0.001 (-0.002 to +0.005) | +0.001 (-0.003 to +0.005) | +0.005 (+0.004 to +0.006) |
| Forecasts next game | 159, 8 | +0.009 (-0.020 to +0.025) | +0.006 (-0.020 to +0.021) | +0.021 (+0.007 to +0.028) |

These are many intervals at once; a clear one here is a lead, not a result.

**Never-logged cells only** (in `score.py` from the start): cold +0.0421 (+0.0111 to +0.0492) on 317 cells; warm +0.0161 (-0.0047 to +0.0206) on 180.

## The case against
1. **Warm does not do better on "does it follow him to a new team?"** That is the heart of the CEO's example, and there the straight line beats the network, as it did on tune. The warm win comes from "forecasts next game" and "the next person inherits".
2. **The warm rival is weak on forecasting.** A line from next-season repeat does slightly worse there than the position average. The network is still well ahead of the average over all warm cells (0.0086 against 0.0260; no interval computed).
3. **Only the network does it.** Warm ridge and completion are ahead of the line but tie. The network's setting was picked from 27 on the tuning families.
4. **Eight uneven families.** One holds over half the cells. The intervals are rough.
5. **The final stats were easier than the tuning stats:** every score, rivals included, is much lower (warm network 0.009 against 0.030 on tune). The size of the gain may not carry to the next set of stats.
6. **The spellings were written by someone who knows football.** The shuffle test shows the words matter, not that they were written blind.
7. **The warm shuffle test is not airtight:** in the planted check the network kept 0.09 of 0.30 after a shuffle. On the real final cells shuffled spellings gained nothing, so it matters less here.
8. **The warm forecasts were not independently rebuilt.** The reviewer rebuilt the cold ones; the warm code was read only, since it takes sealed inputs.
9. **Near-copy stats** may sit in different families (passing, rushing and team yards).

## What it does and doesn't show
**Shows:** for a stat none of the models trained on, knowing how it's spelled, its position and how well it repeats lets a small model of our own guess how it behaves on the harder questions, better than the simple rule from repeatability alone.

**Doesn't show:**
- that it can do this from the spelling alone (cold is a tie);
- that it can call whether a stat follows a player to a new team better than "does it repeat?" already does;
- that it predicts the future: all cells come from the same 2006-2024 seasons. It predicts one measurement from others, on stats it hadn't seen;
- any single football fact. A forecast is not a finding, and nothing here goes in a shared list.

## Not done
The rules ask for the 10%, 30% and 100% comparison on the **final** part. My method put it on the tuning part, only the 100% forecasts were frozen, and I haven't run it on the final part, since that would be a second look. The tuning version is in [`REPORT.md`](REPORT.md).

Angle 2 was not started. By the rules it runs only if angle 1 fails, and it didn't.
