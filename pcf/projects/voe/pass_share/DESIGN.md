# Sharing a pass in VOE: the design (2026-12-28)

Written under [PLAN.md](PLAN.md), before the challenge. **Nothing has been tested.** Only counts and column names were read ([`explore/counts.py`](explore/counts.py)). Settled rules from the strategy chat replace anything here.

## 1. What VOE does with a targeted pass today

- Each play is priced once: smoothed EPA over the situation, `sresid` ([`outcome.py:56-85`](../../../src/pcf/experts/voe/outcome.py)).
- The passer's job sums `sresid` over every pass play; the receiver's job sums it over every target: [`values.py:166-167`](../../../src/pcf/experts/voe/values.py). Both get the **whole play**. A back who is targeted goes into "receiver" too.
- Each is shrunk per chance (`values.py:25`: passer 200, receiver 60) and pools three seasons at 1, 0.5, 0.25 (`values.py:24`, `ladder.py:77`).
- `values.py:163-164` (completion and yards after the catch over expected) is **not** what ships.
- Sacks and throws with no target go to the passer whole. Interceptions go whole to passer and target.

## 2. The sharing scheme

**Two parts of one targeted pass,** adding to `sresid` by construction:
- **After the catch (B):** completions only. The smoothed price at the real yards after the catch, less the price at PCF's expected yards (`pcf_xyac`), with the first-down flag set from each. Needs the smoothing model refit in project scripts; `src/` is unchanged.
- **Throw and catch (A):** `sresid - B`. Incompletions, interceptions and drops are all A.

**Three shares for each part:** passer, receiver, and "design" (design, blockers, the rest). They add to 1. So passer + receiver + design = the play, exactly; a check asserts it on every row. The design's piece is kept as a team column and paid to no player.

**How the shares are learned,** on seasons before the one valued: each part = passer + receiver + team-season + noise, all three shrunk (crossed random effects). The share is each term's spread (variance) over the three spreads. This is "who it follows": changed partners and movers separate passer from receiver.
- **Luck** can't be split off one play. It is divided in the same shares, and the per-chance shrink damps it as now.
- **No depth split** in the scheme that is tested (axiom 5). H405 and H406 are read apart (section 7).
- **The weakest term is design:** one team usually has one main passer, so team and passer separate only at quarterback changes and moves.

**Outcomes:**

| Play | Who |
|---|---|
| Completion, incompletion, interception, drop | A shares (a completion adds B shares) |
| Sack, throwaway with no target | passer whole, as now |
| Runs and scrambles | unchanged |

Interceptions and incompletions share the same way as catches; giving receivers the catches and passers the misses would inflate receivers. Drops are charted from 2022 only, so blaming them on the receiver can't be learned from 2016 on. **For the strategy chat to settle:** interceptions are large, and "all to the passer" is the other reasonable rule.

**Replacement level (needed, per BOOKS.md):** value = (player's shared rate - replacement) x chances. Replacement = the average shared rate of players at that position below the chances floor (passer 200, others 50) in the three seasons before. One rule for QB, WR, TE, backs' targets and backs' runs. It moves boards, not the deciding test.

## 3. The causal designs

In all of them a "part" is a mean per target, and a player's **rating** is his shrunk mean of that part from earlier seasons (full credit, as VOE pays it today). No history: the average of low-volume players then. `b` = how far the part moves for each point of rating gap. It says how much of a man's full-credit edge is really his.

**`b` is not a share of a play.** So the learned shares are not set from `b`. Instead, data simulated from the learned shares says what `b` each design should find; a real `b` outside that 90% range **holds the learned scheme back** until explained.

### I1625: the quarterback is out hurt, the receivers stay
- **Who:** usual passer (top passer in 4+ games) out for health (report Out or Doubtful, or a reserve list) and not throwing. Benchings and healthy absences are out. Receivers with 5+ targets from him and 5+ from the stand-in, same team-season.
- **Comparison:** per receiver, part with the stand-in minus part with the starter (games both before and after the absence), on the rating gap. Weighted by targets, errors grouped by team.
- **Held:** receiver, team, season. Controls: opponent's pass defence (from its other games), home, usual linemen missing. A free intercept takes up the simpler game plan every backup gets.
- **Zero checks:** the gap must not move team yards before contact per carry (2018 on only); and must not predict the part's trend in the starter's last four games against the four before.
- **Biggest threat:** backups throw a different mix (shorter) to different men. That is partly what a passer is, and partly coaching we can't separate.
- **Changes VOE if:** real `b` for A or B falls outside what the learned shares predict.

### I1626: the receiver is out hurt, the quarterback stays
- **Who:** usual receiver (15%+ of targets over 4+ earlier games) out for health; passers with 4+ games with them and 1+ without.
- **Comparison:** the passer's part over **all** targets, without minus with, on `target share x (stand-ins' rating - the receiver's rating)`. Stand-ins = those whose share rises. All targets, so picking who got them can't bias it.
- **Held:** passer, team, season; same controls and zero checks.
- **Biggest threat:** the gap is multiplied by about a 0.2 share, so it is tiny. **I expect "can't see it".** Coverage shifting to others is counted inside `b`.
- **Changes VOE if:** as I1625.

### The sum of I1625 and I1626
Reported as the plan asks: `b_passer + b_receiver`, range from 2,000 resamples of teams, each design resampled on its own. **It should not be read as "must be at most 1".** Each `b` is a fraction of a different rating's gap. Example: with no design at all, a passer's rating averages many receivers, so nearly all of the gap is his (`b` near 1); a receiver's rating includes his one passer, so their `b` is about half. The sum is 1.5 and nothing is wrong. The honest sum check is the simulation above: does the pair of real `b`s match what the learned shares predict?

### I1627: passer's effect on yards after the catch, through the throw or not
- **Who:** completions 2016-2024. Outcome: **raw** yards after the catch less the situation's usual. (`pcf_xyac` already removes depth, so "over expected" would hide the path being asked about.)
- **Comparison:** same receiver-season, passers with different earlier ratings (made with other receivers). Total effect, then the effect left after adding air yards, throw location and time to throw. Share through the throw = 1 - left/total.
- **Zero check:** next season's new passer's rating must not predict this season's catches.
- **Threats:** only completions are seen, and the passer affects which throws are caught. Placement can't be seen: completions are nearly all marked catchable (all but 89 and 88 of about 11,700 in 2023 and 2024). Space after the catch also sets depth; report how strong an unseen cause would need to be (against depth's own strength) to erase the answer.
- **Changes VOE:** nothing by itself. It says what the passer's after-catch share is made of. A depth split would be a new try for a later version.

### I1650 (added): a quarterback leaves hurt mid-game
- **Who:** first passer gone for good, 10+ pass plays after, named injured or out the next week.
- **Comparison:** same game, same receivers: part after minus before, on the rating gap. Same opponent, weather, plan and linemen, which I1625 can't hold.
- **Zero check:** yards before contact per carry, before and after. **Threat:** score and a cold backup (both mostly in the intercept). About 20 dropbacks an exit.
- **Changes VOE:** a second reading of I1625; a disagreement is reported, not averaged.

## 4. The deciding test against a flat half

- **Why not "each scheme's own next value":** a smaller share makes smaller values and smaller errors. The target must be the same plays for both.
- **Target:** next season's mean `sresid` on a passer-receiver pair's targets.
- **Forecast:** `a + L x (passer's shared value + receiver's shared value)`, each from earlier seasons, shrunk, targeted plays only; `a` and `L` fit on earlier seasons. Same shrink for both schemes.
- **Flat half** gives the same forecast as today's full credit (`L` doubles). So this tests the **relative** weight of passer and receiver, part by part. **It cannot test the size of the design share.**
- **Seasons:** forecast 2019-2024; shares for season s from 2016 to s-1.
- **The number:** gain = 1 - (learned's target-weighted squared error / flat half's), on **new pairs** (not together last season; where the split can matter), range from resampling passers.
- **Pass:** 90% range above zero, gain in 4+ of 6 seasons, and the all-pairs range not wholly below zero. **Anything else: half each.**
- **Shown beside, not deciding:** all pairs; receivers who changed teams; WR, TE, backs; each season.

## 5. How much data (counts only)

| Season | Targets WR / TE / RB | I1625 cells (5+/5+) WR / TE / RB | I1626 games missed WR / TE / RB | New pairs WR / TE / RB | I1650 QB exits (dropbacks) |
|---|---|---|---|---|---|
| 2016 | 10899 / 3742 / 3340 | 24 / 11 / 7 | 64 / 51 / 17 | - | 13 (256) |
| 2017 | 9880 / 3572 / 3711 | 31 / 11 / 12 | 94 / 21 / 9 | - | 10 (219) |
| 2018 | 10084 / 3422 / 3619 | 35 / 17 / 19 | 110 / 20 / 8 | - | 7 (128) |
| 2019 | 10004 / 3559 / 3528 | 26 / 10 / 12 | 93 / 38 / 12 | 96 / 64 / 61 | 12 (288) |
| 2020 | 10327 / 3612 / 3330 | 37 / 14 / 15 | 130 / 17 / 21 | 109 / 66 / 73 | 10 (200) |
| 2021 | 10735 / 3778 / 3515 | 60 / 22 / 21 | 167 / 29 / 25 | 134 / 64 / 91 | 18 (375) |
| 2022 | 10300 / 3660 / 3328 | 49 / 19 / 15 | 116 / 28 / 14 | 142 / 78 / 93 | 12 (294) |
| 2023 | 10442 / 3732 / 3255 | 40 / 18 / 15 | 76 / 19 / 10 | 150 / 73 / 83 | 21 (436) |
| 2024 | 10223 / 3810 / 2959 | 34 / 16 / 10 | 120 / 35 / 6 | 141 / 76 / 86 | 13 (293) |

- **I1625:** 137 team-seasons-by-backup; about 7,700 targets from backups.
- **I1626:** games missed in cells with that passer. I1650 receiver exits: WR 112, TE 29, RB 11.
- **I1627:** about 11,000-12,000 completions a season, nearly all with expected yards and time to throw.
- **H405** (contested, 20+ air yards, 2022-2024): 382, 614, 505 targets. **H406** (completions under 10 air yards): about 8,500 a season.
- **New-pair targets 2019-2024:** WR 16,003, TE 6,300, RB 5,576.

## 6. Expected size and planting

**Plant first; under 60% found, the real answer stays closed.** 200 draws each, at most two processes.
- **Deciding test:** keep the real pairs and target counts. Draw passer, receiver and team effects from a chosen truth (A: 55/25/20; B: 20/65/15, passer/receiver/design), with total player spread matched to the full-credit values. Noise = real play parts shuffled within season. Run both schemes and the pass rule. **Also the null truth** (half each, no design): it must pass at most 5% of draws. Expected size: 0.3% to 0.5% less error.
- **I1625 and I1650:** keep real episodes and gaps, shuffle the parts across the team-season's targets, add `b` x gap (A 0.55, B 0.20). Found = 90% range excludes 0. `b` = 0 must be found at most about 10%.
- **I1626:** the same with `b` = 0.5.
- **I1627:** plant a passer effect with 55% running through air yards; found = the share's range excludes 0.

## 7. How H405 and H406 would be read

Not run until the CEO's confidence is in the row. Then the shares are refit on the claim's own plays, planted first, and the CEO's confidence is scored beside the result.
- **H405:** contested throws of 20+ air yards, 2022-2024, A part. Held if passer / (passer + receiver) has its 80% range above 50%; failed if below; else unclear. Their 55% is printed beside the range. Ball placement can't be seen beyond "catchable", so the adjustment half of the claim is untested. About 1,500 throws: likely "can't see it".
- **H406:** completions under 10 air yards, B part, 2016-2024. Read the order receiver > design > passer and each share's distance from 65/20/15. "A long way" can't be picked by the result, so the stand-in for the long ones is snaps 50+ yards from the end zone, where a long run is possible. "Scheme space or tackle-breaking" isn't recorded by play: untested.

## 8. Claude's odds (before any test)

| Claim | Odds | Middle (80% range) |
|---|---|---|
| The deciding test's plant passes 60% | 40% | power 50% (20 to 85) |
| Learned shares beat a flat half by the rule | 20% | +0.3% less error (-0.5 to +1.4) |
| Passer's learned share of throw-and-catch above the receiver's | 55% | passer share of the two 0.53 (0.35 to 0.70) |
| Receiver's after-catch share above the passer's | 90% | receiver share of the two 0.75 (0.55 to 0.90) |
| Design share of after-catch | - | 0.15 (0.03 to 0.35) |
| I1625 plant passes | 45% | `b` A 0.55 (0.2 to 0.9); B 0.20 (-0.1 to 0.5) |
| I1626 plant passes | 10% | `b` 0.5 (-0.3 to 1.3) |
| The sum's range covers 1 | 65% | sum 1.1 (0.4 to 1.8) |
| I1627: over half runs through the throw | 55% | 55% (20 to 85) |
| I1650 plant passes | 25% | `b` A 0.45 (0.1 to 0.8) |

**The likely ending:** half each, with the causal rows mostly "can't see it".

## For the strategy chat to settle
1. The deciding number is a forecast of pair plays, not of each man's own shared value. It is my reading of "forecast next season's passer and receiver values better".
2. It cannot judge the design share. If the learned scheme passes, is a design share taken on the variance fit alone?
3. Interceptions: shared like other throws, or all to the passer.
4. The sum rule for I1625 + I1626, as replaced above.
