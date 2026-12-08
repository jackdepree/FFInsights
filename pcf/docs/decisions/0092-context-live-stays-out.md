# 0092: context-live stays out of the live run

**Date:** 2026-12-08 · **Decided by:** Claude (technical call for `live-experts` round 2, step 4; for the CEO's veto) · **Applies to:** `pcf ledger run`

## Context
Step 4 named context-live. Its output is, for every play, what the situation and both sides' calls say should have happened (decision 0036).

## Call
**No adapter.** It has nothing to write before kickoff:
- its inputs are the calls made on each play, which don't exist until the play is run;
- those calls (FTN's charting) are known about 14 days after the game;
- its outputs are keyed by play, and its interface card says they are never an input to a forecast before that game.

The ledger holds forecasts made before kickoff, so a row from context-live would be a description of a played game, not a forecast. Its weekly post-game table is a data job, and could be scheduled as one if a downstream model needs it live (none does yet).

## Why not the alternative
**Average its player or team context over past games and log that as a forecast:** a new quantity nobody has backtested (brief, call 1).
