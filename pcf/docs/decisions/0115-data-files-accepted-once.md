# 0115: 110 data files stay in the public repository, once

**Date:** 2026-12-26 · **Decided by:** the CEO ("Accept"), on the build chat's flag and the strategy chat's recommendation

- **What:** joining `pcf/retro-15` into `main` (`ab2d3dcb`) brought 110 CSV and parquet files, about 23 MB, most of it in `projects/maps/chains/`. Rule g keeps data out of git except small final outputs.
- **Decision:** accept these files once, as they are. The unpushed history isn't rewritten.
- **Why:** the reports cite commit ids to show that rules and forecasts were frozen before scoring; cleaning the history would break those ids.
- **What they are:** our own results, forecasts and log text; a few list named players' injury status from public data. Checked by name, size and the CSVs' first rows, not every row.
- **From now on:** rule g stands. Large outputs go in `pcf/data/`, and a merge is checked for added data files before it lands.
- **Not decided here:** pushing `main`.
