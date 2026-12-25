# The grid model: tuning results and frozen forecasts (angle 1)

2026-12-25. Rules: [`../MODEL_RULES.md`](../MODEL_RULES.md). Method: [`METHOD.md`](METHOD.md). **Written before scoring; the final result is in [`RESULT.md`](RESULT.md).** A forecast is not a finding, and nothing here goes in a shared list.

## In one paragraph
On stats held back for tuning, a model that knows only how a stat is spelled (position, what it counts, per what, how many other people's decisions sit inside it) guesses whether it repeats, travels and forecasts much better than the position's average. When it's also told the easy answers, it beats the straight-line rule by less, and only the small network does. Both are tuning results, with settings picked on the same stats they're quoted on. The frozen final forecasts are the test.

## What was measured
- 222 stats across ten player positions and both sides of the team, in 38 families.
- 3,629 cells (one stat, position, era and question), 2006-2024 regular season. 2,901 train and tune cells (169 stats); 728 final cells (53 stats, 8 families), sealed.
- 317 final cells have no number on any list (30 needed).
- Every cell is a correlation. Five questions: repeats within a season; next season on the same team; next season on a new team; the next person in the same seat inherits it; forecasts next game's yards.
- Checked against 26 numbers already logged: 19 within 0.10, median gap 0.06 ([`checks.csv`](checks.csv)). The larger gaps trace to different floors or to "same team only" against "everyone", not to the code.

## Results on the tuning part
The score is the weighted squared miss in correlation units (lower is better). "Typical miss" is its square root.

| | Rival | Chosen model | Lowest model | Best possible (noise) |
|---|---|---|---|---|
| **Cold** (spelling only) | average by position: 0.0723 (miss 0.27) | ridge: 0.0409 (0.20) | network: 0.0362 (0.19) | 0.0022 (0.05) |
| **Warm** (easy answers known) | straight line: 0.0382 (0.20) | network: 0.0303 (0.17) | network | 0.0025 (0.05) |

Gain over the rival, with the 95% interval from resampling the 8 tuning families (positive is better):

| Model | Cold | Warm |
|---|---|---|
| Average by position | 0 (it is the rival) | -0.0064 (-0.0140 to +0.0007) |
| Ridge | **+0.0315 (+0.0094 to +0.0459)** | -0.0006 (-0.0074 to +0.0034) |
| Matrix completion | +0.0332 (+0.0067 to +0.0505) | -0.0035 (-0.0099 to +0.0056) |
| Small network | +0.0361 (+0.0123 to +0.0540) | **+0.0078 (+0.0009 to +0.0120)** |

Bold is the chosen model, the one that counts. Cold stops at ridge because the bigger models' extra gain over it wasn't clear (the tie goes to the simpler one).

By question (score, lower is better):

| Question | Cold rival | Cold ridge | Warm rival | Warm network |
|---|---|---|---|---|
| Within season | 0.135 | 0.056 | | |
| Next season, same team | 0.058 | 0.027 | | |
| Next season, new team | 0.064 | 0.032 | 0.012 | 0.018 |
| Next person inherits | 0.022 | 0.015 | 0.017 | 0.015 |
| Forecasts next game | 0.048 | 0.047 | 0.050 | 0.038 |

## Checks
**Shuffled spellings, real cells** (mean of 5 shuffles; gain over rival). The edge goes.

| | Ridge | Completion | Network |
|---|---|---|---|
| Cold, true spellings | +0.031 | +0.033 | +0.036 |
| Cold, shuffled | -0.006 | -0.010 | -0.033 |
| Warm, true spellings | -0.001 | -0.004 | +0.008 |
| Warm, shuffled | -0.001 | -0.003 | -0.007 |

**Planted pattern** (a made-up +0.15 / -0.15 by one spelled word; 0.30 is full recovery).

| | Ridge | Completion | Network |
|---|---|---|---|
| Cold, true spellings | 0.29 | 0.26 | 0.32 |
| Cold, shuffled | 0.01 | 0.01 | 0.02 |
| Warm, true spellings | 0.08 | 0.22 | 0.28 |
| Warm, shuffled | -0.02 | 0.01 | **0.09** |

- Cold passes cleanly: found with true spellings, nothing with shuffled ones.
- **Warm only partly passes.** Shuffled, the network still recovers 0.09 of 0.30 (completion's shuffled copy also keeps a small gain, +0.012). The planted word lines up with position (no offensive-line stat has it; about 70% of skill-position stats do) and with how well a stat repeats (next season 0.41 with it, 0.51 without). Both stay visible after a shuffle. So a warm shuffle test can't remove everything, and the warm verdict should be read with that.
- Warm ridge can't find a spelled pattern by design: its inputs are the easy answers only.

**More computing?** Score on tune with 10%, 30% and 100% of the training cells:

| | Rival | Ridge | Completion | Network |
|---|---|---|---|---|
| Cold 10% | 0.080 | 0.060 | 0.066 | 0.058 |
| Cold 30% | 0.074 | 0.047 | 0.044 | 0.049 |
| Cold 100% | 0.072 | 0.041 | 0.039 | 0.036 |
| Warm 10% | 0.041 | 0.049 | 0.051 | 0.048 |
| Warm 30% | 0.038 | 0.041 | 0.042 | 0.037 |
| Warm 100% | 0.038 | 0.039 | 0.042 | 0.030 |

More training cells still help the models at 100%, while the rivals are flat by 30%. More stats would likely matter more than a bigger model. The noise floor is far below every score, so measurement noise isn't what limits this.

## What was surprising
- How far spelling alone goes cold, above all on "does it repeat within a season" (0.135 to 0.056).
- On "new team", the straight line from next-season repeat beats every model, the network included (0.012 against 0.018). If you know a stat repeats, that already says most of whether it travels.
- On "forecasts next game", that straight line is slightly worse than the plain average (0.050 against 0.048). Repeating and forecasting are different things.

## The case against
1. **The spellings were written by someone who knows football.** I wrote the words, including the 0-3 "other people's decisions" judgment, before measuring but not ignorant of the sport or of the logged results. The shuffle test shows the words matter, not that they were written blind. A model that "predicts what we'd find" may be replaying what I already half-knew.
2. **The cold rival is weak.** An average by position ignores what kind of number it is. A one-word rule (average by rate against count, say) might close much of the gap. The rules don't ask for it and I didn't run it.
3. **The warm edge is narrow.** It comes mainly from "forecasts next game", where the rival is at its weakest; the forecast cells also carry the most weight, being the least noisy. Against the plain average on that question the network's gain is smaller (0.048 to 0.038).
4. **Tuning numbers flatter.** Settings were picked from up to 36 per model on the same 8 families the gains are quoted on. Several winners sit at the edge of their grid (cold network: least weight decay, most epochs); I did not widen it.
5. **Near copies across families.** Families are events, but related events sit in different ones (team yards, passing yards, rushing yards). If a final family has a close cousin in training, cold looks better than it would on a new idea.
6. **Eight final families** make for a wide interval. A real but modest edge could easily read as a tie.
7. **Sources drift.** The tracking-based participation data changed provider in 2023.

## What didn't fit the rules
- **Cold, model 2** is "the stat's other answers", which an unseen stat doesn't have. I used a ridge on the spelled parts.
- **Warm reads the final part's easy values** (within, next) as inputs, as the rules intend. Those same values are cold targets. The code computes all cold forecasts before opening that file.
- **`forecasts.parquet` gives the easy values away:** the warm rival is a straight line from the next-season value, so it can be worked backwards. Nobody should use the file for anything but scoring. I haven't looked at it.
- **Team stats have no "new team" cells.** Kickers and punters have no final cells (their families fell in train and tune).
- **"Forecasts next game"** needed a definition of each position's "yards" that the rules don't give (METHOD.md).
- **The warm shuffle test** can't remove everything (above).

## Frozen
[`forecasts.parquet`](forecasts.parquet): every final cell (728 cold, 414 warm), from all four models and the rival, plus 19 shuffled-spelling copies of each non-average model. [`score.py`](score.py) is the one scoring run, written and not run. It reads the sealed values once, resamples the 8 final families, and reports the chosen models against their rivals, on all final cells and on the never-logged ones.

## Rerun
`measure.py` → `tune.py` → `freeze.py` (after `tables.py`), with `PCF_DATA_DIR` set. Rerunning `measure.py` rewrites the sealed files. Don't, before scoring.
