# The first model's result, reviewed

2026-12-25, the strategy chat. Scored once on `claude/chain-model-ac0f9a` (a8438d0f, not merged; the full report is its `RESULT.md`). **By the rules set beforehand, it works**, so the second angle (the family tree) doesn't run.

Squared miss on stats it never saw, lower is better:

| | Cells | Simple rule | Our model | Gain (95%) |
|---|---|---|---|---|
| **Warm:** told whether the stat repeats, asked the harder questions | 414 | 0.0224 | 0.0086 | **+0.0138 (+0.0044 to +0.0181)** |
| **Cold:** told only what kind of stat it is | 728 | 0.0433 | 0.0205 | +0.0228 (-0.0013 to +0.0405), a tie |

None of 19 copies with scrambled descriptions did as well, either way. The warm model was ahead in all 8 families.

## Checked
The warm forecasts were rebuilt from the open cells and the easy answers, and match to rounding. The scoring commits came in the right order. The headline gain came out the same in separate code.

## How far to trust it
Added after the answers were opened, so these are readings and not verdicts:
- **A smarter simple rule nearly ties it.** Using the better of "the average" and "the straight line" for each question, as picked on the open cells, the gain is +0.0117 (-0.0007 to +0.0200). Without passing and receiving yards it's +0.0022 (-0.0016 to +0.0109).
- **It loses on the CEO's own question.** For "does it follow him to a new team?", the straight line is ahead (0.0127 against 0.0178, a tie).
- **It wins on** "does the next man in the seat inherit it?" (+0.005, clear) and "does it forecast the next game's yards?" (+0.018, just clear). The second is partly built in: yardage stats forecast yards.
- **On the cells no list of ours had** (317 cold, 180 warm): cold +0.042 (+0.011 to +0.049), warm +0.016 (-0.005 to +0.021).
- Eight uneven families make every interval rough.
- The 10%, 30% and 100% comparison was run on the tuning part only. There, more cells kept helping.

## What it does and doesn't show
**It shows** that what we know about some stats carries to stats we haven't measured. **It doesn't test** the order of discovery, or whether harder leaps can be forecast: no dates or difficulty went in. That part of H342 is untested. The model also can't invent a new stat or question; it fills in blanks in a grid we drew.
