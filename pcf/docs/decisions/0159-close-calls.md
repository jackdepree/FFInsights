# 0159: close calls: the technical calls (2026-12-29)

- **One reader** (`projects/retro/close_calls/reader.py`) is the only way to 2025: regular-season Weeks 1-16, and a 2025 row with no week raises.
- **The old season seal is not lifted.** H335 and H336 run the original code with its loaders swapped for the reader and its `seal()` call left out; `unseal()` is never called.
- **35 rows measured** (12, then the other 22 and H321 with a stand-in), each with its direction committed before 2025 was read for it.
- **Smaller versions on 2025** where a model history ends in 2024: H321, I441, I604, I1247, I260, I1522 (LIST.md, second amendment).
- **H112 was rerun** after a season range stuck at 2024 crashed it; no 2025 number had been seen.
- **The pass rule decides,** with the plain coin chance reported beside and ahead of it.
- **H416's design is `chains/games.py`** (first half against second), where its close result comes from; the list had named another.
- **No hunch was run alone** (under 80% power pooled), so no pooled range was computed.
- **The power check used each first range's width,** not planting play by play.

Results: [`projects/retro/close_calls/RESULTS.md`](../../projects/retro/close_calls/RESULTS.md).
