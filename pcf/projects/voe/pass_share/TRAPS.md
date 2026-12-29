# Sharing a pass: what could fool us (challenger, 2026-12-28)

Written without seeing the design. Counts, column names and code only, plus numbers already published. No outcome was compared and nothing was planted. Counts are regular seasons 2016-2024 unless a year is given; "charted" means FTN, 2022-2024.

## The three that matter most

**T1. The bar can't be run as written.** "Forecasts next season's passer and receiver values better" has a target that each scheme defines for itself.
- Give the noisier party a smaller share and its values get smaller, so its error gets smaller. A scheme can win by handing out less.
- At team level the opposite happens. The roster-change test fits a free weight to each column (`rct.py:148-149`; qb, back and receiver are separate columns, `ladder.py:80`). Any constant share, half included, gives **exactly the same score** as full credit.
- So the rules need a target that does not move with the scheme, scored the same way for all of them. Only shares that differ by part or by kind of play can show up in it.

**T2. A swap design does not measure a share.** Say a part of a pass is passer + receiver + noise. Swap the passer and the part moves by the whole difference between the two passers. So the slope on a clean rating gap is **1**, however small the passer's role. The receiver's mirror slope is also 1, and the two "add to 2".
- What comes out below 1 is mostly how good the "rating from before" is. VOE's passer rating also contains their receivers' work.
- So "they add up to about 1" can be met or missed for reasons unrelated to who made the play.
- **Fix:** report what a swap of one typical step (one standard deviation of passers, or of receivers) moves, in points, and set the two side by side. See I1660.

**T3. The sum check can't be seen.** By the rough sizes below, the passer's slope is good to about ±0.4 and the receiver's to about ±1.0 (95%). Their sum then covers both 0.5 and 1.5.

## 1. What VOE does with a pass today

The shipped rating gives passer and receiver the **same number**: smoothed EPA over the situation, whole, to each (`values.py:166-167`; `ladder.py:77` picks `near=False`, so `cpoe` and `yacoe` are not used). 172,880 pass plays.

| What happens | Who gets it now | Count | Why it matters for sharing |
|---|---|---|---|
| Sack | passer, whole | 11,271 | Never shared. Halve targets only and the passer keeps every sack: published, quarterbacks go from +13.8 wins to −26.4 (`war/books`) |
| Pass with no receiver named | passer, whole | 4,950 | Same asymmetry. With sacks, 9.4% of pass plays are the passer's alone |
| Throwaway (charted) | passer; **plus a receiver on 378 of 2,131** | 2,131 | A receiver is charged for a ball thrown away |
| Drop (charted) | both, whole | 1,952 | A share rule made for completions also decides who pays for drops |
| Interception | both, whole | 3,744 (3,685 with a receiver) | Say whether losses use the same shares as gains |
| Catch then lost fumble | **nobody pays for the fumble** | 620 | `PASS_P` (`outcome.py:22-30`) has no fumble, so smoothing prices it like a kept catch |
| Accepted penalty on a pass play | mostly smoothed away | 2,428 | The same list has no penalty. `books/BOOKS.md` says penalties stay in; that holds for raw EPA |
| Pass interference on the defense, play wiped out | **nobody** (`data.py:67` keeps run and pass only) | 2,460, against 18,478 targets 20+ yards deep | Drawing it is much of the deep tight throw (H405). Holding and contact add 1,820; offense interference 728, never charged |
| Scramble | rusher, as a "back" job (`data.py:71`, `values.py:156`, `:167`) | 7,729 | A quarterback's dropback sits in two jobs; sharing changes one of them. A backup who runs instead of throwing drops out of every part |
| Catch by a back | receiver job, pooled with WR and TE, not set against backs (`values.py:167`) | 30,634 targets, 23,443 catches | Backs are a fifth of targets, mostly behind or near the line. One share for all positions fits them worst |
| Screen (charted) | both, whole | 5,604 (5,433 targets) | Design and blocking matter most here; the throw least. A natural zero check |
| Trick play, lateral | first receiver gets the lot | 189 QB "targets", 108 laterals | Small. Leave out of learning |

**Three more holes a design can fall into.**
- **The outcome does not split into parts.** `smoothed` comes from boosted trees on completion, depth, yards after catch and first down together (`outcome.py:56-74`). "Throw and catch" and "after the catch" are not two numbers that add up. The rules must fix a way to divide it before any test; different orders give different answers.
- **The cached `outcomes.parquet` carries nflverse's `cp` and `xyac_mean_yardage`, not PCF's** (`run.py:673-674`; checked from its columns). Its `cpoe` and `yacoe` come from expectations fit on later seasons. Rebuild before using either.
- **The third part is paid to nobody.** If design and luck get a slice, player values no longer add to the play. Say that is intended, and give it a place in the books.

## 2. Who reads VOE's passer and receiver numbers

Nothing moves until a new `job_values` version is published **and** a reader is pointed at it.

| Reader | What changes if a pass is shared |
|---|---|
| WAR weekly forecast | `war/data.py:40` pins version 3; `ratings.py:275-285` adds qb, back and receiver into `Pv`, which is in the base of the forecast (`run.py:48`). Sharing shifts weight between passers and receivers, and between a man's shared and unshared jobs. Every "WAR adds" result sits on `Pv` |
| WAR board | `voe_war` column (`board.py:73-75`, `run.py:751`) and the disagreement flags (`run.py:756-760`); 155 flags today. Passers need a replacement level chosen with the share |
| VOE's published history | `value`, `points`, `sd`, `q10`-`q90`, `next_q10`-`next_q90` (F940: the next-season ranges hold 78%) would all need rebuilding |
| player-opportunity | Does not read the values. It calls `V.epa_xn`, `V.value`, `V.K` on VOE's saved plays (`season.py:88-96`): **editing those in place would change its forecast** |
| autopilot, research site, player-style, player-or-team, shifts, team-capital, voe-diffusion, several batch scripts | Read saved history, pinned to a run id. Old runs stay; new claims from them would use shared values |

Also: VOE's shrink strength (`K`: qb 200, receiver 60) and minimum chances were chosen for whole-play values. Shares must be applied to the play totals before shrinking, and `K` left alone or refit under the same rule for every scheme.

## 3. The three causal ideas

### I1625: the quarterback goes out
Data: 759 of 4,734 team-games were led by someone other than the season's main passer. In 662 the main passer did not throw. Their roster status those weeks: 259 active (benched or rested), 200 inactive, 167 injured reserve, 36 other. 303 receiver-seasons have 20+ targets with both men; 138 have 30+.

| Most likely wrong answer | Pushes the passer's share | Cheapest check |
|---|---|---|
| Line or receivers hurt at the same time (published: 76% of absence games miss another starter, F653) | up | Count other starters out, with and without; repeat on games with none |
| Backup throws shorter, to backs, on screens. Situation controls have no depth, so yards after catch rise for reasons of design | on yards after catch: down, maybe below zero | Count target depth, back share and screens with and without. Report the parts within depth bands too |
| "Health only" taken from the injury report: players on injured reserve drop off it, so long absences vanish (426 of 662 show no status) | either way | Use weekly roster status (`RES`, `INA`) |
| Teams losing a passer were already poor (published, D9), so later games bounce back | down | The plan's trend check, plus fake injury dates as in F743 |
| Backup's earlier rating shrunk to the league average, though backups are worse than average: gap too small | up | State each gap's source; give unknown passers the backup average from earlier seasons |
| Raw, noisy ratings | down | Same |
| Games after a return, played hurt, counted as "with" | down | Drop the first two games back |
| Receivers kept only if thrown to 20+ times by both: the backup picks who qualifies | either way | No minimum; weight by targets |

"Yards before contact on runs must read zero" is weak: a backup changes box counts and run calls, so it can move for honest reasons.

### I1626: the receiver goes out
Data: 575 receiver-seasons with 15%+ of targets; 348 games missed between their first and last (275 WR, 67 TE, 6 backs); 45 of those also miss the main passer. Season-ending injuries are outside that count.

| Most likely wrong answer | Pushes the receiver's share | Cheapest check |
|---|---|---|
| Compare the whole passing game: coverage moves to whoever is left, so teammates get worse | up | Split into the fill-in's targets and the teammates' targets |
| Compare the fill-in with the starter: the fill-in draws the weaker defender and easier calls | down | Same split; depth and box counts with and without |
| The missing targets go to tight ends and backs, moving the depth mix | either way | Count the mix |
| "Off the field" within a game is a personnel choice tied to down and distance | either way | Whole games only |
| Backs can't be seen (6 games) | n/a | Say so; give backs no learned share |

Published leads: a fill-in plays like himself, not the man replaced (F1010); a star receiver does not lift teammates' targets (F1137).

### I1627: the passer's effect on yards after the catch
| Trap | Effect | Cheapest check |
|---|---|---|
| Yards after catch exist only on catches, and catching depends on both men. Conditioning on it ties passer to receiver | either way | State it; test on behind-the-line throws, where nearly all are caught |
| Placement has no range: 34,865 of 35,042 charted completions are "catchable" (99.5%) | "through placement" reads about zero whatever the truth | Drop it as a middle step |
| PCF's expected yards after catch already uses depth and location (`data/tables/catch_expected.py:34-37`) | On `yacoe`, the depth path is removed before we start: "through the throw" reads low | Fix the outcome first |
| Depth is set by the call, as is the space after | "through the throw" reads high | Negative control: screens, where the passer should show almost nothing |
| Timing is not in free data play by play in a form I have checked | "through the throw" is incomplete | Say "through depth" only |

The sensitivity line ("how strong an unseen cause") is not a check. The play call is a known unseen cause and it is strong.

### Do the two shares have to add to 1?
**The paid shares do, by choice. The causal effects don't.** A pass needs both men, so taking either away removes all of it: effects can add to 2. With a part that is good only when both are good, they add to more than 1 with nothing wrong. A sum under 1 doesn't show the design and blockers either: a weak rating gives the same. Causal results can inform a split; they do not force one.

## 4. Can we see it? Rough sizes

Anchors: F986 (a changed passer moves yards a target, slope 0.57, 0.31 to 0.84, 323 receivers, so standard error about 0.135); D9 (214 health absences); F989 (backup: −8.1%, −11.5 to −4.9, 275 team-games). Treat every figure as good to a factor of 1.5.

| Design | What must be seen | Standard error | Smallest seen 80% of the time | 60% (the plan's gate) |
|---|---|---|---|---|
| I1625, one part, all health absences | passer's slope | 0.2 (health keeps about half the games; about 30 targets a receiver; receivers share one event) | 0.55 | 0.45 |
| I1626, one part | receiver's slope | 0.5 (only about 7 of 32 targets a game change hands; 348 games) | 1.4 | 1.1 |
| Passer less receiver | the split | 0.55 | 1.5 | 1.2 |
| H405: 20+ yard contested throws | 55 against 45 | above 1 (1,501 charted targets, perhaps 100 in health absences) | nothing | nothing |
| H406: short catch gaining 40+ | 65/20/15 | above 1 (364 such catches in nine seasons) | nothing | nothing |
| I1627 | share through the throw | small (104,092 completions) | precision is fine; **bias** decides it | |
| Team forecast bar | part shares against half | | published: VOE's roster test sees little under 6% (F880); I1596 expects 0.5% | |

The plan's expected passer share after the catch is 20%. These designs can't tell 20% from 0% or 50%.

## 5. The case for a flat half each
1. A pass needs both. When neither can do anything alone, the standard fair split (Shapley) is half.
2. Nothing is fitted, so nothing leaks, drifts or needs refitting, and no play type is too thin.
3. It fixes the doubling, which is the one fault we are sure of.
4. Within receivers it keeps today's order, so no ranking claim has to be re-proved.
5. The learned shares can't clearly beat it on any test we can see, and the tie rule says simple.

Against it: it leaves nothing for design and blockers, against the plan's first aim, and it sends most quarterbacks below zero unless a replacement level comes with it. Both apply to sharing in general, not to half in particular. A half with a stated third part (say 40/40/20) is as simple, and T1 says no forecast here can tell it from 50/50.

## 6. Two ideas of my own
- **I1660, how much a swap of each moves the pass.** Use every partner change at once (absences and movers, both sides), with passer and receiver effects in one model fit on earlier seasons. Report each part's passer spread, receiver spread and the rest. Shares = those three, which add to 1 by construction and are the right weights for splitting one play's surprise. More data than either absence design, and it answers T2. Weakness: movers choose their teams, and team and play-caller must go in. Plant first. F1013 (no credit split beat simple stats on movers) says don't expect a forecasting win.
- **I1661, the passer hurt during a game.** 311 of 4,734 team-games have the starter leave for good with 5+ dropbacks on each side (before removing benchings and blowouts). Same opponent, same day, same receivers, and a game plan built for the starter. That removes the largest doubt about I1625 (the backup's simpler plan). Too small to set a share; use it only to say whether I1625's answer survives.

Cheap addition for any design: **screens as a zero check.** The passer's measured share after a screen should be near nothing. If it isn't, the method is reading the play-caller or the team.

## 7. My odds, before any test
I had read the plan's own odds in the idea rows, so these are not independent of them.

| Claim | Chance true or passes | Middle | 80% range |
|---|---|---|---|
| Learned shares beat a flat half on next season, on a fair fixed target (I1596) | 15% | +0.1% less error | −0.6% to +0.9% |
| I1625's planted check passes 60% of the time at the size expected | 30% | passer's slope, throw and catch: 0.55 | 0.2 to 0.9 |
| Passer's slope after the catch (I1625) | | 0.2 | −0.2 to 0.6 |
| I1626's planted check passes | 10% | receiver's slope: 0.5 | −0.2 to 1.2 |
| The two can be seen well enough for "about 1" to mean something | 5% | sum 1.0 | 0.3 to 1.8 |
| Over half of the passer's effect after the catch runs through the throw (I1627) | 45%, and 20% that the data can settle it | 50% | 10% to 90% |
| H405: the passer's share is shown to be larger on deep tight throws | 4% | 50% to the passer | 30% to 70% |
| H406: receiver, then design, then passer | 30% for the order; 5% that it is shown | receiver 55%, rest 30%, passer 15% | receiver 35% to 75% |
| Yards after a short catch lean to the receiver (F1265) under a swap design | 80% lean; 35% clear | receiver over passer 3 to 1 | 1.2 to 8 |
| Flat half each ships | 85% | | |
