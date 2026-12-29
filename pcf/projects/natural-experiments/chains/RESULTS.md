# Chains: splitting two effects into their steps

2026-12-29. Rules written first ([`RULES.md`](RULES.md)); 2016-2024 regular season only.

## In plain words

**A hit on a throw (H415): the worse throw hurts most, not the worse decision.** A hit costs about 0.36 expected points on that throw. About half comes from the ball being uncatchable, a sixth from interceptable decisions, a tenth from throwing it away, nothing from throwing shorter, and a fifth from things these steps don't cover (fewer yards after the catch, fumbles and the like). Claude proposes **failed** for H415; I1678 (the worse throw) held. One check that should have read zero didn't, so read this as "goes with".

**The run game (H416): there was no clear total effect to split.** An offense that ran better than usual in the first half did not clearly move the chains more often on second-half dropbacks. Points per dropback rose a little. So the third downs, men in the box and play action shares were not opened. Claude proposes **unclear**.

**Later the same day, on the same drive** ([`same_drive/RESULTS.md`](same_drive/RESULTS.md)): a good run helps the next dropback in the series almost all through the shorter distance. Claude now proposes **held** for H416 there; the halves result below stands as unclear.

**A good running team** ([`team_runs/RESULTS.md`](team_runs/RESULTS.md), I1679): third downs only slightly shorter, and distance a small part of how much better those offenses pass.

## Claims

| Claim | Result | Verdict |
|---|---|---|
| H415: without a sack, a rush hurts most through a worse decision | Throw −0.184 EPA, decision −0.057, per hit. Throw above decision by 0.127 (90% 0.102 to 0.150); above it under all six step orders (0.127 to 0.244) | **Failed** |
| H415: then a worse throw, least a shorter throw | Depth −0.001 (−0.004 to +0.004). Decision is above depth in the stated order (0.057), but not clearly in two of the six orders | Depth smallest: held in the stated order |
| Claude: a bad decision costs most each time | Holding the other steps: decision −1.54, bad throw −1.46 (ranges nearly touch). Raw, with the catches it loses: about −2.5 against −1.3 | Held, barely on the held reading |
| I1678: most of the cost is worse throws | 51% of the total (46% to 57%); above the next part (the rest) by 0.106 (0.070 to 0.137) | **Held** |
| H416: a great run game helps the pass | First-down share of second-half dropbacks +0.0022 per SD of first-half run result (−0.0006 to +0.0052); EPA per dropback +0.0125 (+0.0045 to +0.0212) | No clear total on the main result |
| H416: mostly through shorter third downs | Not opened | **Unclear** |
| I1720: runs broken by luck read it more cleanly | Big-run part +0.0017 (−0.0010 to +0.0049); its zero check moved (+0.0053) | **Killed** |
| I1721: machine-learned chances give the same split | Largest gap 0.026 EPA (total −0.384 against −0.358); throw −0.185, decision −0.061 | **Held** |
| I1722: the top hitter rotating off is a usable lever | Hit rate +1.1 points with him on; a planted −0.30 EPA a hit found 8% of the time | **Killed: can't see it** |

## Test 1: a hit on a throw

53,996 throws 2022-2024, 4,996 with a hit; the same quarterback in the same game, situation held.

**Planted first** ([`plant_hits.csv`](plant_hits.csv), 200 draws a world): the throw-bigger world found 100%, the decision-bigger world 100%, nothing planted: false alarms 4% and 6.5%.

| Part | EPA a hit (90%) | Share | Range over the 6 orders | Plain version |
|---|---|---|---|---|
| Total | −0.358 (−0.394, −0.324) | 100% | | |
| Worse throw | −0.184 (−0.203, −0.164) | 51% | −0.247 to −0.184 | −0.201 |
| Rest (not through a step) | −0.078 (−0.106, −0.053) | 22% | | |
| Worse decision | −0.057 (−0.073, −0.042) | 16% | −0.057 to −0.003 | −0.033 |
| Thrown away | −0.038 (−0.044, −0.033) | 11% | same | −0.045 |
| Shorter throw | −0.001 (−0.004, +0.004) | 0% | −0.003 to +0.012 | −0.024 |

- **How much the order matters:** a lot for the decision. Put the throw before the decision and the decision's part falls to about nothing (−0.003). That is the same overlap seen from the other side: a ball is often interceptable because it was thrown badly. The claim fails in every order.
- **How often:** uncatchable 39.5% of hit throws against 25.8% without the hit; interceptable 7.1% against 5.0%; thrown away 11.6% against 6.2%.
- **Each season:** throw −0.17, −0.19, −0.20; decision −0.06, −0.06, −0.05 ([`by_season.log`](by_season.log)).
- **Other readings:** thrown-away added to decision: −0.096, still half the throw. Flagged plays dropped: total −0.33, same split. Without time to throw: same total and throw and decision; depth turns to +0.030 (hit throws are deeper because the ball was held, so the depth part depends on that choice).
- **How strong a hidden cause would have to be (E-value):** to erase the rise in uncatchable balls, something tied both to hits and to misses by a factor of 2.4 (2.3 at the interval's edge); interceptable 2.2 (1.9); total EPA about 1.9.

**The zero check moved.** A hit on the quarterback's *next* dropback cannot change this throw, yet it "cost" −0.070 (−0.094, −0.043), 19% of the total (throw −0.035, decision +0.007). **After the fact** ([`after_hits.py`](after_hits.py)): it is all in next dropbacks on the same drive (−0.129). A next dropback on the same drive only exists if this throw kept the drive alive, and this throw's result sets its down and distance, so the check was a bad one. With the next dropback on a later drive: total +0.036 (−0.044, +0.114), throw −0.001, decision +0.049 (+0.009, +0.093). That is zero for the total and throw, but wide, and it was chosen after seeing the failure. Even taking the failed check at face value as bias, throw (−0.149) stays above decision (−0.064).

## Test 2: the run game

4,420 team-games. One SD of first-half run result is 0.22 EPA a carry; offense-season and defense-season held.

**Planted first** ([`plant_runs.csv`](plant_runs.csv)): totals found 100% (first-down share, +0.01) and 97% (EPA, +0.02); breakaway 100%; the three paths 97% to 100%; drive design 100%. False alarms with nothing planted: 6% to 15% (the EPA total and drive design run a little hot).

| Reading | Forward (first half runs, second half pass) | Backward (must read zero) | Forward minus backward |
|---|---|---|---|
| First-down share (main) | +0.0022 (−0.0006, +0.0052) | −0.0058 (−0.0089, −0.0030) | +0.0080 (+0.0039, +0.0127) |
| EPA per dropback | +0.0125 (+0.0045, +0.0212) | −0.0231 (−0.0315, −0.0146) | +0.0356 (+0.0249, +0.0491) |
| Drive: earlier drives' runs, this drive's pass | −0.0012 (−0.0039, +0.0011) | −0.0016 (−0.0037, +0.0006) | +0.0003 (−0.0031, +0.0037) |

With the halftime margin held, first-down share is +0.0028 (+0.0000, +0.0058).

**Why "no total".** The rules need the forward reading to clear zero; on the main result it just misses (the rebuild: +0.0025, −0.0003 to +0.0053). The backward check is strongly negative: passing well early goes with running *worse* later, most likely because a team ahead runs into a defense that expects it. So the backward row is not a clean zero, and "forward minus backward" is flattered by it; I don't count it as a total.

**How strong a hidden cause would have to be:** the EPA effect is small (E-value about 1.2). A mild "good day" factor would erase it.

## The rebuild

[`rebuild_hits.py`](rebuild_hits.py) reproduces the total and every part to four decimals. [`rebuild_runs.py`](rebuild_runs.py) (full season columns, game-clustered errors) gives EPA forward +0.0125, first-down share +0.0025 against +0.0022: the gap is first downs by penalty, which the first count includes and the rebuild does not.

## What didn't work, so nobody repeats it

1. **Shuffling inside cells the model does not hold leaks the real link.** My first plant shuffled hits within quarterback-game and time-to-throw bin. With nothing planted it read −0.075 EPA a hit and 46% false alarms: cells with more real hits go worse, and the model held game and bin apart, not together. Shuffle only within groups the model absorbs. This leak showed me, before the real opening, that hits cost points and more through throws; the rules and odds were already fixed ([`plant_hits_faulty.csv`](plant_hits_faulty.csv)).
2. **"The next play's treatment" is not a zero check** when it only exists if this play went a certain way.
3. **"Later runs against earlier passing" is not a zero check** either: the score carries the earlier passing into the later runs.
4. **The rotating star rusher** moves the hit rate by only 1.1 points: far too weak a lever.
5. **Men in the box and play-action rate go with first downs for situation reasons** (short yardage), seen while planting. A box path would not have been a clean step even with a total.

## The case against

- **"Decision" is only what the charter marks interceptable.** A bad choice that risks no interception (forced into tight coverage, incomplete; the wrong man) counts here as a worse throw or as nothing. This is the strongest reason H415 could be right and this test wrong: the CEO's "worse decision" may be hiding inside "uncatchable".
- **Charters see the result.** A ball that was picked is likelier to be marked interceptable, and a hit throw may be judged more kindly or harshly.
- **A hit is not all pressure.** Hurries are in the comparison group, and some hits land after the ball has gone and can't change anything.
- **Who gets hit isn't chance.** Game and situation are held, but how long the coverage held is not, and time to throw is partly caused by the rush.
- **H416 tested only carry-over.** A first-half run result against the second half can't see runs shortening third downs on the same drive, which is the plainest form of the CEO's claim.

## What I'd doubt

The size of the decision part (it depends on the step order). The "rest" part (22%), which shrank from −0.11 in 2022 to −0.04 in 2024 and contains most of the failed zero check's size. The EPA carry-over for the run game: small, one of several readings, and easy for a good day to produce.

## Scores

Total harm −0.36 (Claude −0.30, 80% −0.45 to −0.12: inside). Throw share 51% (I1678's 50%). Decision 16% (20%: inside). Depth 0% (−5%: inside). First-down total +0.002 (+0.008, 80% −0.002 to +0.018: inside, low). I1721 held (70%). I1722 can't see (5% it could). I1720 plant passed (60%), did not clear zero (25% it would).
