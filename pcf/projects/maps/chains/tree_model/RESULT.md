# The family tree test: the result

2026-12-25. Scored once, after the strategy chat's leak check (REVIEW5). All totals: [`score_totals.txt`](score_totals.txt). Main reading: 123 final rows over 5 verdict dates, 30% held.

**Neither family history nor the blind difficulty score was shown to forecast whether an idea holds. Claude's written odds were much better than the tree.**

## Verdicts, by TREE_RULES.md's wording
| Verdict | The rule needs | Result |
|---|---|---|
| **Family helps** | "both" beats "difficulty only", both intervals clear, and all 19 fake trees | **Unclear** (not met) |
| **Difficulty helps** | "both" beats "family only" the same way, and all 19 fake shuffles | **Unclear** (not met) |
| **The tree works** | full model beats the kind's past rate, both intervals clear | **Not met** |
| **It beats Claude** | the same against Claude's odds | **Not met**: Claude is clearly better |
| **It adds to Claude** | the fifth version beats Claude's odds alone | **Not met** |

"Unclear", not "failed": a planted 20-point effect was found only 2% of the time for family and 12% for difficulty.

## Main reading
Error is the squared error of the chance; lower is better. "Gain" is how much lower the first one's error is; minus means worse. Intervals are 95%.

| Comparison | Rows | Errors | Gain | By dates | By date-project | Dates won |
|---|---|---|---|---|---|---|
| Family: both vs difficulty only | 123 | .2148 / .2105 | -.0044 | -.0152 to +.0011 | -.0111 to +.0016 | 2 of 5 |
| Difficulty: both vs family only | 123 | .2148 / .2160 | +.0012 | -.0016 to +.0029 | -.0007 to +.0031 | 3 of 5 |
| Tree: both vs past rate | 123 | .2148 / .2122 | -.0026 | -.0163 to +.0035 | -.0099 to +.0040 | 3 of 5 |
| Both vs Claude | 116 | .2086 / .1636 | -.0449 | -.0714 to -.0261 | -.0727 to -.0209 | 0 of 5 |
| Full plus Claude vs Claude | 116 | .1637 / .1636 | -.0001 | -.0003 to +.0003 | -.0008 to +.0007 | 2 of 5 |
| Extra: difficulty only vs past rate | 123 | .2105 / .2122 | +.0017 | -.0012 to +.0038 | -.0004 to +.0039 | 3 of 5 |

**Fakes:** "both" beat **5 of 19 fake trees** and **17 of 19 fake difficulty shuffles**. Each needed 19.

## The other readings (gain; * = both intervals clear of zero)
| Reading (rows) | Family | Difficulty | Tree | vs Claude | Adds to Claude | Difficulty vs past rate | Fakes beaten: trees, shuffles |
|---|---|---|---|---|---|---|---|
| Unclear as a half (146) | -.0035 | +.0002 | -.0031 | -.0383* (worse) | -.0003 | +.0005 | 4, 16 |
| The `real` verdict (122) | -.0042 | +.0010 | -.0027 | -.0480* (worse) | -.0001 | +.0015 | 5, 17 |
| Without first-look rows (121) | -.0062 | +.0009 | -.0048 | -.0436* (worse) | -.0001 | +.0014 | 2, 17 |
| Rows with a usable parent (52) | -.0098 | +.0026 | -.0065 | -.0803* (worse) | +.0008 | +.0034* | 5, 16 |
| Rows with Claude's odds (116) | -.0053 | +.0008 | -.0040 | -.0449* (worse) | -.0001 | +.0013 | 3, 16 |

- **Family on rows with a usable parent** had enough rows to be judged (52, needing 30): worse, not clearly. Unclear.
- **The one star in our favour** (difficulty against the past rate, on the 52 rows with a parent) is one of dozens of comparisons, on a small slice, and was not set as a verdict. It is not evidence.

## Against the odds written before
I1218 (difficulty helps, 30%; expected 0.002 less error, 80% -0.004 to +0.010): not shown; +0.0012 is inside the range. I1217: beats Claude (15%), no, and 0.045 worse is inside "0.05 worse to 0.01 better"; beats the past rate (50%), no; adds to Claude (30%), no; beats all 19 fake trees (40%), no.

## What this can't show
- **That there's no effect.** The test could only have surprised us with a yes. A modest family or difficulty effect would very likely have been missed.
- **Anything about the richer family inputs.** The picked model was the simple one: parents' and siblings' held record, plus a small shift for difficulty. Steps, finding parents and the graph network played no part in the final forecasts.
- **A tree for football in general.** Claude wrote most of these ideas and we chose what to follow up, so this is about our own habits.
- **Much about date-to-date spread:** 5 dates is few to resample.
- Words could have been edited after a result was known but before it was written down. Git can't show that.

Open forecasts (`forecasts_open.csv`) stay frozen, to be scored as those tests close. **A forecast is never logged as a finding.** REVIEW5's second extra reading (held share by thirds of each score) was not part of this run.
