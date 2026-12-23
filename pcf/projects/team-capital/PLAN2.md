# Team capital, second look (2026-12-23)

**The CEO:** "Start team capital." The first look: [`EXPLORATION.md`](EXPLORATION.md), whose review section stands over the rest. The direction and H290's words and pass rule: [`KICKOFF.md`](KICKOFF.md).

**One expert, two halves:** B forecasts a veteran's next deal; A uses his pay to sharpen the forecast of his next season.

## What we expect
**A used-car lot.** The sticker price mostly follows mileage, age and model, and we can see those. What's interesting is the car priced well above or below its twins: the dealer drove it and we didn't.

- Price is mostly predictable already (about 71% of a deal's size), so B gains little more.
- The surprise in the price says a little about next season, and less as the deal ages.
- Corners' **numbers** jump around. How much of that is corners, and how much is a noisy stat, is the open question.

## The bets, all written before any run

| # | The claim | Odds | Expected size |
|---|---|---|---|
| **H290** | Teams overpay corners the most, because corners swing from season to season | CEO 40%, Claude 20% | in [`HUNCHES.md`](../HUNCHES.md) |
| I1088 | Across positions, the steadier the play, the more a dollar buys | 40% | rank correlation 0.25 (80% -0.25 to +0.65) |
| I1089 | The surprise in a deal improves next season's forecast, and goes stale | 45% both parts, 60% that it adds | +0.8% of squared error (80% -0.2% to +2%) |
| I1140 | **Wear shows in the price** (the CEO's "cumulative stress"). Career snaps and games missed forecast his next deal beyond age and everything else B reads | 35% | +0.4% of squared error (80% -0.4% to +1.5%) |
| I1141 | **Pay is a second opinion in seasons we haven't looked at.** Beside two seasons of snaps, age, position and draft slot, pay improves the forecast of next season's snap share on 2014-2017 | 75% | +3% of squared error (80% +0.5% to +6%) |
| I1142 | **Teams play the contract.** Two veterans at one position with the same last season: the higher paid gets more snaps than his play that season earns | 45% | +2 points of snap share for one standard deviation of pay (80% -1 to +5) |

## Order

**1. H290, by the kickoff's three-part rule.** Settled here, before any run, because the rule leaves them open:
- **Steadiness needs a noise check.** A stat that is noisy within a season can't repeat well, however steady the player. For each position, report the season-to-season repeat **and** the most it could be, from splitting each season's games into odd and even. Part 1 is judged on the repeat as a share of that ceiling; the raw repeat is shown beside it. Players with half their side's snaps in at least 8 games, both seasons.
- **Which numbers:** our raw season value a snap, not WAR's forward points (those are already pulled toward average, which makes players look steadier). Next to it, snap share for every position, and corners' own numbers from 2018.
- **"A dollar buys":** the rise in next season's result for each extra point of the cap, among veterans at that position on a deal signed in an earlier year. Two results: snap share (2013-2024) and our value in the position's own standard deviations (2018-2024). Missed seasons count as zero snaps and replacement value. Corner has to be lowest on **both**; lowest on our value alone is a finding about our value.
- **The top end apart:** repeat it on deals of 3% of the cap or more, since a few huge deals can set the slope. Report also in pay ranked within position.
- **Part 3** is a what-if: give corners the average position's repeat and see how much of the gap goes.
- Resample **players**, not rows. Say how big a gap this many corners could have shown.

**2. I1088** on the same table. Leave out quarterbacks, then show them. If one position carries it, say so.

**3. I1141,** the fresh check on the first look's best lead. Snap counts start in 2012, so score 2014-2017, fitting on earlier seasons only. Say how thin the contracts are in those years. F862 used 2018-2024, so these seasons are new. 2013 is for fitting.

**4. B, the price forecaster, then I1140.** Start from the fullest baseline in `explore/s11_review.py` (R² 0.707 with trees). Wear is career snaps so far, last three seasons' snaps, games missed, and touches for backs. Snap counts start in 2012, so career snaps are cut short for older players: flag them, and repeat on players who entered in 2012 or later. Injury listings only if they are quick to add.

**5. I1089.** The surprise is the real deal less B's forecast, with B fitted on **earlier signing years only**. Its rival is everything B read, plus last season's snaps, so it can't win by repeating what we already know. Score snap share and value. Split by the deal's age: one season old, two, three or more. **Stale** means the gain for one-season-old deals beats the gain for older ones, interval above zero.

**6. I1142.** Matched on position, age, last season's snaps and value. The other reading is that the pay is right and the team knows more than we do. To tell them apart: does the higher-paid player also play **better** a snap? More snaps and no better play points to the contract; both points to the team knowing. State which it is, or that it can't be told. This isn't proof of cause; name the design that would be (for example, what happens to his snaps in the season his guarantees run out).

**7. For the brief:** the three players a year, 2022-2024, whose deals were furthest above and below B's forecast, and what they did next. The CEO will want to see names.

## Rules
- **Planted check first** for every new test, on the effect **and** on nothing planted. Nineteen shuffled copies.
- **Two lessons from the first look:** anything added by position totals can be headcount in disguise, and a weak baseline makes any new input look good.
- A deal carries only its year. "Signed before the season" means an earlier year. A deal of year Y is a **target** for B with inputs through season Y-1.
- 2025 stays closed: no 2025 result, no 2025 deal. Snap counts and contracts for 2025 and 2026 are on disk; filter them out at load.
- Nothing from A flows back into what B reads.
- If time runs short, finish in order and list what wasn't reached.

## Done looks like
`EXPLORATION2.md`: a verdict on each bet beside its rule, H290's three parts one by one, the planted checks, the named deals, the case against, and a go or no-go for each half. H290's verdict is a **proposal**; only the CEO closes it.
