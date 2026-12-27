# H383 and H382: what came out (2026-12-26)

**In plain words.** A new man didn't make his neighbors look worse, in any way free data can see. And with the same personnel on the field, a top deep receiver didn't bring a lighter box. Claude proposes **failed in the secondary; can't be seen on the line** for H383, and **failed** for H382's box, with its yards part **can't be seen**. A dip of up to 0.25 yards a throw isn't ruled out. Neither changes WAR or VOE.

Rules, committed first: [`TESTS_RULES.md`](TESTS_RULES.md). Ranges are 90%.

## H383: a new man makes his neighbors look worse for a while — proposed: failed in the secondary; can't be seen on the line

For the CEO's case (rookie for veteran) the range reaches +0.25: **a dip of up to 0.25 yards a throw isn't ruled out.** A collapse of the planted +0.5 is.

**Corners and safeties** (2018-2024): yards allowed on throws at the neighbor, first three games after the change, against unchanged secondaries. Positive means worse. The test was sized to find +0.5 yards a throw.

| Change | Changes | Drop, as ruled | Drop, corrected | Then fading, corrected |
|---|---|---|---|---|
| **Rookie in for a veteran (the CEO's words, decides)** | 216 | -0.09 (-0.41 to +0.23) | **-0.07 (-0.39 to +0.25)** | -0.02 (-0.55 to +0.50) |
| Any new man | 820 | +0.04 (-0.12 to +0.20) | +0.10 (-0.06 to +0.26) | +0.24 (-0.03 to +0.50) |
| Veteran new man | 586 | +0.09 (-0.10 to +0.27) | +0.17 (-0.02 to +0.35) | +0.33 (+0.01 to +0.65) |
| Old man hurt | 400 | +0.09 (-0.14 to +0.32) | +0.13 (-0.11 to +0.36) | +0.21 (-0.14 to +0.56) |
| Old man benched | 420 | -0.01 (-0.21 to +0.18) | +0.08 (-0.12 to +0.27) | +0.26 (-0.14 to +0.66) |

- **Planted check** (rookie for veteran): a +0.5 drop found 83% (96% corrected), no false alarms. The fade found only about half the time.
- **Seasons** (rookie for veteran, corrected): one reverses clearly, 2021 at -1.00 (-1.69 to -0.31). The rest straddle zero.
- **Rebuild** (regression): rookie for veteran -0.12 (-0.40 to +0.16); any new man +0.09 (-0.07 to +0.25).

**Line** (2016-2024): the neighbor's own penalties per 100 snaps. **Blocking can't be seen**: free data doesn't name the blocker. No rise: -0.012 (-0.033 to +0.009) corrected, when +0.12 would have been found. Rebuild +0.002 (-0.019 to +0.023).

**A new starter in week 1:** can't be checked. Too few teams return a whole unit to compare with, so nothing was opened.

### The flaw found in the rules' own design
- As ruled, the match read a "change" where nothing changed: -0.11 yards a throw, -0.04 penalties. Matched men never have quite the same earlier form, and the leftover pulls one way.
- So the line's "fewer penalties after a change" (-0.047, range below zero) was **all flaw**.
- The made-up date (three games early) failed for "any new man" in the secondary as ruled: -0.21 (-0.38 to -0.04). It passed for the deciding group: -0.18 (-0.48 to +0.12).
- **The correction was added after seeing results.** It adjusts each match for the gap in earlier form ([`h383.py`](h383.py) `--adjust`; [`h383_adjusted.txt`](h383_adjusted.txt), as ruled in [`h383.txt`](h383.txt)). Nothing-changed then reads about zero. The verdict is the same either way.

### A lead, not a finding
With a **veteran** coming in, the dip is near +0.17 and fades (+0.33). It was found after the fact, it isn't the CEO's rookie, and these neighbors were playing about 0.2 better than matched men just before the change. Part of it may be them coming back to normal.

## H382: a deep threat creates the light box — proposed: failed for the box; yards can't be seen

Run plays, 2017-2024, the same man sitting in the same game, personnel and formation. 251 deep-threat seasons against 544 ordinary ones.

| Deep threats' on-off gap less ordinary receivers' | Estimate | Could the test see it? |
|---|---|---|
| **Men in the box, personnel and formation held** | **-0.014 (-0.034 to +0.006)** | -0.08 men: found 100%, false alarms 4% |
| Men in the box, only the man and game held | -0.039 (-0.077 to -0.001) | |
| Men in the box, all plays, held | -0.026 (-0.041 to -0.011) | |
| Yards a run | **not opened** | +0.10 yards: found only 40% |

- **Does the box still move with personnel held?** Hardly. On runs it is a hundredth of a man, and no season is clear. On all plays there is a shade, a third of what we planted.
- **Fake outcomes:** yards to go -0.04 (-0.15 to +0.08), fine. Expected pass rate +0.012 (+0.006 to +0.018), not zero: deep threats are on in slightly more passing spots. That would help the claim, not hurt it.
- **Rebuild** (cell means): box -0.009 (-0.027 to +0.009) with down, distance and pass rate held.
- **One slip to own:** the rebuild also printed raw yards (+0.18, +0.05 to +0.31) although the rules kept yards shut. It holds no situation, and the verdict doesn't use it.

## The case against
- **Yards a throw is a blunt grade.** If quarterbacks go after the new man, neighbors see fewer throws, and this number doesn't count that.
- **After-games count only while the new man plays.** Coaches pull the ones who collapse.
- **The communicator may be one man** (the center, the safety who calls the defense). All regulars were pooled by unit.
- **A deep threat may move the safeties, not the box.** Free data has no safety depth.
- **The man who replaces him may be fast too**, so defenses don't change.

## Findings
- **F1550** A new corner or safety doesn't make the others allow more a throw: rookie for veteran -0.07 (-0.39 to +0.25), any new man +0.10 (-0.06 to +0.26).
- **F1551** A new lineman doesn't raise his neighbors' penalties: -0.01 (-0.03 to +0.01). Their blocking can't be seen.
- **F1552** (method) Nearest-match before-and-after on a noisy rate reads change where nothing changed. Adjust for the gap in earlier form, and check an unchanged group reads zero.
- **F1553** With personnel and formation held, a top deep receiver moves the run box by -0.01 men (-0.03 to +0.01).
- **F1554** This design can't see 0.10 yards a run from a receiver sitting.

## Run again
From `pcf/`, with `PYTHONPATH=src` and `PCF_DATA_DIR` set: `h383.py`, `h383.py --adjust`, `h382.py`, `rebuild.py` in this folder. Each printed file has the same name.
