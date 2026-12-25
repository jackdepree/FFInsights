# H347 to H350, reviewed

2026-12-25, the strategy chat. Tested on `claude/hunches-347-350-734320` (4af93ecf, not merged) to [`RULES_H347_H350.md`](RULES_H347_H350.md). **Rebuilt here in separate code** ([`links_rebuild.py`](links_rebuild.py)): same player counts, and every weight checked matches to 0.01. Weights are in standard deviations, 90% intervals. **The verdicts are proposed, not closed.**

| | Claim | CEO, Claude | Proposed | Why |
|---|---|---|---|---|
| H347 | Cushion comes from scheme and alignment | 40%, 50% | **Unclear** | New team's usual cushion +0.15, his own old one +0.12; gap +0.03 (-0.13 to +0.21). 172 moves |
| H348 | Tackles are big plays that nearly happened | 30%, 25% | **Failed** | Other tackles go with slightly *fewer* big plays next season: -0.06 (-0.11 to -0.02). 952 pairs |
| H349 | Target share tells next season's receptions per pass play | 20%, 60% | **Held** | +0.24 (+0.16 to +0.30) beyond his own past rate. 853 pairs, WR and TE |
| H350 | QB hit rate tells next season's sack rate | 20%, 75% | **Held** | +0.33 (+0.26 to +0.41) beyond his own past sacks, which then add +0.01. 952 pairs |

## What to know
- **H347.** The second part held (+0.49, +0.27 to +0.74), but because separation travels with the man. Neither he nor his new team says much about cushion. **The test is weak:** it finds a real 0.10 a quarter of the time. Depth of target goes with cushion more than either one (-0.37), which hints at alignment, but it's from the same season.
- **H348.** Near tackles add nothing (+0.01). They beat far ones only because far tackles point down. Tackles thinned to be as rare as sacks carry 0.09 to a new team, against 0.41 for all of them and 0.13 for sacks, so "tackles are just common" fits.
- **H349.** On its own, share is a slightly worse guide than his past catching (0.59 against 0.63); it adds to it. It isn't only playing time: with his share of pass plays in as well, +0.16 (+0.01 to +0.31), only just clear (added after the results). Nothing for running backs (-0.01).
- **H350.** Holds for linemen (+0.40) and edge (+0.29). **Once pressures are known, hits add nothing clear** (+0.07, -0.04 to +0.18). So hits are a stand-in for pressures where pressures don't exist. Nothing for team defenses.

## What each would add once closed
F1124 to F1127 are kept for these. H349 and H350 are forecasts from the season before, not causes.
