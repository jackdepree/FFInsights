# Improving VOE and WAR: the plan offered 2026-12-25

The strategy chat, answering the CEO: "Should expand our search? Should we apply new understandings to war or voe? Should we dive deeper into a domain or method or finding?" Nothing here is started.

## In short
**Go deeper first, on one question: how much of a player's value is his team's?** Adding more stats has stopped helping, and we have just found a way to measure this.

## Why
- **More stats don't help.** 22 receiver designs (F1013), four stats added to VOE's receivers (I1227 to I1230) and four run-defense designs (F1132, F1133) all failed.
- **Watching what happens when a man goes out does.** It showed that about half of what separates two starting quarterbacks is there for their backups too ([H367](H367_RULES.md)). No lineup model of ours could split a player from his team (F752).

## The proposals
| # | Kind | Work | What we'd get | Against it |
|---|---|---|---|---|
| **1** | **Deeper** | **The team's part of every position's value:** quarterbacks first (I1248), then the rest (I1249) | Rankings that stop rewarding good teammates | Few absences at some positions; a cost of 3 points needs about 300 starts to see (F750) |
| **2** | **Deeper** | **Share a run among the men who made it:** the back after contact (I1245), who changes a run when he changes (I1246, with H332), and the quarterback's threat (I1247, with H339) | Half of a quarterback's run now goes to nobody, and a back gets all of his | Blockers can only be judged as a unit |
| **3** | **Apply** | **Publish the corrected VOE:** runs only for run defense, and the snap count fix (F1134) | The published table matches what we know | No forecast gain expected |
| **4** | **Expand** | **Tracking data from the Big Data Bowl,** for blocks | The only free look at one blocker on one run | Each download needs the CEO's yes; only some seasons and plays |
| Waiting | Deeper | The fake league for defenders (I1213 to I1215) | A way to find defenders our tests miss | Better after 1, which shows which positions need it |

## The CEO's eye, 2024
Daniels about 8th (the board says 5th) and Hurts about 14th (the board says 14th). Kept as a check on 1, never as something to fit to.

## Where it stands (2026-12-25)
- **Step 1, started on the CEO's yes:** quarterbacks and pass catchers done ([`TEAM_PART_RULES.md`](TEAM_PART_RULES.md)). Left: receivers who change teams (I1250), linemen and defenders (I1249).
- **Step 2:** the CEO's split of a 5-yard run is H368: line 45, back 30, call 15, quarterback's threat 10; with a mobile quarterback about 35, 25 to 30, 15, 20 to 25. It waits for their confidence.
- **Later the same day** ([`CREDIT_DEEPER_RULES.md`](CREDIT_DEEPER_RULES.md)): step 1 done for defenders and linemen; step 2's split measured (H368 unclear, sizes close to the CEO's). H369 run 2026-12-26: unclear, leaning toward moving the chains first. Left: I1251, I1252. Step 4 has its own plan: [`../truth-data/PLAN.md`](../truth-data/PLAN.md). WAR unchanged.

## Deepen or broaden? (2026-12-26, offered to the CEO, not started)
The CEO: "Should we broaden or deepen our experimentation for voe and war?" **Deepen.** More stats on the same free data keep failing (F1013, F1132, F1133, F1135, F1138). The one broadening worth it is tracking data, because it shows blocks.

| # | Work | Why | Needs |
|---|---|---|---|
| 1 | **Corrected VOE:** runs only for run defense, and the snap count fix (F1134); compared with the old table before any switch | The published table is known to be wrong | The CEO's go to start |
| 2 | **I1251 and I1252** | The two leads left from the team's-part work | Nothing |
| 3 | **Show the team's part beside each value** on the board: quarterbacks about 40% (F1142), receivers' points a target about 90% (F1143), front defenders' own numbers about none (F1144) | A reader now can't tell a player's value from his team's. A label, not a change to the value: taking it out hasn't been shown to forecast better (I1250) | 1 first |
| 4 | **Stuffed runs from tracking** (H370, H371), then line credit (I1253, I1254) | The line is WAR's weakest position: 73% of the spread is between teams (F745) | The 2020 file |

**One scoreboard for all of it:** does the rating say what a unit loses when the man is out, fake dates taken off (F743: slope 0.21 to 0.54 where 1 is right)?

**Retro 16 is due** by the charter's rule: four batches have run since retro 15 (N20, N28, N29, D14). Offered small: score the predictions, sort the backlog, dream on VOE and WAR, draft the shorter charter (W73).
