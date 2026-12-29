# Chains (causal mediation): the rules, written before any result

2026-12-29. H415 (the CEO, 20%) with I1678, and H416 (the CEO, 35%). Nothing below was changed after an outcome was opened.

**Seen before writing:** column names; throw and hit counts (53,996 throws, 4,996 with a hit, 1,559 quarterback-games with both); missing shares (under 1%); median time to throw (3.0 s hit, 2.47 s not). No EPA, catchable, interceptable or air-yards value has been split by hit, and nothing about runs has been split from passing. Also known from the findings: F33, F40, F45, F389, F1020, F1553, F1672, I1128.

2016-2024 regular season only. Intervals are 90%, from 400 bootstrap draws that resample whole games.

## Test 1: how a hit hurts a throw (H415, I1678)

**Rows.** `play_type` pass, `pass_attempt` 1, no sack, spike or two-point try, 2022-2024. **Treatment:** `qb_hit` (a hit on a throw; hurries without a hit are in the other group, so this is "a hit", not "all pressure"). **Result:** EPA. Harm = minus the change in EPA.

**The steps,** each throw in one state:
- **Thrown away** (`is_throw_away`): its own part. It is a choice, but not the CEO's "bad decision"; the reading with it added to decision is shown beside.
- Otherwise **depth** (air yards: behind the line, 0-9, 10-19, 20+), **decision** (`is_interception_worthy`), **throw** (not `is_catchable_ball`).
- **Rest (direct):** what a hit changes with the state held (yards after the catch, fumbles, flags).

**The decomposition** (interventional, in a stated order). Effect of a hit on the share of throws in each state (17 states; corrected from 32 before any result: a thrown-away ball has no depth, decision or throw) × what each state is worth, plus the rest. The share change is split into factors: thrown away first, then **depth, then decision, then throw** (main order). Each part is the average over every order of swapping the factors from no-hit to hit. All 6 orders of depth, decision and throw are run; the range of each part across them is "how much the order matters". Plain version run beside: each mediator's own change × its coefficient in one regression.

**Held:** the same quarterback in the same game; down, distance, field position, quarter, score gap, shotgun, pass rushers, blitzers, box, time to throw (bins). Beside it, without time to throw: time to throw is partly caused by the rush, so neither is clean, and both are shown.

**Readings.** Total harm per hit; harm through each step; share of the total; harm each time (what one more bad throw, bad decision or yard-shorter bin costs, situation held).

**Size expected.** Total −0.30 EPA a hit (80% −0.45 to −0.12). Worse throw 50% of it (I1678: 25 to 70). Decision 20% (5 to 40). Depth −5% (−20 to 15: hits follow long holds, so hit throws may be deeper). Costs each time: a bad decision near −3 EPA, a bad throw near −1.
**Claude's odds (unchanged):** H415 25% that decision is the largest part; 80% it costs most each time. I1678 55% that throw is largest.

**Must read zero.** A hit on the quarterback's **next** dropback of the same game, on this throw's EPA and each part. If its total clears zero, the comparison is confounded and the size is reported as "goes together" with that bias beside it.

**Plant (before opening).** The hit flag is shuffled within quarterback-game and time-to-throw bin, which removes the real link. **Changed after the first run, before anything was opened:** that shuffle did not remove it (the zero world showed -0.075 EPA a hit and 46% false alarms: cells with more real hits go worse, and the model does not hold bin by game). The shuffle is now within quarterback-game only, which the model holds, and the planted bad decisions are drawn from all sound decisions. The first run leaked part of the real link to me (hits cost EPA, more by the throw than the decision); the readings and odds above were already fixed. Then fake-hit throws are changed: a share made uncatchable and a share made interceptable, their EPA redrawn from throws of the new state. 200 draws each of: (a) **throw world**: throw −0.15 EPA a hit, decision −0.05; (b) **decision world**: decision −0.15, throw −0.08 (the CEO's world); (c) nothing planted. **Found** = the 90% interval of (throw minus decision) excludes zero on the planted side. **False alarm** = that interval excludes zero in world (c). The plant uses a faster interval (the spread of the estimate across draws). Under 60% found in (a) or (b): the split is not opened.

**Verdict wording.**
- **Decision holds** (H415): decision harm above throw harm and above depth harm, both differences' intervals above zero, under the main order and not reversed by any other order.
- **Fails:** throw harm above decision harm with the interval excluding zero, in the same way.
- **Unclear:** anything else.
- I1678 graduates if throw is the largest of the parts with the interval of (throw minus the next) above zero; killed if another part is larger the same way; else stays open.
- In words: "goes with", not "causes". Beside it, an E-value: how strong a hidden cause would have to be to erase the change in each binary step.

### 1b. Something that moves the rush (I1722)

The defense's top hitter (most hits plus sacks in that season's **other** games) on the field or off, within a defense's game, situation held. He rotates out partly by habit. **Not fully fair:** he also moves hurries, and coaches adjust to him, so anything found would be about "his being on the field". First stage (hit rate on against off) and a plant of −0.30 EPA a hit, 200 draws. Claude: 5% it can see it. Under 60% found: stays closed.

### 1c. My design: cross-fitted machine learning mediation (I1721)

After Farbmacher, Huber, Lafférs, Langen and Spindler (Econometrics Journal, 2022): boosted trees for the chance of a hit and the chance of each step without one, fitted on other games, combined by the efficient score. It holds non-linear situation effects the plain version can't, but it **cannot** compare within a game (it uses the quarterback's and defense's rates in other games). **Question:** do its parts stay within 0.03 EPA of the main reading? Claude: 70% yes (the largest part is the same: 85%). Shown beside, never replaces the main reading.

## Test 2: how a run game helps the pass (H416)

**Rows.** Each team-game, 2016-2024, at least 5 designed runs and 5 dropbacks in each half. Designed runs: no scrambles, kneels, aborted snaps or two-point tries. Dropbacks include sacks and scrambles.

**Cause (X):** first-half EPA per designed run, **minus** what the offense's season and the opposing defense's season predict (two-way), in SD units. **Results:** second half: (primary) share of dropbacks that gain a first down or touchdown; (beside) EPA per dropback. EPA already prices third-down distance, so the first-down share is where shorter thirds can show.

**Held:** offense-season, defense-season, home, the first half's own passing (the same result). Beside: without first-half passing; with the halftime margin (which the runs help make).

**Total first.** **Size expected:** first-down share +0.008 per SD (80% −0.002 to +0.018); EPA +0.01 (−0.005 to +0.03). Planted size: +0.01 and +0.02.
**Must read zero:** second-half runs on **first-half** passing, same design. The reading that counts is forward; if the backward one is not zero, forward minus backward counts.
**No total seen** (forward interval includes zero, or forward minus backward does when backward isn't zero): the split is not opened, and that is the answer.

**The split** (only if the total is seen). Mediators, all second half: average third-down distance (all third downs), average men in the box (all plays with a count), and play action (share of dropbacks × its effect; 2022-2024 only). Each path = (X on the mediator) × (the mediator on the result, the others held); linear, so the order of the three doesn't change a path, and the plain version (one mediator at a time) is shown beside to say how much overlap there is. Play action is split into how often it is called and how well it does over plain dropbacks.
**Planted paths:** third downs 0.004 of first-down share per SD, box 0.0015, play action 0.0015 (from the sizes above: third downs 40% of the total (80% 0 to 80), box 10% (−10 to 30), play action 0% (−15 to 15)). Each path is planted in shuffled data (X shuffled within offense-season); under 60% found, that path stays closed.
**Claude's odds (unchanged):** 30% third downs shown the largest; 80% play action's part about nothing. Total seen at all: 45%.

**Verdict wording (H416).** **Holds:** third-down path above the box and play-action paths, both differences' intervals above zero. **Fails:** another path above the third-down path the same way, or third downs shown to be about nothing (interval inside ±0.002). **Unclear:** else, including "no total effect to split". All "goes with".

**Beside: the drive as the unit.** The runs on a team's earlier drives (over expected) against this drive's first-down share per dropback, within the game; the same with later drives must read zero; the reading is earlier minus later. A check on the total only.

### 2b. My design: runs broken by luck (I1720)

The first half's run result is split into what came from runs of 20 yards or more (one missed tackle) and the rest. Big runs are closer to luck than a half of steady gains, so the big-run part is less tied to "a good day". Read: the big-run part's effect on second-half passing, the same held, with its backward check. Planted +0.01 (first-down share per SD of the big-run part); under 60% found, closed. Claude: 25% it clears zero if opened; 60% the plant passes.

## Method

The plants run first and their table is committed. Only what passes is opened. The deciding numbers are then rebuilt in separate code (`rebuild.py`).
