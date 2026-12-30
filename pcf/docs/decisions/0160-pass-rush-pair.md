# 0160: one pass-rush rating (I1674): the technical calls (2026-12-29)

- **Edge and interior by position and weight:** DE under 280 lb and OLB of 240+ are edge; DT, NT and
  DE of 280+ are interior. It let some off-ball linebackers in; a labelled rerun without them agrees.
- **Saved versions only:** VOE 3's `rush` value and WAR 7's `forward_points / plays`, the ones the
  on/off judge used. No model was refitted.
- **Hits plus sacks is counted once a play** (F1603: the sacker usually gets a hit on his own sack).
- **The deciding number is the mean of the two outcome correlations,** edge and interior pooled after
  z-scoring each within season.
- **Plain stats are a fixed recipe** (two pulled rates, half each), so no weights could be tuned.
- **"Better single" is picked inside each resample,** which leans against the pair a little.
- **2025 is read through `pass_rush_pair/reader.py` only,** weeks 1-16, once, after the recipe commit.
  The on/off repeat on 2025 was part of that read.
- **The verdict:** not shown, so nothing ships; a tie goes to the simplest, which is also ahead.

Results: [`projects/war/pass_rush_pair/RESULTS.md`](../../projects/war/pass_rush_pair/RESULTS.md).
