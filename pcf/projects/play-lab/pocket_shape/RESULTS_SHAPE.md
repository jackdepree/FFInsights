# Version 1.3, the shape of the pocket: the picture gate failed twice

**Date:** 2026-12-30 · **Rules:** [`RULES_SHAPE.md`](RULES_SHAPE.md) · **Code:** `sim5.py` (from 1.2's `sim3.py`), `shape.py`, `gate.py`, `why_failed.py` · An exploration: no package code.

> **Correction (2026-12-30).** Until version 1.6 a rusher with no blocker could never sack (about one play in five has one). **Every pocket sack rate and sack time below from before 1.6 is too low or was measured with that bug**, as were the fitted settings. The numbers are left as they were written. The picture-gate lines barely move with the fix.

## In short
- **The gate failed twice, so this stops.** No page of plays, no re-tune, no sack yards opened.
- **Run 1 got close: 3 of 4.** Blocked edges rode deep (6.8 yd at 2.5 s), finished near the quarterback (2.7 yd) and half got behind him. They were still squeezed inside: 2.2 yd wide, needing 3.3.
- **My one fix broke it.** Sending the outside rusher up the field at his own width, **85% of them are never touched**: the tackle cannot get there, and they run 12 yards deep.
- **What is missing is the tackle's first steps.** I changed what a blocker does once he has his man, not how he gets to him. He still waits at a set spot on the straight line to the quarterback. Real tackles kick back and out to meet the rusher.

## The picture at 2.5 s, four rushers, throw held back
| | 1.2, strategy chat's check | Run 1 | Run 2 | Must be |
|---|---|---|---|---|
| Depth behind the line | 2.0 to 2.5 | 6.8 | 12.5 | 4.5 to 8.5 |
| Width from the center | 2.2 to 2.4 | **2.2** | **1.5** | 3.3 to 6.0 |
| Distance from the quarterback | 6.0 to 6.5 | 2.7 | **5.7** | 2.5 to 5.5 |
| Level with or behind him by 4 s | under 10% | 51% | **86%** | 25 to 60% |

## Change by change (run 1, [`gate_run1.txt`](gate_run1.txt))
| Added | Depth 2.5 s | Width | From QB | Behind | Inside man beaten by 4 s |
|---|---|---|---|---|---|
| Nothing (not exactly 1.2: defaults for most knobs) | 3.0 | 2.0 | 5.5 | 12% | 30% |
| Rusher picks a path | 3.9 | 3.3 | 5.2 | 11% | 30% |
| Tackle rides him | 5.8 | 2.5 | 3.4 | 39% | 30% |
| Winning by movement, no die | 6.8 | 2.3 | 2.7 | 39% | 19% |
| Comes again after a miss | 6.8 | 2.3 | 2.7 | 39% | 19% |
| Quarterback moves | 6.8 | 2.2 | 2.7 | 51% | 23% |

"Comes again" shows nothing on these lines. (Corrected 2026-12-30: an earlier version said nobody misses in the gate. With sacks off, every free man who reaches him counts as a miss, so the rule was running; these lines did not move.)

## After run 2 ([`why_failed.txt`](why_failed.txt), one setting)
| Edge rusher's path | A blocker gets hold of him by 2.5 s | Speed at 1.5 s |
|---|---|---|
| Outside | 15% | 9.8 yd/s |
| Through | 100% | 3.5 |
| Inside | 99% | 2.6 |

## The bets
| Idea | Claim | Odds | What happened |
|---|---|---|---|
| I1818 | Passes on the first run | 30% | Failed: 3 of 4 |
| I1819 | Passes within two tries | 65% | **Failed** |
| I1820 | Riding moves depth most | 70% | Held (+1.9 yd in run 1) |
| I1821 | Without the die, inside men still win in 10%+ of plays | 30% | Held: 19 to 23% |
| I1822 | A re-tune still fits | 45% | Not tested |
| (fix) | Run 2 passes all four | 65% | Failed: 0 of 4 |

## The case against
- **Stopping on a gate I set.** The width line (3.3 yd) is my reading of the CEO's words. Run 1 might have looked right to them: that is the judge this gate only stands in for.
- **The gate settings are crude.** Only three of 1.2's knobs carry over; the contact speed (3.5 yd/s), corner and path mix are my numbers and were never searched.
- **Run 2's failure is partly mine.** A fix that only widens the rusher was bound to outrun a blocker whose approach I had not touched.

## What a next version needs (not started; new rules first)
1. **A pass set:** from the snap the tackle moves back and out to stay between his man and the quarterback, at kick-slide speed, before any contact.
2. **A corner that costs something:** a rusher at near top speed cannot turn tightly, so he should slow to turn or be carried past. Run 2's men reach 12 yards deep.
3. **The CEO's path mix and recovery time,** still being asked.

## Version 1.3b (2026-12-30): a new set of rules ([`RULES_SHAPE2.md`](RULES_SHAPE2.md)), a fail, and a page anyway
Gate run 1 **fails, 3 of 5** ([`gate2_run1.txt`](gate2_run1.txt)). No second run was used. The 1.3 runs above stand.

| Line | Run 1 | Must be | |
|---|---|---|---|
| Blocked edge depth at 2.5 s | 6.5 yd | 4.5 to 8.5 | pass |
| Width from the center at 2.5 s | 3.9 yd | 3.3 to 6.0 | pass |
| Distance from the quarterback at 2.5 s | 4.1 yd | 2.5 to 5.5 | pass |
| Level with or behind him by 4 s | 68% | 25 to 60% | **fail** |
| Outside men pass him, middle | 3.50 yd behind | 1.5 to 3.5 | **fail** |

- **The pass set did its job:** a blocker gets hold of 100% of outside men by 2.5 s (0% with only path, ride and move).
- **Missed rushers** (sacks on, [`misses_run1.txt`](misses_run1.txt)): 17% reach him again; middle 0.77 s after the miss. Not tuned to.
- **A 6-play page was made despite the fail** ([`viewer_shape.html`](viewer_shape.html), rules in [`PAGE_SHAPE.md`](PAGE_SHAPE.md)), **on the strategy chat's word, not the CEO's.** The page doesn't say the gate failed.
- **Seen on the page, not measured by the gate:** in 2 of the 6 plays the pocket drifts late. In play 5 the quarterback ends about 15 yd sideways and 22 yd back with blockers and rushers carried along; in play 1 about 12 yd back after 6 s. The gate looks at 2.5 s and 4 s and cannot see it. The page zooms out so it is visible. Not fixed, and no count of how often it happens.

**Waiting for the CEO's eye, untested:** a hitch step only for a rusher ridden past (closer to their answer than run 1, which steps up for any wide rusher near his depth); a held man turning 1 yd behind the quarterback instead of 2.5.

**The case against showing it:** three of five passing lines were measured with the throw held and at one moment each; a page can look right for two seconds and wrong after, as plays 1 and 5 may.

## Version 1.3c (2026-12-30): the middle no longer caves ([`RULES_SHAPE3.md`](RULES_SHAPE3.md))
Made for a new fault (every blocked man rode at 3.5 yd/s) and a departure from the CEO's answer (the hitch step). **Not** a second try at 1.3b, whose fail stands. One run, no fix ([`gate3_run1.txt`](gate3_run1.txt)): **fails, 6 of 7.**

| Line | 1.3c | Must be | | 1.3b |
|---|---|---|---|---|
| Blocked edge depth at 2.5 s | 6.1 yd | 4.5 to 8.5 | pass | 6.5 |
| Width from the center at 2.5 s | 3.9 yd | 3.3 to 6.0 | pass | 3.9 |
| Distance from the quarterback at 2.5 s | 4.9 yd | 2.5 to 5.5 | pass | 4.1 |
| Level with or behind him by 4 s | 58% | 25 to 60% | pass | 68% |
| Outside men pass him, middle | **4.2 yd behind** | 1.5 to 3.5 | **fail** | 3.5 |
| Blocked interior depth at 2.5 s | 2.8 yd | 2.0 to 4.5 | pass | |
| Quarterback within 3 yd of his spot at 4 s | 95% | 90% or more | pass | |

"Passes behind" got worse, with the held man's turn untouched: the quarterback now mostly steps up and holds, so the same ride ends farther behind him.

**The page** ([`viewer_shape3.html`](viewer_shape3.html), seed 7241, plays cut at 4.5 s). Every man's depth: [`depths_1.3c.txt`](depths_1.3c.txt). What looks wrong on reading them:
- **A rusher nobody blocked barely moves** (plays 1 and 4, RDT): 2.4 yd deep at 2.5 s, 3.9 at 4.5 s, about 4 yd short of the quarterback. He is not held; he steers into the center's and right guard's bodies and cannot get round. Traced; it happens with 1.3c's switches off too, so it is an older movement fault. The caption says "Nobody blocked RDT", which makes it easy to see. Not fixed.
- **Outside men go deep:** the left end is 9 to 11.5 yd deep at 3.5 s with the quarterback at 7 to 8.
- **Interior men keep coming:** 1.5 to 3.0 yd at 2.5 s, then 3.5 to 6.3 at 3.5 s; in plays 2 and 5 one is about 1.5 to 2 yd from the quarterback by then.
- **No sack in any of the six,** and all six quarterbacks end a step up (7.0 to 7.4 deep), two of them about 2 yd to a side.

The interior number is `PUSH_EVEN = 1.4` in [`shape3.py`](shape3.py), ready to change when the CEO says how deep.

**A trap found:** "throw held back to N seconds" does not stop a pressured play at N. Earlier pages ran to 8 s, as they said; this page cuts at 4.5 itself.

**The case against:** the interior number is arithmetic with no evidence behind it, and it was judged by a range written the same day by the people who chose it.

## Version 1.3d (2026-12-30): the CEO's three fixes, plus the jam ([`RULES_SHAPE4.md`](RULES_SHAPE4.md))
One gate run, no fix ([`gate4_run1.txt`](gate4_run1.txt)): **fails, 6 of 7.** Outside men pass 4.25 yd behind (1.5 to 3.5); the other six pass.

**Leaving the pocket is far too common: 58% of held-throw plays by 4 s.** The CEO gave 15 to 25% of dropbacks. The two are not the same count (ours holds every throw to 4.5 s), but the gap is large. My bet was 20%. Not tuned.

**The page** ([`viewer_shape4.html`](viewer_shape4.html), seed 8353; depths in [`depths_1.3d.txt`](depths_1.3d.txt)). What looks wrong:
- **The crowding step has no limit** (my rule): each step restarts from where he now is, so he can drift 5 yd sideways without "leaving" (play 1).
- **Blockers chase beaten or free rushers far downfield:** in plays 1 and 2 linemen end 9 to 11 yd deep.
- **The turn rule barely shows:** the end breaks free at 2.25 yd behind, but momentum still carries him 3 to 4 yd past. The caption says he beat the tackle while he runs away from the play.
- **No sack in any of six,** even with a free man 0.7 yd from the quarterback (play 1): a reach is only a chance.

**The jam fix works** on the two plays that had it (seed 7241, plays 1 and 4): the unblocked man now gets round, though in one he then runs past. None of the six new plays has a jam.

**The case against:** four rules changed at once, so no page verdict can say which one helped.

## Version 1.3e (2026-12-30): move earlier, leave less, pass shallower, cut at 3.5 s ([`RULES_SHAPE5.md`](RULES_SHAPE5.md))
One gate run, no fix ([`gate5_run1.txt`](gate5_run1.txt)): **fails, 6 of 7**, on the same line. Outside men pass 4.06 yd from him (1.5 to 3.5); 1.3d was 4.25.

| | 1.3d | 1.3e |
|---|---|---|
| Leaves the pocket by 4 s | 58% | 54% |
| Within 3 yd of his spot at 4 s, if he stayed | | 97% |
| Matches the CEO's stay or leave (six 1.3d plays, same luck, [`check_ceo.txt`](check_ceo.txt)) | 2 of 6 | 3 of 6 |

- **He still leaves far too often** (54%; the CEO's figure was 15 to 25% of dropbacks, not the same count). The new test, "no spot has space", is met about as easily as the old one.
- **The check:** he now takes the CEO's side in plays 1, 2 and 3. He still leaves in two of the three plays where they said stay (4 and 6).
- **The shallower edge barely moved the gate line.** That line is the closest straight-line distance while behind him, so it includes how wide the man is. By depth alone, at 3.5 s on the page the outside men are mostly about 1 to 3 yd behind him.

**The page** ([`viewer_shape5.html`](viewer_shape5.html), seed 9461; depths in [`depths_1.3e.txt`](depths_1.3e.txt)). What looks wrong:
- **Inside men who win the snap run 10 yd deep** (plays 4 and 6) before turning back, and a lineman follows them.
- **In plays with no one free and no one close he does not move at all** (plays 1, 3, 5: x stays 0.0).
- **No sack and no pressure close to him by 3.5 s** in any of six: the nearest man ends 2.8 to 4.5 yd away.

**The crash** (`record=False`): one per-play array (`push_in`) was not cut down. Fixed; a test checks both ways give identical results. Plays a second, one core, 1,500 plays: held to 8 s 439 (recording, the only way that ran) to 483 without a record; throws from 1.5 to 4.5 s, 677 to **1,211**.

**The case against:** five switches changed at once, so no verdict can say which helped, and 6 of 6 believable on 1.3d leaves little room to show a gain.

## Version 1.3f (2026-12-30): what the edge rusher does once he is past him ([`RULES_SHAPE6.md`](RULES_SHAPE6.md))
The CEO answered after the 1.3e gate had run, so 1.3e stands as recorded. The rule is **supplied by the CEO, not measured in our data**: with the quarterback in the pocket the rusher plants and chases from behind; if the quarterback rolls his way he gets outside and forces him back in. The third case (up the middle past the line) is **not built**.

One gate run, no fix ([`gate6_run1.txt`](gate6_run1.txt)): **fails, 6 of 7**; "passes behind" 4.08 (1.3e 4.06). Leaves by 4 s: 50% (1.3e 54%).

**The page ([`viewer_shape6.html`](viewer_shape6.html)) is almost the same as 1.3e's.** Same seed, and no man differs by more than 0.3 yd: the rusher gets past at about 2.5 to 3 s, the plant takes about a second, and the page stops at 3.5 s. Held to 5 s the rule does change some of those six plays (an edge man ends nearer him in plays 2 and 6). **So one review covers both pages**, and this one cannot judge the new rule. Depths: [`depths_1.3f.txt`](depths_1.3f.txt).

**Also not changed:** ours ride about 9 to 10 yd behind the line; the CEO put the invited depth at 7 to 9.

## Version 1.4 (2026-12-30): the snap winner costs speed, and an inside counter
The strategy chat's call, under the CEO's standing instruction; **the CEO has not answered the football question.** Rules, odds and seed first ([`RULES_SHAPE7.md`](RULES_SHAPE7.md)), two switches (`cost`, `counter`; 1.3f reproduces with both off).

**In short:** the speed cost works and the counter does not. Plays 4 and 6 now end in sacks (2.45 and 2.50 s; both no-sack before). Sacks rose from 1.8% to 4.9% against a real 6.3%. The counter is left switched off, and the page was remade without it.

**Sacks** (`sacks.py`, [`sacks_1.4.txt`](sacks_1.4.txt)): four rushers, real 2023-2024 throw times, the gate's ten settings, 10,000 plays each. The settings were fitted to older rules.

| | Sack rate | across settings | Sack time 10th, middle, 90th | Snap-winner plays sacked | other plays sacked |
|---|---|---|---|---|---|
| Real | 6.3% | | 2.4, 3.2, 4.7 s (2024 Commanders) | | |
| 1.3f | 1.8% | 1.0 to 2.9 | 1.65, 4.80, 5.71 s | 4.3% | 1.3% |
| 1.4 | 4.9% | 3.0 to 9.0 | 2.30, 2.45, 5.20 s | 22.1% | 1.2% |
| 1.4, no cost | 1.8% | 1.0 to 3.0 | 1.65, 4.80, 5.78 s | 4.3% | 1.3% |
| 1.4, no counter | 4.9% | 3.0 to 8.9 | 2.30, 2.45, 5.10 s | 22.1% | 1.1% |

Not too high, so nothing to tune down. **But the times bunch:** half of all sacks fall by 2.45 s and the 10th percentile is 2.30 s, because snap winners all arrive at about the same moment. Real sacks spread out more. A snap winner appears in 18% of plays.

[`sacks_1.4_wrong_settings.txt`](sacks_1.4_wrong_settings.txt) is a first run that used every saved knob, not the four the rules named. It was stopped and its one line is not a result.

**Gate, one run: 6 of 7** ([`gate7_run1.txt`](gate7_run1.txt)).

| Line | 1.4 | without cost | without counter | must be |
|---|---|---|---|---|
| depth at 2.5 s | 6.12 | 6.12 | 6.12 | 4.5 to 8.5 |
| width | 3.87 | 3.82 | 3.87 | 3.3 to 6.0 |
| distance to QB | 4.88 | 4.83 | 4.88 | 2.5 to 5.5 |
| share behind | 0.58 | 0.58 | 0.58 | 0.25 to 0.60 |
| passes behind | **4.14 fail** | 4.08 fail | 4.14 fail | 1.5 to 3.5 |
| interior depth | 2.81 | 2.81 | 2.81 | 2.0 to 4.5 |
| QB home | 1.00 | 0.97 | 1.00 | 0.90 to 1.0 |

Beside the failed line, as asked: depth alone behind the quarterback is 2.28 yd. The line is unchanged. The switch-off columns are measurements, not gate runs ([`switches_1.4.txt`](switches_1.4.txt)). The quarterback left the pocket by 4 s in 57% of plays, 50% without the cost.

**The six reviewed plays, same luck** ([`replay_1.4.txt`](replay_1.4.txt)): plays 1, 2 and 3 are identical in all four variants. Play 4: the left tackle's snap winner goes from 1.4 yd to a sack at 2.45 s. Play 6: from 1.6 yd to a sack at 2.50 s. Both are the cost alone. Play 5 changes a little, no sack. **The counter fired in none, including play 1.**

**Why the counter hardly fires.** It waits for the blocker to be 0.5 yd or more wider than the end, and our tackles stay inside him. In 2,000 plays held to 3.5 s: that held in 1.1%, with a clear lane in 0.1%. It fired in 2 of the 40,000 plays drawn for the page. Held longer it appears (about 0.8% in the sack run, 11 to 18% if the ball is held 8 s), mostly after 4 s, when it is too late to matter.

**Where the missing sacks are** (`trace_sacks.py`, [`trace_sacks_1.4.txt`](trace_sacks_1.4.txt); a trace, nothing changed; counter off, 2,000 plays per setting, 5.1% sacks). The real column is rough: the 2024 Commanders' sack times spread over the league's 6.3%.

| Sacks as a share of all dropbacks | before 2.4 s | 2.4 to 3.2 s | 3.2 to 4.7 s | after 4.7 s |
|---|---|---|---|---|
| Real, about | 0.6% | 2.5% | 2.5% | 0.6% |
| 1.4 | 1.6% | 2.6% | **0.1%** | 0.7% |

**The late, ordinary sacks are missing.** The ball is still held at 3.2 s in 21.5% of plays and at 4.7 s in 6%, but almost none of those in between end in a sack: a rusher who has not won early does not get home. Snap winners give 4.2 of the 5.1 points, other edge rushers 0.8, other inside rushers about none.

A play has 0.20 snap winners on average. **21.5% of them get the sack.** The rest: the ball goes before 2.4 s and they never reach him (50.6%), they reach him and the tackle attempt fails (14.6%), the ball is held longer and they still don't reach him (4.9%, closest about 1.0 yd), or another man gets the sack (1.5%).

**The page** ([`viewer_shape7.html`](viewer_shape7.html), seed 1404, cut at 3.5 s, counter off): play 2 is the snap winner, the other five have an edge rusher going outside. Two of the six end in a sack. The first version had the counter on and a sixth play picked for it (draw 10,221); without the counter that pick has no reason, so draw 8 takes its place. Plays 1 to 5 are identical in both. Checked at phone width: no overflow, no console errors.

**The counter, set aside.** No rule about where the men stand can separate the CEO's two plays. The strategy chat checked both ends on the 1.3e page (the 1.3f plays the CEO saw differ from it by 0.3 yd at most): close to mirror images from 1.0 to 3.4 s, each end about 4.5 to 5 yd wide with his tackle 0.5 to 0.8 yd inside him and slightly deeper. So a tackle's position is no better than the gap. The CEO saw something positions don't show, or judged the two sides differently. **Don't hunt for a threshold.** The strategy chat is asking the CEO how often an end tries it; with a number it would become a choice made at that rate, with a chance to fail.

**Predictions:** all seven gate lines (8%) no. Snap-winner plays sack more than 1.3f (85%) yes, +17.8 points against a middle of +15. Sack rate 4.3 to 8.3% (30%) yes, at 4.9. Replay within 1.2 yd in plays 4 and 6 (60%) yes. The CEO calls 4 or more believable (45%) yes: plays 1, 2, 3 and 6 ([`REVIEW_1.4.md`](REVIEW_1.4.md)).

**Found by the CEO's review: a rusher nobody blocks can never sack**, in every version so far. The sack figures above are all too low by an unmeasured amount. Not fixed; see [`REVIEW_1.4.md`](REVIEW_1.4.md).

## Version 1.5 (2026-12-30): the gap test for a new counter, stopped before any rules
The strategy chat's proposal: let the end cross the tackle's face when the space between his blocker and the next blocker inside is wide enough. Its condition: the space must be open on play 1's left and closed on play 2's right, from the CEO's words on the 1.3f plays. Numbers in [`gaps_1.5.txt`](gaps_1.5.txt) (`gaps.py`).

| Gap inside the end's blocker, yd (body edge to body edge) | 1.0 s | 1.5 s | 2.0 s |
|---|---|---|---|
| Play 1, left end (CEO: room to cut inside) | 2.60 | 2.97 | 3.43 |
| Play 2, right end (CEO: "basically no chance") | 2.60 | 3.18 | 3.63 |

**It cannot tell them apart, so it stops here.** No rules, odds or code for 1.5, and no other measure was tried. The gap is open for most held ends (over 1.5 yd in 55 to 58% of 1,000 plays), because a tackle rides deep while the guard stays at his set depth.

## Version 1.6 (2026-12-30): a rusher nobody blocks can sack
Asked for by the CEO ("Fix it") after their 1.4 review, and by the strategy chat (which calls it 1.5; that number went to the stopped gap test). Rules and odds first ([`RULES_SHAPE8.md`](RULES_SHAPE8.md)), switch `loose`; with it off, 1.4 reproduces. The inside counter is off.

**In short:** the bug is fixed, sacks now come out too high (8.7% against 6.3%), and no searched setting fits under the fixed rules. The late sacks are still missing.

**The rule:** an unblocked rusher is free from the snap: same sack distance and tackle chance. A blocker who lets a man go already marks him free, so that case needed nothing (checked: no unheld, unfree rusher near the quarterback in 2,000 plays).

**Sacks** (`sacks8.py`, [`sacks_1.6.txt`](sacks_1.6.txt)): same luck, same settings, real 2023-2024 throw times, 10,000 plays at each of ten.

| | Sack rate | across settings | Sack time 10th, middle, 90th | With an unblocked man | without | before 2.4 s | 2.4-3.2 | 3.2-4.7 | later |
|---|---|---|---|---|---|---|---|---|---|
| Real, about | 6.3% | | 2.4, 3.2, 4.7 s | | | 0.6 | 2.5 | 2.5 | 0.6 |
| 1.4 | 4.9% | 3.0 to 8.9 | 2.30, 2.45, 5.10 | 3.8% sacked | 5.2% | 1.4 | 2.6 | 0.1 | 0.8 |
| 1.6 | 8.7% | 4.8 to 13.4 | 2.20, 2.45, 2.95 | 21.0% sacked | 5.2% | 2.8 | 5.0 | 0.1 | 0.8 |

The last four columns are shares of all dropbacks. 21.1% of plays have an unblocked man, and all the new sacks come from them, early. **Timing got worse**, and 3.2 to 4.7 s is still 0.1%.

**Gate, once: 6 of 7**, the same line failing ([`gate8_run1.txt`](gate8_run1.txt): passes behind 4.12 yd; depth alone 2.26). The other lines move by 0.01 at most.

**Refit** ([`RULES_REFIT.md`](RULES_REFIT.md), `refit.py`, [`refit_1.6.txt`](refit_1.6.txt)). On the fit's clock 1.6 gives 9.2% sacks, outside 6.1 to 8.9 ([`fitrange_1.6.txt`](fitrange_1.6.txt); 1.4 gave 5.1, 1 of 10 inside). **None of the 400 settings fits all seven, so none were changed.** Within 2.6 bars, per number: pressure 98, sack 176, under 2 s 400, 2.0-2.5 s 400, 2.5-3.0 s 135, **3.0-4.0 s 9**, 4 s and more 51. The nearest setting gets pressure (27.8 vs 29.0) and sacks (7.4 vs 7.5) but **pressure from 2.5 to 4 s is about half of real** (9.4 vs 19.3, 15.1 vs 27.9). It is the same hole as the missing late sacks: a rusher who has not won early does not get there. A refit cannot close it; it needs a rule, and that is the next question, not decided here.

**The replay** ([`replay_1.6.txt`](replay_1.6.txt)): 1.4's play 5 still has no sack by 3.5 s. The left tackle now tries at 2.2 s, misses (each try works 57% of the time), and an existing rule makes him get 2 yd away before trying again, so he stays on the quarterback.

**The CEO's marks on 1.4's plays 4 and 6** (`look46.py`, [`look46_1.6.txt`](look46_1.6.txt); nothing changed). Edge rushers "too deep": at most 2.6 and 2.8 yd behind the quarterback in play 4, unchanged by the fix; 2.3 and 2.1 in play 6, then 2.8 and 0.6. "Inside push too little" (play 4): by 3.5 s the three inside blockers are 4.3 to 4.8 yd behind the line with the quarterback at 7.3, unchanged by the fix.

**Page** ([`viewer_shape8.html`](viewer_shape8.html), seed 1606, cut at 3.5 s): play 6 has the unblocked rusher, play 4 the snap winner. None of the six ends in a sack. In play 6 the unblocked man ends beside the quarterback without one. Checked at phone width.

**Earlier conclusions that could change.** Every pocket sack rate from 1.2 to 1.4, and the settings' fit, which was made with the bug in. 1.4's "not too high" (4.9%) no longer holds. **The blitz path most:** its free linebacker is an unblocked rusher ([`../blitz/RESULTS_BLITZ.md`](../blitz/RESULTS_BLITZ.md)); not re-run. Versions 1 and 1.1 have no unblocked rushers, so not the bug. Nothing outside `play-lab/` imports these simulators (the strategy chat's check).

**Predictions:** sacks above 8.3% (80%) yes, 8.7 against a middle of 11. All seven gate lines (8%) no. Play 5's tackle sacks in the replay (65%) no. A setting fits under 1.6 (35%) no, 0. The CEO's verdicts (55%) wait on the page.

## Version 1.7 (2026-12-30): a held edge rusher turns in at the quarterback's depth
Asked for by the strategy chat after it held the 1.6 page: edge rushers ran straight past the quarterback. Trace first, then rules and odds ([`RULES_SHAPE9.md`](RULES_SHAPE9.md)), switch `bend`. **The CEO has not said how ends do this.** Nothing was tuned or refit.

**In short:** edge rushers no longer finish deep behind the quarterback, but **there are no more late sacks than before**, and the gate is 6 of 7.

**The trace of 1.6** ([`trace_edges_1.6.txt`](trace_edges_1.6.txt), 2,000 plays held to 5 s). 43% of held edge rushers passed the quarterback's depth still blocked. Every edge "win" at 2.5 s or later came from the carry (freed 1.5 yd behind him), was already past him, and 5% got back. It was never the whole late-sack gap: no inside rusher wins between 2 and 4 s.

**The rule:** a held man on the outside path turns for him 1 yd in front of his depth. It also moves the corner point he aims at before that, to the quarterback's depth: the same path as a man nobody holds. My first test assumed nothing changed before the turn; that was wrong. A code bug (a variable reusing the switch list's name) first left the switch doing nothing; fixed before any number below.

**The trace of 1.7** ([`trace_edges_1.7.txt`](trace_edges_1.7.txt)). Edge rushers sit level with him: at 3.5 s the middle man is 0.4 yd in front (1.6: 1.0 past), 2.0 yd to the side, still held (97% of those past his depth). **The tackle now simply holds them:** 95% of blocked edge rushers never win (1.6: 60%). The 174 late wins left (1.6: 1,282) reach him 74% of the time.

**Sacks** (`sacks9.py`, [`sacks_1.7.txt`](sacks_1.7.txt); same luck, real throw times, % of dropbacks).

| | Total | before 2.4 s | 2.4-3.2 | 3.2-4.7 | later | With an unblocked man | without | Pressure |
|---|---|---|---|---|---|---|---|---|
| Real, about | 6.3 | 0.6 | 2.5 | 2.5 | 0.6 | | | 29 |
| 1.6 | 8.7 | 2.8 | 5.0 | 0.1 | 0.8 | 21.0% sacked | 5.2% | 27.8 |
| 1.7 | 8.8 | 2.7 | 5.1 | 0.8 | 0.1 | 21.3% sacked | 5.2% | 31.2 |

After 3.2 s it is 0.9% in both: the late ones only come sooner. Still too many early, too few late.

**Unblocked men:** in 21.1% of plays, not changed. **Nothing we hold shows the real rate:** participation and FTN charting count rushers, blitzers and pressure, not who was left unblocked.

**Gate, once: 6 of 7** ([`gate9_run1.txt`](gate9_run1.txt)). Edge width at 2.5 s fails: 3.26 yd against a floor of 3.3. Passes behind is now 1.91 (it failed in 1.6 at 4.12).

**Blitz re-check** (`../blitz/why.py --loose`): with the unblocked linebacker counted free he takes 2.90 s, not 4.60, and 2.55 with the lane rule, not 3.05. Still misses the 2.5 s line. F1862, F1863 and I1817 are corrected.

**Page** ([`viewer_shape9.html`](viewer_shape9.html), seed 1707, cut at 4.5 s; play 6 is a sack, picked for it). Edge rushers end between 0.4 yd in front of and 1.3 yd behind the quarterback, except those still well in front (1.6's page: up to 3.1 behind). Mostly they stand 2 to 4 yd to his side, held. In play 1 a rusher reaches him and misses. Quarterbacks leave the pocket in all six. Checked at phone width, no console errors.

**Predictions:** over 25% of late edge wins reach him (35%) yes, 74%, **but on 174 wins instead of 1,282**, so it is much less than it sounds. Sacks 3.2-4.7 s of 1.0% or more (20%) no, 0.8. Total above 8.7% (35%) yes, barely, 8.8 and inside the spread of settings. All seven gate lines (30%) no. Linebacker still 2.5 s or more (90%) yes, 2.55. The CEO's verdicts (55%) wait on the page.

**What is missing:** a way for a blocked rusher to win late. It needs a football answer, not a number.

## Version 1.8 (2026-12-30): a rusher who misses tries again
Asked for by the strategy chat after it held the 1.7 page: a rusher who missed once stood on the quarterback. The CEO had flagged the same look on 1.4's play 5. Trace, then rules and odds ([`RULES_SHAPE10.md`](RULES_SHAPE10.md)), switch `retry`. Blocked rushers are not touched.

**In short:** he now tries again, and it works as meant, but sacks go up to 9.7% (real 6.3%), no searched setting fits, and the gate is 6 of 7.

**The rule:** after a miss he recovers for 0.55 s (the CEO's number for a slight whiff; using it for every miss is my judgment), then may try again if in reach, with no need to get 2 yd away. There are five dice per man, so five tries at most.

**The trace** (1,800 plays held to 5 s; [`trace_miss_1.7.txt`](trace_miss_1.7.txt), [`trace_miss_1.8.txt`](trace_miss_1.8.txt)). In 1.7, 33% of men who missed then stayed within 0.9 yd for 0.5 s or more (3.7% of plays), mostly from 2.4 to 3.2 s, and only 2% of those plays ended in a sack. In 1.8, 45% do. The count of such men is unchanged (the recovery alone lasts 0.55 s); their longest stretch at the top tenth falls from 1.8 to 1.1 s.

**Sacks** (`sacks10.py`, [`sacks_1.8.txt`](sacks_1.8.txt); same luck, real throw times, % of dropbacks, middle of ten settings).

| | Total | before 2.4 s | 2.4-3.2 | 3.2-4.7 | later | by an unblocked man | a snap winner | another | Pressure |
|---|---|---|---|---|---|---|---|---|---|
| Real, about | 6.3 | 0.6 | 2.5 | 2.5 | 0.6 | | | | 29 |
| 1.7 | 8.8 | 2.7 | 5.1 | 0.8 | 0.1 | 3.8 | 3.9 | 0.9 | 31.2 |
| 1.8 | 9.7 | 2.7 | 5.8 | 1.1 | 0.1 | 4.4 | 4.3 | 0.9 | 31.2 |

(The who columns are each their own middle, so they need not add to the total.) The extra sacks are all unblocked and snap-winning rushers, mostly from 2.4 to 3.2 s. **A blocked man who wins nothing early still almost never gets a sack:** 0.9%.

**Refit** ([`RULES_REFIT2.md`](RULES_REFIT2.md), `refit10.py`, [`refit_1.8.txt`](refit_1.8.txt)). **None of the 400 settings fits, so none were changed.** Dropping any one of the ten numbers still leaves none. The number that stops it is **pressure at 4 s and later: 1 setting of 400 is within the bar** (1.6 had 51; which of 1.7 or 1.8 lost it was not checked), and only dropping it *together with* total pressure or the sack rate lets one or two settings pass. The nearest setting gets sacks (7.6 vs 7.5) and sack times (2.35, 3.05, 5.28 s) but pressure 23.2 vs 29, 2.5-3 s 7.4 vs 19.3, 3-4 s 16.9 vs 27.9, 4 s and later 47.9 vs 62.1. That is the missing late win by a blocked man, which waits for the CEO's answer. No setting should be used to hide it.

**Gate, once: 6 of 7** ([`gate10_run1.txt`](gate10_run1.txt)): edge width 3.26 yd against a floor of 3.3, as in 1.7. Not tuned for.

**Page** ([`viewer_shape10.html`](viewer_shape10.html), seed 1808, each play its own throw time: 3.4, 3.4, 2.5, 2.0, 4.73, 5.0 s). Play 6: an unblocked tackle misses, tries again and sacks at 2.8 s. Play 5 is a sack picked for it. Quarterbacks leave the pocket in five of six. Checked at phone width, no console errors. My picker first chose a "second try" that happened after its play's throw; fixed to the written rule and redrawn before anyone saw it.

**Predictions:** sacks above 9.5% (55%) yes, 9.7. 3.2-4.7 s at 1.5% or more (10%) no, 1.1. All seven gate lines (15%) no. A setting fits (5%) no. The CEO's verdicts (55%) wait on the page.

**The CEO's review** ([`REVIEW_1.8.md`](REVIEW_1.8.md)): 5 of 6 believable (55% predicted for 4 or more: yes), play 2 unsure. Play 1: edge depth and inside push right. Play 3: inside push too little. Play 2: the unblocked left tackle "probably should be credited with a sack"; traced, a lost 57% die with nothing on screen to show why. The 1.6 and 1.7 pages were held and not graded.

## Pocket 1.0: the search found no setting that fits (2026-12-30)

[`RULES_SHAPE11.md`](RULES_SHAPE11.md), [`search11.py`](search11.py), [`search11.txt`](search11.txt), [`blocker11.txt`](blocker11.txt). Three new switches (late wins as a die, a searched first-try chance for unblocked men, a visible miss), then 1,000 combinations in 14 minutes on four processes.

**Result: 0 of 1,000 are within 2.6 error bars on all ten numbers.** The closest misses its worst number by 3.04 bars (1.8's 400 settings: 3.8). So nothing is frozen: there is no pocket 1.0, no gate run, no held-out run and no page.

**What blocks it: pressure turns into sacks about twice as often as it should.**
| | Sacks per pressure |
|---|---|
| Real, four rushers, no screens | 26% (7.5 of 29.0) |
| Lab, the 137 combinations that get pressure and both 2.5-4 s windows right | 53% (middle) |

- Set the middle of the play right (pressure at 2.5-3 and 3-4 s) and sacks come out at 15% against 7.5.
- Set pressure and total sacks right (6 combinations) and pressure at 2.5-3 s falls to 9% against 19.
- No single number is the blocker: dropping pressure, sacks or 2.5-3 s lets only one combination through.

**What is missing:** something a pressured quarterback does besides being sacked: throw it away, throw early, or get out. In the real data, the quarterback runs on 14% of pressured plays that are not sacks. That is a rule, not a setting, so the search cannot supply it.

**The new settings:** the 50 nearest lean to fewer unblocked plays (middle 10% of plays; all 1,000, 18%) and a lower unblocked first try (0.58; all, 0.67). The late die's size hardly matters to the nearest (10th to 90th: 0.01 to 0.21).

**Planted check:** passed, weakly. The search kept the planted setting, and only that one.

**The case against:** the sack-per-pressure figure comes from 2,000-play screens of settings chosen by their results, not from a fitted lab, and a different rule (pressure that starts earlier, say) might also close it. The visible miss was never looked at on a page.

## Version 1.9: the quarterback chooses under pressure; still no setting fits (2026-12-30)

[`RULES_SHAPE12.md`](RULES_SHAPE12.md), [`pressured.txt`](pressured.txt), [`search12.py`](search12.py), [`search12.txt`](search12.txt). 1,000 combinations in 14 minutes.

**Result: 2 combinations pass the 2,000-play screen (within 2.6 bars on all ten), and neither holds at 10,000 plays (within 2.0).** So there is no pocket 1.0 and no page. The closest worst miss on the screen is 2.22 bars (1.0: 3.04; 1.8: 3.8). Planted check: passed (kept 2, the planted one among them).

**Sacks per pressure came down, to the real level in places.**
| | Sacks per pressure |
|---|---|
| Real, four rushers, no screens | 26% |
| 1.0, where both 2.5-4 s windows are right | 53% |
| 1.9, the same | 42% |
| 1.9, the screen's closest combination, at 10,000 plays | 26% |

**What blocks it now: pressure by time to throw, between 2 and 3 seconds.**
| Ball out at | Real pressure | Closest (116) | Next (774) |
|---|---|---|---|
| 2 to 2.5 s | 11.9 | 22.3 | 20.1 |
| 2.5 to 3 s | 19.3 | 12.3 | 9.3 |

Too much pressure on the earlier balls and too little on the later ones. A guess, not tested: the early throw moves pressured balls forward, since the lab's first pressure comes at about 2 s and the ball goes a fraction later.

**The held-out number:** the closest combination gets pressured balls out at 3.28 s (real 3.3).

**The choices, closest combination:** of pressured plays, throws early 37%, steps 18%, bails 33%, holds 11%, and 26% end in a sack. Real quarterbacks scramble or throw it away on 18% of pressured plays. The lab's "bail" is not the same thing (it can end in a sack), but 33% is what the midpoint of the CEO's two lists gives, and an average NFL starter may sit nearer the good end.

**The case against:** two combinations out of 1,000 is too few to say what the lab does; the 26% is one of them, picked after the fact. The choice's odds are the middles of the CEO's ranges plus my judgments for blocked pressure, none of them searched.

## Pocket 1.0, frozen (2026-12-30): 9 settings, none within the bars
Rules: [`RULES_FREEZE.md`](RULES_FREEZE.md), committed before the run. Numbers: [`search13.txt`](search13.txt), [`pocket_1.0.json`](pocket_1.0.json). No new movement rules.

**Nine settings survived the two drops** (10 were wanted), so all nine are kept. Their worst miss runs from 4.1 to 7.9 error bars; the middle version (combination 875) is at 5.75. The screen's best looked like 2.9 bars at 2,000 plays and fell back at 20,000: it had been lucky.

### The misses, in football units (middle version; four rushers unless said)
| What | Lab | Real | What it means for using the lab |
|---|---|---|---|
| Pressure, all dropbacks | 33% | 29% | 4 points too much |
| Pressure when the ball goes under 2 s | 3% | 6% | Quick pressure about half |
| 2 to 2.5 s | **35%** | 12% | **Far too early: don't use it for when pressure arrives** |
| 2.5 to 3 s | 13% | 19% | Too little, the other side of the same miss |
| 3 to 4 s | 24% | 28% | Close |
| 4 s and later | 73% | 62% | Long plays break down too often |
| Sacks | 7.8% | 7.5% | Right |
| Sacks per pressure | 24% | 26% | Right |
| Sack times, 10th / 50th / 90th | 2.20 / 3.15 / 5.20 s | 2.43 / 3.20 / 4.66 s | Middle right; fast sacks a bit early, slow ones late |
| Held out: ball-out time under pressure | 2.86 s (all nine: 2.25 to 3.99) | 3.30 s | The set doesn't agree with itself |
| Held out: five rushers, pressure | 28% | 37% | **A blitz brings less pressure than four men: don't ask it about blitzing** |
| Held out: five rushers, sacks | 6.4% | 9.0% | The same |

A rusher comes completely free on 23% of the middle version's plays (7 to 26% across the set).

**Don't ask pocket 1.0:** when in a play pressure arrives (above all 2 to 3 s); why late wins happen; anything about five or six rushers; how often a man comes free; what a given quarterback does under pressure (the choice odds are the CEO's lists and Claude's judgment, not fitted to plays). **It can be used for:** overall sack rate and sacks per pressure with four rushers, and as moving bodies for the next layer to stand on.

### The gate and the page
[`gate11.py`](gate11.py) on the middle version, run once: **6 of 7**. Rusher width fails at 3.30 against a floor of 3.3, the line 1.8 also failed ([`gate11.txt`](gate11.txt)). The choice is switched off for the gate, which holds the ball for 8 s.

[`viewer_pocket10.html`](viewer_pocket10.html): two sacks, a clean throw, an early throw, a step up and a bail ([`page11.txt`](page11.txt)). Claude's check of each:

| Play | What happens | Claude's read |
|---|---|---|
| 1 | Left end unblocked, thrown at 2.0 s | Fine |
| 2 | Clean, thrown at 2.3 s | Fine |
| 3 | Left end unblocked, within 0.4 yd of the quarterback at 2.5 s, no sack; step up | **Looks like a sack that wasn't counted** |
| 4 | Right tackle man unblocked, sack 2.3 s | Fine |
| 5 | Left end unblocked, quarterback drifts 8 yd right and 4 back, the end on him; ball goes at 5.1 s | **Looks wrong** |
| 6 | Right end unblocked, sack 2.3 s | Fine |

Five of the six plays have a free rusher. The plays were picked by how they end, and most pressured endings in this version start with a free man.

**The case against freezing this:** the set is worse than settings already found. See the two checks below.

### The two checks added after the freeze ([`check13.txt`](check13.txt))
Both written with odds before they ran; neither changed the frozen set.

- **The search can recover a planted setting.** The second plant (quick pressure above 2%) was kept, first of 16. The first one could never have been (Claude's mistake). Odds 75%: held.
- **1.9's own closest settings are much better than the frozen set** (`q` 0.5, `after` 0, 20,000 plays). Eight of its screen's ten best pass both drops, with worst misses of 2.4 to 3.8 bars; the frozen set's best is 4.1 and its middle 5.75. Odds 90%: held.

| | Pressure | Sacks | Per pressure | Quick | 2 to 2.5 s | 2.5 to 3 s | 3 to 4 s | 4 s+ | Worst miss |
|---|---|---|---|---|---|---|---|---|---|
| Real | 29 | 7.5 | 26% | 6 | 12 | 19 | 28 | 62 | |
| Frozen 1.0, middle | 33 | 7.8 | 24% | 3 | 35 | 13 | 24 | 73 | 5.75 |
| 1.9 combination 116 | 31 | 7.9 | 26% | 8 | 23 | 12 | 28 | 71 | 2.68 |
| 1.9 combination 758 | 26 | 6.1 | 23% | 9 | 20 | 10 | 21 | 58 | 2.44 |

**Why they were left out:** Claude gave every combination a new random `q` and `after` instead of also keeping each as it was. So the freeze compared 1,000 new mixes, and the settings already known to be close were lost.

**Claude's recommendation, for the strategy chat to decide:** run the same committed rule (screen, best 60, same two drops, keep 30) on 1.9's 1,000 settings as they were, and make that pocket 1.0. It changes the pool after seeing results, which is why it hasn't been done. About 10 minutes, then the gate and the page again.

## Pocket 1.0, second freeze (2026-12-30): 30 settings. **This replaces the nine**
**The pool changed after results were seen**, on the strategy chat's technical call (not the CEO's): the first pool had lost 1.9's closest settings because Claude gave every combination a new random `q` and `after`. Rules and odds were committed before the run ([`RULES_FREEZE.md`](RULES_FREEZE.md)); [`freeze14.txt`](freeze14.txt), [`pocket_1.0.json`](pocket_1.0.json). The nine stay on record as 1.0-first.

37 of 69 passed the two drops; the best 30 are kept (28 from 1.9, 2 from 1.0-first). Worst miss 2.35 to 5.57 bars; **none is within 2.0 bars on all ten numbers.** The middle version (1.9 combination 816) is at 3.31, against 5.75 before.

### The misses, in football units (four rushers unless said)
| What | Middle version | The 30, low to high (median) | Real | What it means |
|---|---|---|---|---|
| Pressure, all dropbacks | 30% | 21 to 36 (29) | 29% | Right on average; a single setting can be 8 points off |
| Sacks | 6.9% | 6.1 to 9.0 (7.6) | 7.5% | Right |
| Sacks per pressure | 23% | 22 to 31 (26) | 26% | Right |
| Pressure, ball out under 2 s | 11% | 2 to 25 (9) | 6% | Unsettled |
| 2 to 2.5 s | **25%** | 6 to 34 (22) | 12% | **About double: too early** |
| 2.5 to 3 s | 12% | 5 to 22 (10) | 19% | About half |
| 3 to 4 s | 24% | 14 to 36 (22) | 28% | A little low |
| 4 s and later | 58% | 46 to 78 (57) | 62% | Close |
| Sack time 10th / 50th / 90th | 2.3 / 3.4 / 5.0 s | medians 2.3 / 3.4 / 5.1 | 2.4 / 3.2 / 4.7 s | Close |
| Held out: ball out under pressure | 2.9 s | 2.5 to 4.0 (3.2) | 3.3 s | Close on the median; the set disagrees |
| Held out: five rushers, pressure | | 18 to 30 (24) | 37% | **Wrong way: less than four rushers** |
| Held out: five rushers, sacks | | 5.0 to 7.6 (6.4) | 9.0% | Low |
| A rusher completely free | 19% of plays | 5 to 24 (17) | not measured | Ask a football person |

### What 1.0 can and can't be asked
**Can, with four rushers, using all 30 and reporting the spread:**
- How often a dropback ends in pressure or a sack, and sacks per pressure.
- Roughly how late sacks happen.
- As bodies for the next layer (routes, throws) to move against.

**Can't:**
- **Blitzes**, or anything with five or six rushers.
- **When pressure arrives**, above all between 2 and 3 s, and anything that rests on it (which routes beat the rush).
- **Why** a late win happens (it is a die roll).
- How often a man comes free, or what a free man does to a quarterback: how often he gets him down is a searched number, not a football rule.
- What a particular quarterback does under pressure.

### Gate and page (middle version)
**Gate 6 of 7**, run once; rusher width 3.30 against a floor of 3.3 again ([`gate11.txt`](gate11.txt)). [`viewer_pocket10.html`](viewer_pocket10.html) (build "pocket 1.0b"; [`page11.txt`](page11.txt)) captions every missed try.

| Play | What happens | Claude's read |
|---|---|---|
| 1 | Clean, thrown at 2.0 s | Fine |
| 2 | Left end free; quarterback bails, ball gone at 3.5 s with the end 1 yd away | Believable as a throwaway |
| 3 | Pressure at 3.8 s, step up, ball at 4.6 s; a held right end ends 0.6 yd from him | **Crowded: a blocked man can't sack** |
| 4 | Right tackle man free, thrown early at 2.1 s | Fine |
| 5 | Quarterback backs out 10 yd wide and 13 deep; the tackle man reaches him at 3.4 s, misses repeatedly, sacks at 5.6 s | **Looks wrong** |
| 6 | Left end free, quarterback bails, sack at 3.8 s | Fine, though he backs up a long way |

### The two faults in 1.0-first's plays 3 and 5: no bug
[`trace_miss.txt`](trace_miss.txt). The free end reached him and lost the die: one try in play 3, three in play 5. **What is missing** is a football rule, and none was added: how often a free man who reaches the quarterback gets him down (head on, `psf`, is 0.70 in the median kept setting and 0.40 to 0.93 across them), and whether a man who stays in contact keeps getting tries or simply has him. A small thing seen in passing: from a fifth try on, the die repeats the fourth.

**The CEO's review of 1.0-first** ([`REVIEW_1.0.md`](REVIEW_1.0.md)): 3 of 6 believable; a free end who gets there should sack. That is the third review to say so. Claude has asked how often.

**The case against:** the set was widened after seeing results; the 30 disagree a lot on timing; and ten numbers chosen from 69 settings at the same 20,000 plays will look a little better here than on new dice.
