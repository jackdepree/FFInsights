# H416 on the same drive: the rules, written before any result

2026-12-29. **This design was made after the first H416 results were seen** (no clear carry-over from first half to second). The CEO then asked: "Yes, can you please test Hunch 416 on the same drive?" The CEO's claim (35%, given before any test): shorter third downs help the passing game most by far, men in the box a little, play action almost nothing.

**Seen before writing:** the first test's results (team-game halves), and that men in the box and play-action rates go with first downs for short-yardage reasons. Nothing has been split by a run on the same drive.

2016-2024 regular season (play action 2022-2024). Intervals 90%, 400 resamples of whole games.

## The unit

A **series** (one set of downs) with a designed run on first or second down; the first such run is its **anchor**. No scrambles, kneels, aborted snaps or two-point tries. **The run result (X):** yards gained minus the league's usual yards from that down, distance, field zone and season, in SD units. **Moved:** a dropback gains a first down or touchdown.

## (a) Later dropbacks in the same series. This decides.

- **Rows:** anchors that did **not** themselves move the chains, with a later dropback in the series; the first such dropback.
- **A series with no later dropback:** if the run itself moved the chains, it never needed one: it is counted and reported (the share by run result), and is not a passing result. That split depends only on the run and the distance, so leaving those out picks on the cause, not the result: the reading is "among runs short of the sticks, a longer one against a shorter one". The rest without a dropback (a later run converted, a penalty, a fumble) is picked partly by what follows: its share by run result is shown, with what the answer would be at worst (Lee bounds, longer-than-median against shorter).
- **Held:** the same offense in the same game; down and distance before the run, field zone, score gap, quarter, shotgun and men in the box on the run.
- **Total:** moved on that dropback, per SD of X.
- **Three paths.** *Distance:* each dropback's usual rate of moving from its down and distance (league), against X. This is the plain version too: conversion by distance, times how much a good run shortens it. Shown beside with EPA (which already prices distance, so expect about nothing) and on third downs alone. *Men in the box* and *play action:* what each is **beyond its usual level for that down and distance**, against X, times what one more man (or a fake) is worth with down and distance held, from all dropbacks. *Rest:* the total minus the three.
- **What the order does:** distance is given any box or fake that comes only from the shorter distance. Box and play action get what is beyond it. Shown beside: both without holding down and distance.
- **Seasons:** the three paths side by side on 2022-2024, and distance and box also on 2016-2024.

## (b) The next series on the same drive

Distance has reset. It exists only if the drive survived, which the run affects. **Designed around:** rows are anchors whose **own run** moved the chains (no touchdown), so entry depends only on the run; the read is a bigger run against a smaller one among those, and the first dropback of the next series, with that series' field zone also held. Beside it, selected and labelled so: all anchors whose series was moved by any means.
**About zero** means the total's interval sits inside ±0.01.

## (c) A great run game as an offense that has run well before

Team-games from the fourth game on. X: designed-run EPA per carry in the season's earlier games, against the league, pulled toward 0 by n/(n+100). Result: moved per dropback this game; the same paths. **Held:** season, home, the offense's earlier moved rate, the opponent's earlier run and pass defense. It goes beside, not deciding: **(a) and (b) decide, because the CEO asked about the same drive** and they compare one game with itself; (c) compares different offenses, so it can only say "goes with".

## Zero checks

- (a) and (b): the last dropback from an **earlier series of the same drive**, against X. It happens before the run, whatever the run does; a dropback in the anchor's own series is left out, since holding the distance holds its result.
- (c): the **opponent's** dropbacks in the same game.
If a check's interval excludes zero, its size is shown beside the reading and the verdict says "goes with".

## Planted sizes (per SD of X; 200 draws; X shuffled inside the offense-game, or the season for (c))

| Reading | Planted |
|---|---|
| (a) total; distance path | +0.05; +0.05 |
| (a) box path; play-action path | +0.002; +0.002 |
| (b) total; box; play action | +0.008; +0.0015; +0.0015 |
| (c) total; distance; box; play action | +0.006; +0.003; +0.0015; +0.0015 |

Nothing planted runs beside each. **Under 60% found: that reading stays closed, "can't see it".**

## Claude's odds (new, for these readings), middle and 80% range

- **The CEO's whole claim as worded** (distance most by far, box a smaller boost that is above zero, play action about zero): **20%**.
- (a) distance path is the largest by at least three times: **95%**. It is close to arithmetic, so it says little by itself; its size against the other two is the finding.
- (a) total +0.06 (0.035 to 0.08); distance +0.06 (0.04 to 0.075); box +0.001 (−0.001 to 0.003); play action 0.000 (−0.001 to 0.002).
- (b) total +0.003 (−0.006 to 0.012); about zero: 45%.
- (c) total +0.004 (−0.005 to 0.014).

## Which seasons decide (added while writing the plants, before any result)

The three paths are compared, and box and play action read, on 2022-2024 (same plays). Box "above zero" is read on 2016-2024, its longest.

## Verdict wording

- **Holds:** (a) distance is above box and above play action (both differences above zero) and at least three times the larger of them; box's interval is above zero; play action's is inside ±0.003.
- **First part holds:** distance "most by far" as above, the rest not shown. Said as such.
- **Fails:** another path is above distance, or distance is inside ±0.003.
- **Unclear:** else.
- (b) about zero supports the order; (b) clearly above zero means something other than distance carries too.
- All "goes with". The CEO closes the hunch.

## Method

Plants first, committed. Then opened. Then the deciding numbers again in separate code (`rebuild.py`).
