# Version 1.3c (written 2026-12-30, before any 1.3c run)

Two reasons only: **a new fault** and **a departure from the CEO's answer**. It is not a second try at 1.3b's gate; [1.3b's fail](RESULTS_SHAPE.md) stands.

- **The fault** (found by the strategy chat on the 1.3b page, confirmed in the code): every blocked rusher moved at the outside man's 3.5 yd/s, so the middle of the pocket caved in. The edge-only gate could not see it.
- **The departure:** the CEO's hitch step answers a **ridden** rusher; 1.3b stepped for any wide rusher near the quarterback's depth.

**Seen when written:** all 1.3 and 1.3b numbers and the 1.3b page. **Not seen:** any 1.3c number.

## The changes (switches `push` and `ridden` in `sim6.py`; everything else is 1.3b)
| Rule | What it is | Whose |
|---|---|---|
| **Push** | A held rusher not going around (interior, or an edge man going through or inside, including one who turns inside a wide blocker) moves at **1.4 yd/s in an even match**, moved by the match-up as the ride is. The number is `PUSH_EVEN` in `shape3.py`, one line to change. It is arithmetic, not fitted: met at the line about 0.4 s in, 3 yd deep at 2.5 s | Ours; the CEO is being asked how deep they should be |
| **Ride** | An outside man keeps 1.3b's ride | 1.3b |
| **Hitch step** | Only when a held outside man the quarterback has seen is level with or behind him: one step of 1 yd up, then he holds. No other step up. The side slide stays | The CEO's |
| **Held man's turn** | Unchanged, 2.5 yd behind | CEO's depth |

## The gate: one run, no fix
The five lines of [`RULES_SHAPE2.md`](RULES_SHAPE2.md), same plays and settings, plus two. All seven must pass.

| New line | Must be | How measured |
|---|---|---|
| Depth of blocked interior men at 2.5 s, middle | 2.0 to 4.5 yd | With the five, sacks off |
| Quarterback within 3 yd of his set spot (8 deep, middle) at 4 s | at least 90% of plays not sacked by 4 s | A second pass with the settings' own sacks on, throw held |

"Passes behind" is reported whether it passes or not.

## The page
Dice seed **7241**, the same rule as [`PAGE_SHAPE.md`](PAGE_SHAPE.md) (first 6 plays drawn with an edge rusher going outside, four rushers, the first of the gate's settings, sacks on), but the ball goes at **4.5 s** if there is no sack, and the page says so. Made whether or not the gate passes. Every man's depth at 1.5, 2.5 and 3.5 s is printed and read before reporting.

## Bets (Claude, before any 1.3c run)
| Idea | Claim | Odds | Middle | 80% range |
|---|---|---|---|---|
| I1828 | All seven lines pass | 20% | 5 of 7 | 4 to 6 |
| I1829 | The CEO calls 4 or more of the 6 new plays believable | 8% | 1 of 6 | 0 to 3 |

By line, not registered as ideas: interior depth passes 70%; quarterback line passes 65%; "passes behind" stays above 3.5 yd 60%.
