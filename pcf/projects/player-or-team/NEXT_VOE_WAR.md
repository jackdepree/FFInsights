# What next for VOE and WAR

2026-12-25, the strategy chat, answering the CEO: "What can we work on next to improve war and voe?" Nothing here is started.

## In short
**Receivers first.** They are WAR's weakest position, and we already hold a better way to score them that nobody has put in.

## The options
| # | Work | Why | Against it |
|---|---|---|---|
| **1** | **Receivers scored without interceptions** (I1116) | WAR counts only 8% of a receiver's rating in the next game (F742: QB 26%, linebacker 123%). For receivers who moved, points with interceptions out carry 0.31 against 0.19 (F1011) | 22 other receiver designs failed (F1013), and adding separation, drops, first downs or target share to VOE's value did nothing (I1227 to I1230). I1116 changes what is scored, not what is added |
| 2 | **The fake league** (I1213 to I1215; the CEO's go, 2026-12-24) | Our defender tests miss effects we plant. A league where we know the true skill shows which method can find it | It improves how we test, not the values, at first |
| 3 | **Publish the corrected VOE** | The code is fixed, the table isn't; the snap-count fix (F1134) goes in with it | Upkeep. No forecast gain expected |
| Not now | More run-defense credit | Four tries failed (F1132, F1133) | |

## Order
1, then 2. 3 can go any time. The CEO's take on receivers comes before any build.

**Later the same day:** the CEO picked receivers. Credit for earning throws (I1241) is dropped: WAR already has it. See [`RECEIVERS.md`](RECEIVERS.md).

**I1116 is tested: a tie.** VOE and WAR keep their receiver values. What is left on receivers is the CEO's: gravity, clear-outs and blocking (H361 to H363).

## The order after receivers (2026-12-25, for the CEO's word)
H361 and H363 failed and H362 is unclear, so receivers are done for now ([results](H361_H363_RULES.md)).

| # | Work | Why | Against it |
|---|---|---|---|
| **1** | **Quarterbacks: count their runs** (I1242) | WAR rates a quarterback on dropbacks where he is named the passer. Scrambles and designed runs are missing. Adding both read +0.042 beside shipped | Found on the side; one of 19 random copies did as well; the weekly error tied |
| **2** | **Quarterbacks and receivers: count a pass once** (I1243) | WAR's season value gives both men the whole play | It changes what the season value says about players, not the weekly forecast |
| 3 | **Defenders: the fake league** (I1213 to I1215) | The CEO's go, 2026-12-24. Our tests miss defender effects we plant | It improves how we test first |
| 4 | **Linemen** | WAR's top four are all Ravens, and 73% of the spread is between teams; VOE has no linemen at all | No free data grades a block |
| Any time | Publish the corrected VOE | The code is fixed, the table isn't | No forecast gain expected |

1 and 2 go together: both change how WAR reads the quarterback.

**Row 2 was a mistake:** the board already splits a pass 50/50 (decision 0100). See [`QB_RUNS.md`](QB_RUNS.md).

**The newer plan:** [`VOE_WAR_PLAN.md`](VOE_WAR_PLAN.md).
