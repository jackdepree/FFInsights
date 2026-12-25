# The grid model: review before the final part is opened

2026-12-25, the strategy chat, on `claude/chain-model-ac0f9a` at 470eb214. **Cleared to score once.** No sealed value was read.

## Checked
- **No peeking, cold:** the frozen forecasts of the rival, the ridge and the network were rebuilt from the open cells alone and match to rounding.
- **No test stat is in training.** The split, spellings and method were committed before any cell was measured, and the stat list hasn't changed since.
- **A tougher simple rule doesn't explain it on tune:** the position's average plus the average for that kind of number (rate, yards, share) scores 0.0662. The chosen ridge scores 0.0409, clear of it (+0.025, 95% +0.018 to +0.031), and is ahead of the position average in 7 of 8 families.
- The warm forecasts weren't rebuilt: they use the final stats' easy answers, which stay sealed to me. Their code was read.

## What to know before the answer
- **One family is over half the test:** passing and receiving yards hold 389 of 728 cold cells. The other seven have 12 to 125. The interval from eight uneven families is rough.
- The CEO's own example is in it: yards per route run and yards per attempt are both final stats.
- Beating the rival cold means the *kind* of stat tells us how it behaves. That's useful, but it's less than the CEO's claim, which is nearer to warm.

## How the result is read (fixed now)
**The verdict is the one in `MODEL_RULES.md` and `score.py`, unchanged.** Beside it, and never instead of it:
1. The tougher rule above as a second cold rival, frozen before scoring.
2. The gain without passing and receiving yards, and the number of the eight families where the model is ahead.
3. The gain for each question.
4. If the interval is clear but the gain disappears without passing yards, it's called "works for one family", and angle 2 still waits for the CEO.

**Single cells stay closed.** Only totals are printed, so the CEO can still make picks on the final stats before seeing any of them.

**A correction:** the strategy chat asked the CEO for picks on catch rate, yards after catch, touchdowns and target share. Those are training and tuning stats, so they can't be scored against the model. The final receiver stats are yards per route run, yards per target, yards per catch, 20-yard catches, separation, cushion, share of receiving yards and screen targets.
