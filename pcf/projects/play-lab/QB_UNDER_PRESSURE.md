# What a quarterback does with a free rusher

**Status:** the CEO's answer, 2026-12-29, for the version after 1.2. Not sent to the 1.2 build: its rules are being locked, and it already has two new knobs.

## The CEO, word for word (2026-12-29)
> What a Good Quarterback Does
>
> • Throws hot immediately (~65%–75%): He identifies the unblocked defender pre-snap or at the mesh point and replaces him—throwing directly into the vacated space to a built-in sight adjustment, slant, or flat route before the rusher can close.
> • Steps up or slides (~20%–25%): If the hot route is covered or the free rusher is coming off the wide edge, he takes a subtle step forward or laterally into a clean pocket lane to buy an extra half-second without bailing out of the structure.
> • Drifts back or throws it away (~5%–10%): He only retreats when completely trapped, and even then, he keeps his eyes downfield to throw the ball into the dirt at a receiver's feet rather than taking a catastrophic loss.
>
> What a Bad Quarterback Does
>
> • Drifts back and bails (~60%–70%): Instead of trusting the hot answer, he panics, retreats to 11–14 yards behind the line of scrimmage, and runs backward—turning a potential 4-yard completion or harmless incompletion into a 10- to 15-yard sack.
> • Drops his eyes to the rush (~20%–25%): Once he sees the free rusher, his eyes lock onto the defender rather than the coverage, causing him to miss wide-open hot outlets entirely.
> • Forces a blind panic throw (~10%–15%): If he does try to get rid of it late, he throws off his back foot without seeing underneath defenders, leading to high-rate interceptions or intentional grounding penalties

## How it would go in (Claude)
- **One trait, not six numbers.** The CEO's good and bad quarterbacks are the two ends of a "decisions" trait. When he sees a free rusher he throws hot, slides or bails, and the trait sets the odds between those two lists.
- **It aims at a miss we already have.** Version 1 made long plays against the blitz too dangerous: with six rushers and the ball held 4 s or more, 95% pressured against a real 75% (`RESULTS.md`).
- **What free data can check:** sack yards, time to throw, throwaways and interceptions against five and six rushers, by quarterback. **What it can't:** whether a rusher was free, or where the quarterback's eyes were. The percentages are the CEO's estimates.
- **A trap:** if "good" is defined by results, the test is circular. Rate quarterbacks from one season and check the next.

## A claim worth testing by itself
"Bad quarterbacks take deeper sacks." It needs only play-by-play, and it matters to WAR, which charges the quarterback for sacks. It becomes a hunch once the CEO confirms it is theirs and gives a confidence; no numbers have been looked at. `voe/sack_share/RESULTS.md` covers how often sacks happen; check there first for sack yards.
