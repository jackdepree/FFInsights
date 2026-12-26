# Going deeper on credit: runs, defenders, receivers (rules)

Written 2026-12-25, before any of these tests. The CEO: "Please proceed to build tests that go deeper and don't forget to test the defense." 2016-2024 unless said; nothing from 2025 or 2026.

## A. Who earns a run (H368, the CEO 30%; I1246, I1247)
- **Plays:** backs' runs, fumbled snaps, kneels and two-point tries out. Down, distance, field position and shotgun held; the defense each season held.
- **The model:** each run is the back, the men blocking (every lineman, tight end and fullback on the field), the quarterback, the play caller, and luck. All four are fit together, so each is judged by what happens when he changes and the others stay.
- **Each one's share** is how much of the lasting difference between runs is his. The four add to 100%.
- **Decides:** yards, capped at 10, because the claim is about a normal 5-yard run. Beside it: points added.
- **Held:** the order is line, back, call, quarterback, and the line is ahead of the back in 90% of draws. **Failed:** any part of that order is reversed in 90% of draws. **Unclear:** anything else.
- **I1246 (line largest):** held if the line leads all three others in 90% of draws.
- **Mobile quarterbacks:** the same shares for the half of runs with the most mobile quarterbacks and the other half. A look.
- **I1247:** a back's gain for a quarterback one step more of a runner (designed runs and scrambles a game, from his other games), with the back, line and caller held. Held if the range is above 0 in points a carry.
- **Can it see it?** Made-up runs on the same lineups: equal shares, the CEO's shares, and no quarterback part.
- **What it can't say:** a share here is who makes a difference when he changes. If every line were equally good the line would get nothing, though no run works without one. Receivers' blocking is left out. A caller is mostly seen when he changes teams.

## B. The defense and the line (I1249's second half)
- **Defenders, the team's part,** as for receivers: a man's rate in half the games against his own in the other half and his teammates' at the position. Every defender with 200+ snaps.
  - Rushers (linemen, linebackers): hits and sacks a pass snap. Run defense (linemen, linebackers): tackles for loss and stops a run snap. Defensive backs: passes broken up or picked a pass snap.
  - **Over half his team's:** range above 0.5. **Under half:** range below 0.5. Otherwise unclear.
  - The trap: one man's tackle is another's missed chance, which pulls the team's part down.
- **What the unit loses** when a regular (60%+ of snaps before) misses a game: points allowed or scored, opponent adjusted, by position. For linemen, the same quarterback both times. **The fake date:** the game before he went out.
- **Do our numbers know who matters?** Defenders in the top third of their position's rate against the rest: is the loss bigger?

## C. Receivers who change teams (I1250)
- 40+ targets, then 30+ for a different team the next season, 2009-2024. His old team's other receivers, that season and the one before.
- Same rule as I1248: held if the error removed is all above 0 and beats 18 of 19 shuffles; failed if the range is all under +2%; unclear otherwise. Made-up careers first, with no team part and half.

## D. What a top receiver gives beyond his targets (the CEO's ranking, H369)
Not run: it waits for the CEO's confidence. The offense's loss without him, same quarterback, less the fake date, split into parts that add up to the whole:
1. **Pull on coverage:** teammates' targets on first and second down, and runs up to 9 yards.
2. **Quarterback comfort:** sacks, throwaways and scrambles, any down.
3. **Moving the chains:** targets on third and fourth down, his included.
4. **Blocking:** runs of 10 or more.
5. **His own early targets,** apart, since the question is what he gives beyond them.

**Held:** the four come back in the CEO's order (1, 2, 3, 4), with the first ahead of the second in 90% of draws. **Failed:** any part of the order reversed in 90% of draws. **Unclear:** anything else. Beside it: light boxes and deep safeties with him in and out.

**Changed 2026-12-25 after made-up data only, before any real number:** (a) when he's out his targets go to teammates, so the pull on coverage is the change in teammates' points **a target** times their usual targets, plus runs up to 9 yards; his own early targets count what they beat a teammate's by. (b) With no real effect the test said "failed" 9 times in 16, so it now says unclear unless the four parts together are clearly above 0.

---

# Results (2026-12-25)

## A. Who earns a run (103,648 runs by backs)
| Share of the lasting difference | The CEO | Yards, capped at 10 (decides) | Points added |
|---|---|---|---|
| Blockers | 45% | **48% (32% to 64%)** | 37% (21% to 53%) |
| Back | 30% | **31% (21% to 42%)** | 38% (26% to 51%) |
| Play caller | 15% | **9% (1% to 21%)** | 6% (0% to 22%) |
| Quarterback | 10% | **11% (2% to 22%)** | 16% (4% to 31%) |

- **H368: unclear by the rule, with sizes close to the CEO's.** The blockers lead the back in 88% of draws (90% needed). The call is ahead of the quarterback in 39%. The whole order holds in 31%.
- **I1246, the line largest: unclear** (88%; in points it's a coin flip, 48%).
- **The rebuild doesn't settle it.** A cruder method (how alike two runs are when they share a man) reads back 40, line 26, quarterback 21, caller 13 on yards, and 49, 38, 16, -3 on points. Both agree that the back and the blockers hold most of it. They don't agree on who is first.
- The model finds planted shares well on average: the CEO's own came back as 27, 48, 11 and 13; equal ones as 23, 27, 27 and 23. One try can miss by about 10.
- With a part for the rest of the team: 31, 48, 12, 9.
- **Mobile quarterbacks (a look):** line 54 to 49, back 24 to 33, quarterback 12 to 0, caller 10 to 18, least to most mobile. The ranges overlap widely. This asks who differs among mobile quarterbacks, so it can't show a threat they all share.
- **I1247, his threat: unclear.** 2.2 more runs a game by the quarterback goes with +0.005 points a carry for the back (-0.001 to +0.011) and +0.05 yards (0.00 to +0.10).
- These shares are of a small thing: one step better at blocking adds about 0.19 yards a run, a back 0.16, the quarterback 0.10, the caller 0.08.
- The first draws kept only about 5% and were thrown out; these are from four longer chains (29% to 40% kept).

## B. The defense and the line
**The team's part of a defender's numbers**

| | The team's part | Rebuild | His rate again |
|---|---|---|---|
| Linemen, hits and sacks | -0.01 (-0.06 to +0.03) | -0.02 | 0.45 |
| Linebackers, hits and sacks | +0.03 (-0.01 to +0.07) | +0.03 | 0.66 |
| Linemen, stops on runs | +0.14 (+0.08 to +0.20) | +0.13 | 0.40 |
| Linebackers, stops on runs | -0.12 (-0.18 to -0.06) | -0.11 | 0.39 |
| Defensive backs, passes broken up | -0.10 (-0.15 to -0.06) | -0.11 | 0.26 |

- **Under half at every job.** A defender's own numbers are nearly all his, or his role's: roles differ inside a position (edge and inside, corner and safety), and this test counts a role as his. Planted parts of 0 and half came back as 0 and about 0.47 to 0.50.

**What the unit loses without a regular** (points a game)

| | Out | The game before (fake date) | Left |
|---|---|---|---|
| Offensive linemen, same quarterback | +0.60 (+0.18 to +1.00) | +0.64 | -0.04 (-0.70 to +0.63) |
| Defensive linemen | +0.59 (-0.16 to +1.33) | -0.07 | +0.66 (-0.53 to +1.87) |
| Linebackers | +0.86 (+0.31 to +1.38) | +0.95 | -0.10 (-0.99 to +0.77) |
| Cornerbacks | +0.87 (+0.39 to +1.37) | +1.48 | -0.61 (-1.30 to +0.06) |
| Safeties | +0.38 (-0.19 to +0.96) | +1.34 | -0.96 (-1.77 to -0.16) |

- **No position shows a clear loss once the fake date is taken off.** The game before may be one he left hurt, which hides some of the loss.
- **Do our numbers know who matters? Only for pass rush.** Losing a top-third pass-rushing lineman costs 1.8 points a game more than losing another (+0.3 to +3.3). For linemen's run stops the gap is -1.4 (-2.9 to +0.3), for linebackers' rush -1.3 (-2.6 to 0.0), for linebackers' run stops -0.1, for cornerbacks +0.3, for safeties -0.2. Six looks, so one clear gap could be luck, and no fake date was taken off these.

## C. Receivers who change teams (I1250)
**Failed by the rule, but the test can't see it.** 211 movers: -0.73% (-1.49 to -0.04), beats 10 of 19. Even a planted team part of 90% was called failed 18 times in 20. Not rebuilt separately.
**Receivers who stayed** (899, not the deciding number): his teammates' points a target beside his own removes 2.50% of the error (+0.47 to +4.37), beating 19 of 19. That is F1143 seen from the other side: next season's points a target follow the offense.

## D. The CEO's receiver ranking (H369)
**Unclear by the rule, leaning toward moving the chains first** (run 2026-12-26, after the CEO's 25%). 2012-2024, 868 games without him, 152 team-seasons.

| Points a game lost without him | Out | Less the fake date (decides) | Rebuild |
|---|---|---|---|
| Pull on coverage | +0.61 (-0.05 to +1.27) | -0.07 (-1.08 to +0.92) | -0.08 |
| Quarterback comfort | +0.16 (-0.21 to +0.54) | -0.20 (-0.80 to +0.41) | -0.17 |
| Moving the chains | **+1.33 (+0.74 to +1.92)** | +0.51 (-0.44 to +1.46) | +0.59 |
| Blocking | +0.34 (+0.06 to +0.62) | -0.03 (-0.43 to +0.39) | -0.06 |
| His own early targets | +0.56 (+0.35 to +0.77) | 0.00 (-0.31 to +0.30) | not split out |
| All | +3.14 (+1.99 to +4.25) | +0.80 (-0.98 to +2.53) | +0.90 |

- **Most of the loss is there the game before he goes out** (+2.34), so little of it can be pinned on his absence. That game may be the one he was hurt in, which hides some of the real loss.
- **Without the fake date it would read failed:** the chains beat comfort in every draw.
- **The rebuild agrees,** though its own filters kept 292 games without him and 172 team-seasons.
- **The test is weak.** On made-up games in the CEO's order, a true 3 points is held about 1 time in 16 and a true 6 points 7 in 16, so it can turn the order down more easily than confirm it. Chains first is caught every time.

Code: [`run_credit.py`](run_credit.py), [`run_credit_draws.py`](run_credit_draws.py), [`defense_part.py`](defense_part.py), [`defense_check.py`](defense_check.py), [`receiver_channels.py`](receiver_channels.py), [`receiver_channels_check.py`](receiver_channels_check.py).
