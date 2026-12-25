# The link grid's result, reviewed

2026-12-25, the strategy chat. Scored once on `claude/link-grid-347837` (11363865, not merged; its `RESULT.md` has everything). **By the rules set beforehand it failed (I1219):** our model beats "no link" and the average, but only ties the smart simple rule.

**A link:** what stat A this season says about stat B next season, once B this season is known.

Squared miss on 807 links between stats it never trained on. The noise alone is 0.00387:

| | Miss | Our model's gain (95%) |
|---|---|---|
| No link | 0.01069 | +0.00389 (+0.0009 to +0.0068), clear |
| Position's average | 0.01045 | +0.00365 (+0.0007 to +0.0064), clear |
| **Smart simple rule** | 0.00683 | **+0.00003 (-0.0002 to +0.0006), a tie** |
| Our model (ridge) | 0.00680 | 8 of 19 scrambled copies did as well |

## Checked
Before opening: the simple rules' forecasts, 60 sealed links' inputs and 60 open links rebuilt from the player data, no difference; seals intact. After: the scores rebuilt in separate code and match.

## What we learned
- **The simple rule is the useful part.** It knows only how well A and B each repeat, and how they go together this season. It removes 57% of the error that isn't noise. When it calls a link bigger than 0.10 it has the direction right 95% of the time on final links (57 of them) and 85% on the 718 with one new end (added after the results).
- **It called the CEO's three claims without seeing them:**

| | Position | Rule said | Measured (95%) |
|---|---|---|---|
| H348 tackles to big plays | DL, LB | -0.11, -0.04 | -0.15 (-0.22 to -0.09), -0.01 (-0.18 to +0.16) |
| H349 target share to catches | WR, TE | +0.22, +0.24 | +0.18 (+0.11 to +0.25), +0.20 (+0.07 to +0.32) |
| H350 hits to sacks | DL, LB | +0.28, +0.14 | +0.26 (+0.20 to +0.31), +0.24 (+0.02 to +0.47) |

- **Most links are probably one talent seen twice.** That is what the rule describes, and invented players with a single talent gave links of 0.17 to 0.44. So a link the rule expects isn't a discovery. **One the rule gets wrong might be.**
- **What a stat is called adds nothing clear.** On links with one new end, the network and trees beat the rule (+0.0010, +0.0008, both just clear), but not on the final links.
- **More links don't help the rule:** it does about as well trained on 10% of them.

## What it changes
The surprise list (I1221) should use **the simple rule's** misses, not the model's. The check seasons (2006-2015) are still sealed for it. No bigger model on this grid without the CEO.

## Limits
Nine final families, so a small gain could be missed. Few defender links in the final part (28 each for DL, LB, DB). Only players who kept their jobs two seasons. A link isn't a cause.
