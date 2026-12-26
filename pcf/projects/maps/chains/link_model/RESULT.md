# The link grid: the result

2026-12-25. Scored once by [`link_score.py`](link_score.py) (committed first, `b6ffabc2`) on the forecasts frozen at `e19bed35`. No refit. Method: [`METHOD.md`](METHOD.md).

## Verdict: it failed
On the 807 counted final links, ridge did **not** beat the smart simple rule, and its shuffled copies did about as well.

| Ridge against | Gain (95% interval) | Clear? |
|---|---|---|
| no link | +0.00389 (+0.00094 to +0.00675) | yes |
| position average | +0.00365 (+0.00069 to +0.00642) | yes |
| **smart simple rule** | **+0.00003 (-0.00023 to +0.00059)** | **no** |

**Shuffled copies:** 8 of 19 gained as much over the smart rule. The rule asked for none.

Gain is how much the squared error drops (error is weighted by how well each link is measured). Ridge's error was 0.00680 and the smart rule's 0.00683.

**In plain words:** a link we haven't measured can be forecast from how well its two stats repeat and how they go together now. The stats' descriptions, in the model that counted, added nothing.

## Readings (not the verdict)

### Do the easy answers help at all?
Yes. The smart rule beats both, on both sets.

| Smart rule against | Final | Half-new |
|---|---|---|
| no link | +0.00387 (+0.00064 to +0.00687) | +0.00505 (+0.00146 to +0.00809) |
| position average | +0.00363 (+0.00055 to +0.00655) | +0.00445 (+0.00119 to +0.00743) |

### Every model against the smart rule
| Model | Final: gain (interval) | copies as good | Half-new: gain (interval) | copies as good |
|---|---|---|---|---|
| ridge | +0.00003 (-0.00023 to +0.00059) | 8 of 19 | +0.00006 (-0.00013 to +0.00043) | 14 of 19 |
| low-rank | +0.00005 (-0.00022 to +0.00105) | 5 of 19 | +0.00007 (-0.00019 to +0.00061) | 14 of 19 |
| trees | +0.00020 (-0.00043 to +0.00084) | 5 of 19 | +0.00078 (+0.00025 to +0.00150) | 4 of 19 |
| network | -0.00022 (-0.00117 to +0.00074) | 0 of 19 | +0.00101 (+0.00003 to +0.00201) | 0 of 19 |

Half-new links have one end in a family the models never saw.
- **The network on half-new** is the one place where the descriptions look useful: it beats the rule, barely, and no copy matches it (the copies average 0.00000).
- **It did not carry to final links,** where both ends are new. My guess is that it learned the habits of the stat it had already seen. That is untested.
- **Trees on half-new** also clear zero, but their copies average +0.00058 of the +0.00078, so most of that gain doesn't come from the descriptions.

### How much of the removable error goes away
"Removable" is the gap between forecasting no link and the best anyone could do given the noise in the values (final 0.00387, half-new 0.00342).

| Set | Average | Smart rule | Ridge | Low-rank | Trees | Network |
|---|---|---|---|---|---|---|
| Final (807) | 4% | 57% | 57% | 57% | 60% | 53% |
| Half-new (4,983) | 6% | 53% | 54% | 54% | 61% | 63% |

### By position (final links, error; lower is better)
| Pos | Links | Noise floor | No link | Average | Smart | Ridge | Trees | Network |
|---|---|---|---|---|---|---|---|---|
| QB | 262 | 0.00868 | 0.01038 | 0.01060 | 0.00969 | 0.00950 | 0.00947 | 0.01012 |
| RB | 241 | 0.00412 | 0.01060 | 0.01029 | 0.00839 | 0.00820 | 0.00795 | 0.00870 |
| WR | 110 | 0.00184 | 0.00621 | 0.00613 | 0.00291 | 0.00284 | 0.00261 | 0.00358 |
| TE | 110 | 0.00451 | 0.01446 | 0.01387 | 0.00963 | 0.00986 | 0.01021 | 0.01043 |
| DL | 28 | 0.00084 | 0.01041 | 0.00858 | 0.00384 | 0.00391 | 0.00267 | 0.00241 |
| LB | 28 | 0.00088 | 0.01766 | 0.01755 | 0.00499 | 0.00535 | 0.00482 | 0.00424 |
| DB | 28 | 0.00058 | 0.01176 | 0.01214 | 0.00372 | 0.00395 | 0.00434 | 0.00318 |

QB values are mostly noise, so there is little to win there. Half-new positions are in [`score_positions.csv`](score_positions.csv).

### More training links (the computing question)
| Share of links | Ridge, final | Smart, final | Ridge, half-new | Smart, half-new |
|---|---|---|---|---|
| 10% | 0.00705 | 0.00704 | 0.00791 | 0.00791 |
| 30% | 0.00692 | 0.00693 | 0.00795 | 0.00799 |
| 100% | 0.00680 | 0.00683 | 0.00786 | 0.00792 |

For these two, ten times the links barely matters (10% and 30% are averages of five draws). Trees and the network were not refit on smaller shares for the sealed sets.

### The CEO's three links
One forecast each, made before the value was opened. These are the grid's own measurements, **not a verdict on the hunches.**

| Claim | Pos | Pairs | Smart forecast | Ridge forecast | Measured (95% interval) |
|---|---|---|---|---|---|
| H348: other tackles to sacks and tackles for loss | DL | 747 | -0.11 | -0.11 | -0.15 (-0.22 to -0.09) |
| H348 | LB | 143 | -0.04 | -0.04 | -0.01 (-0.18 to +0.16) |
| H349: target share to catches per pass play | TE | 247 | +0.24 | +0.22 | +0.20 (+0.07 to +0.32) |
| H349 | WR | 613 | +0.22 | +0.20 | +0.18 (+0.11 to +0.25) |
| H350: QB hit rate to sack rate | DL | 747 | +0.28 | +0.30 | +0.26 (+0.20 to +0.31) |
| H350 | LB | 143 | +0.14 | +0.14 | +0.24 (+0.02 to +0.47) |

All twelve forecasts fall inside the measured interval, and the plain rule does it about as well as ridge.

## The case against this result
- **The test was close to lost before it was opened.** On tune, ridge took the heaviest penalty tried, which makes it nearly the smart rule. So this says little about whether descriptions *can* help.
- **Nine final families is not many.** The interval allows ridge to be up to 0.00059 better, about a fifth of what the smart rule leaves on the table. A small real gain could be missed.
- **The readings are many.** With eight model-and-set comparisons, the network's half-new win (low end +0.00003) could easily be luck.
- **DL, LB and DB have 28 final links each,** so their rows are thin.
- **Links are not causes,** and players with two seasons are the ones who kept their jobs.

## Still closed
The check-era values (2006-2015) were not read; their file was only hashed. The surprise list (I1221) waits for its go-ahead. Excluded pairs and near-copies were not scored.
