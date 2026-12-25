# The review of H343 to H346

2026-12-25, the strategy chat. The test is on branch `claude/movers-picks-e0790b` (f4cb68a7, merged the same day): `picks/METHOD.md`, `picks/REPORT.md`. The rules are [`PICKS_RULES.md`](PICKS_RULES.md).

## The numbers hold up
I rebuilt every stat with separate code ([`picks_rebuild.py`](picks_rebuild.py)), from the raw play-by-play, participation, charting and Next Gen files. Positions, rosters, snaps and the PFR counts come from our built tables, so a mistake inside those would be shared. **All 20 mover and stayer correlations match to 0.001, with the same number of movers.** My intervals use other random draws and differ by 0.01 at most. The definitions and checks were committed before the real numbers.

| | Pick | Gap (90%) | Call |
|---|---|---|---|
| H343 | Follows a receiver most: yards per route run, separation, depth of target | +0.14 (+0.08 to +0.20) | **held** |
| H344 | Follows a receiver least: target share, screen share, drop share | -0.03 (-0.17 to +0.10) | **unclear** |
| H345 | Follows a rusher most: pressure rate, QB hit rate, pass-play snap share | +0.16 (+0.09 to +0.23) | **held** |
| H346 | Follows a rusher least: sacks, time to throw, tackles for loss | +0.21 (+0.14 to +0.29) | **held** |

## My extra looks (not deciding, chosen after seeing the result)
| Change | Hunch | Gap (90%) |
|---|---|---|
| Without depth of target, already known (F1) | H343 | +0.09 (+0.01 to +0.17) |
| Without snap share, which is playing time | H345 | +0.09 (+0.00 to +0.18) |
| Without time to throw, mostly the QB's | H346 | +0.23 (+0.13 to +0.32) |
| Sacks and tackles for loss as season totals | H346 | +0.16 (+0.07 to +0.25) |
| No outside linebackers at all | H345, H346 | +0.21, +0.24, both clear |
| Every outside linebacker | H345, H346 | +0.09, +0.38, both clear |

No call changes.

## What to keep in mind
- **H345 and H346 are partly one result.** Each pick's three sit in the other's comparison group, so when one wins the other gets help. Count them as about one and a half wins.
- **H345 means "the steadiest stats", not "the ones a move hurts least".** Pressures, hits and snaps repeat most for everyone. Set against men who stayed, they keep 65% of their repeat and the rest of the list keeps 75% (gap -0.10, -0.34 to +0.11).
- **H346 is mostly noise in the stats.** Sacks and tackles for loss barely repeat for men who stay (0.28, 0.29). On the share kept it's unclear.
- **H343 holds on both readings, but two of its three weren't news.** I told the CEO separation on a new team hadn't been looked at. It had: H196, F503 and F995 all found it follows him. Yards per route run is the fresh one, and alone it leans the same way without being clear (+0.10, -0.02 to +0.21). It's a wide receiver result; tight ends (42 moves) show nothing.
- **H344 missed because of target share,** the stat that follows a receiver most of all twelve (0.59). Screen share rests on 44 moves.
- **Pressure rate keeps 60% here against F441's 94%.** F441 is VOE's pass-rush value, for all defensive linemen, linebackers and backs. The two aren't the same measure, and nobody has chased the gap.
- **A flaw in my rules:** "failed" fires 22% to 38% of the time when nothing is there. No main call used it. Next time "failed" needs the interval's top below zero.
- **The grid model can't be scored on these receiver numbers again:** they've now been seen.
